"""
Serviço para gerenciamento de modelos de machine learning
"""

import logging
import pickle
import numpy as np
import pandas as pd
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
import json
import joblib
from pathlib import Path

from ..modelos.modelos_ml import (
    ModeloAprendizadoMaquina, PrevisaoAnalise, TipoModeloMLEnum,
    TipoAnaliseEnum, ClassificacaoRiscoEnum, StatusModeloEnum
)
from ..modelos.modelos_usuario import Usuario, PerfilSaude
from ..modelos.modelos_saude import MedicaoSaude
from ..nucleo.configuracoes import configuracoes

logger = logging.getLogger(__name__)


class ServicoML:
    """Serviço para gerenciar modelos de machine learning"""
    
    def __init__(self, sessao: Session):
        self.sessao = sessao
        self.diretorio_modelos = configuracoes.diretorio_modelos_ml
    
    def carregar_modelo_producao(self, nome_modelo: str) -> Optional[Any]:
        """
        Carrega modelo em produção do banco de dados
        
        Args:
            nome_modelo: Nome do modelo
            
        Returns:
            Modelo carregado ou None
        """
        try:
            # Buscar modelo em produção
            modelo_db = self.sessao.query(ModeloAprendizadoMaquina).filter(
                ModeloAprendizadoMaquina.nome_modelo == nome_modelo,
                ModeloAprendizadoMaquina.modelo_producao == True,
                ModeloAprendizadoMaquina.status == StatusModeloEnum.PRODUCAO
            ).first()
            
            if not modelo_db:
                logger.error(f"Modelo {nome_modelo} não encontrado em produção")
                return None
            
            # Carregar do arquivo
            caminho_modelo = Path(modelo_db.arquivo_modelo_path)
            if not caminho_modelo.exists():
                logger.error(f"Arquivo do modelo não encontrado: {caminho_modelo}")
                return None
            
            modelo = joblib.load(caminho_modelo)
            logger.info(f"Modelo {nome_modelo} carregado com sucesso")
            
            return {
                'modelo': modelo,
                'metadados': modelo_db,
                'preprocessador': self._carregar_preprocessador(modelo_db),
                'encoder': self._carregar_encoder(modelo_db)
            }
            
        except Exception as erro:
            logger.error(f"Erro ao carregar modelo {nome_modelo}: {erro}")
            return None
    
    def _carregar_preprocessador(self, modelo_db: ModeloAprendizadoMaquina) -> Optional[Any]:
        """Carrega pré-processador do modelo"""
        if not modelo_db.arquivo_preprocessador_path:
            return None
        
        try:
            caminho = Path(modelo_db.arquivo_preprocessador_path)
            if caminho.exists():
                return joblib.load(caminho)
        except Exception as erro:
            logger.warning(f"Erro ao carregar pré-processador: {erro}")
        
        return None
    
    def _carregar_encoder(self, modelo_db: ModeloAprendizadoMaquina) -> Optional[Any]:
        """Carrega encoder do modelo"""
        if not modelo_db.arquivo_encoder_path:
            return None
        
        try:
            caminho = Path(modelo_db.arquivo_encoder_path)
            if caminho.exists():
                return joblib.load(caminho)
        except Exception as erro:
            logger.warning(f"Erro ao carregar encoder: {erro}")
        
        return None
    
    def prever_risco_cardiovascular(
        self,
        usuario_id: str,
        dados_entrada: Optional[Dict[str, Any]] = None
    ) -> PrevisaoAnalise:
        """
        Prever risco cardiovascular do usuário
        
        Args:
            usuario_id: ID do usuário
            dados_entrada: Dados opcionais para previsão
            
        Returns:
            PrevisaoAnalise: Resultado da análise
        """
        try:
            # Carregar modelo
            modelo_info = self.carregar_modelo_producao('risco_cardiovascular')
            if not modelo_info:
                raise ValueError("Modelo de risco cardiovascular não disponível")
            
            # Obter ou preparar dados de entrada
            if dados_entrada is None:
                dados_entrada = self._preparar_dados_usuario_risco_cardiovascular(usuario_id)
            
            # Preparar dados para o modelo
            X = self._preparar_dados_para_modelo(
                dados_entrada,
                modelo_info['metadados'].features_utilizadas,
                modelo_info['preprocessador'],
                modelo_info['encoder']
            )
            
            # Fazer previsão
            modelo = modelo_info['modelo']
            
            # Dependendo do tipo de modelo
            if modelo_info['metadados'].tipo_modelo == TipoModeloMLEnum.CLASSIFICACAO:
                probabilidade = modelo.predict_proba(X)[0]
                previsao = modelo.predict(X)[0]
                
                # Converter para classificação de risco
                classificacao = self._mapear_probabilidade_para_risco(
                    probabilidade[1] if len(probabilidade) > 1 else probabilidade[0],
                    modelo_info['metadados'].limiar_decision
                )
                
                # Calcular intervalo de confiança (simplificado)
                intervalo_confianca = self._calcular_intervalo_confianca(
                    probabilidade,
                    len(dados_entrada)
                )
                
            else:  # Regressão
                previsao = modelo.predict(X)[0]
                probabilidade = previsao  # Para regressão, usar valor direto
                classificacao = self._mapear_valor_para_risco(previsao)
                intervalo_confianca = None
            
            # Criar registro da análise
            previsao_analise = PrevisaoAnalise(
                usuario_id=usuario_id,
                modelo_id=modelo_info['metadados'].id,
                tipo_analise=TipoAnaliseEnum.RISCO_CARDIOVASCULAR,
                dados_entrada=json.dumps(dados_entrada),
                resultado_bruto=json.dumps({'previsao': float(previsao), 'probabilidade': probabilidade.tolist() if hasattr(probabilidade, 'tolist') else probabilidade}),
                pontuacao_risco=float(previsao),
                classificacao_risco=classificacao,
                probabilidade_positiva=float(probabilidade[1]) if hasattr(probabilidade, '__len__') and len(probabilidade) > 1 else float(probabilidade),
                intervalo_confianca_inferior=intervalo_confianca[0] if intervalo_confianca else None,
                intervalo_confianca_superior=intervalo_confianca[1] if intervalo_confianca else None,
                explicacao_resultado=self._gerar_explicacao_risco(classificacao, dados_entrada),
                recomendacoes_imediatas=self._gerar_recomendacoes_imediatas(classificacao),
                recomendacoes_longo_prazo=self._gerar_recomendacoes_longo_prazo(classificacao, dados_entrada)
            )
            
            # Verificar se precisa gerar alerta
            if classificacao in [ClassificacaoRiscoEnum.ALTO, ClassificacaoRiscoEnum.MUITO_ALTO, ClassificacaoRiscoEnum.CRITICO]:
                previsao_analise.alerta_gerado = True
                previsao_analise.nivel_alerta = self._determinar_nivel_alerta(classificacao)
                previsao_analise.mensagem_alerta = f"Risco cardiovascular {classificacao.value.replace('_', ' ').title()}"
                
                # Criar alerta
                from .servico_alertas import ServicoAlertas
                servico_alertas = ServicoAlertas(self.sessao)
                servico_alertas.criar_alerta(
                    usuario_id=usuario_id,
                    tipo_alerta='risco',
                    nivel=previsao_analise.nivel_alerta,
                    titulo=f'Risco Cardiovascular {classificacao.value.replace("_", " ").title()}',
                    mensagem=f'Seu risco cardiovascular foi classificado como {classificacao.value.replace("_", " ")}. {previsao_analise.explicacao_resultado}',
                    dados_origem={'previsao_id': str(previsao_analise.id)}
                )
            
            # Salvar análise
            self.sessao.add(previsao_analise)
            self.sessao.commit()
            
            logger.info(f"Previsão de risco cardiovascular para usuário {usuario_id}: {classificacao.value}")
            
            return previsao_analise
            
        except Exception as erro:
            self.sessao.rollback()
            logger.error(f"Erro ao prever risco cardiovascular: {erro}")
            raise
    
    def _preparar_dados_usuario_risco_cardiovascular(self, usuario_id: str) -> Dict[str, Any]:
        """Prepara dados do usuário para análise de risco cardiovascular"""
        # Buscar usuário e perfil
        usuario = self.sessao.query(Usuario).get(usuario_id)
        if not usuario:
            raise ValueError("Usuário não encontrado")
        
        perfil = usuario.perfil_saude
        if not perfil:
            raise ValueError("Perfil de saúde não encontrado")
        
        # Buscar medições recentes
        data_limite = datetime.utcnow() - timedelta(days=30)
        medicoes_recentes = self.sessao.query(MedicaoSaude).filter(
            MedicaoSaude.usuario_id == usuario_id,
            MedicaoSaude.data_hora_medicao >= data_limite,
            MedicaoSaude.tipo_medicao.in_(['pressao_arterial', 'glicemia'])
        ).all()
        
        # Calcular médias
        pressoes_sistolicas = [m.pressao_sistolica for m in medicoes_recentes if m.pressao_sistolica]
        pressoes_diastolicas = [m.pressao_diastolica for m in medicoes_recentes if m.pressao_diastolica]
        glicemias = [m.glicemia_jejum_mg_dl for m in medicoes_recentes if m.glicemia_jejum_mg_dl]
        
        # Preparar dados para o modelo
        dados = {
            'idade': usuario.idade or 0,
            'genero': usuario.genero.value if usuario.genero else 'nao_informado',
            'imc': float(perfil.imc) if perfil.imc else 0,
            'pressao_sistolica_media': np.mean(pressoes_sistolicas) if pressoes_sistolicas else 120,
            'pressao_diastolica_media': np.mean(pressoes_diastolicas) if pressoes_diastolicas else 80,
            'glicemia_jejum_media': np.mean(glicemias) if glicemias else 100,
            'fumante': 1 if perfil.tabagismo_status in ['fumante_ocasional', 'fumante_frequente'] else 0,
            'diabetico': 1 if perfil.diabetes_diagnosticada else 0,
            'historico_familiar': 1 if perfil.historico_familiar_doencas_cardiovasculares else 0,
            'atividade_fisica': self._mapear_atividade_fisica(perfil.atividade_fisica),
            'colesterol_total': float(perfil.colesterol_total) if hasattr(perfil, 'colesterol_total') and perfil.colesterol_total else 200,
            'hdl': float(perfil.colesterol_hdl) if hasattr(perfil, 'colesterol_hdl') and perfil.colesterol_hdl else 50,
            'ldl': float(perfil.colesterol_ldl) if hasattr(perfil, 'colesterol_ldl') and perfil.colesterol_ldl else 100,
            'triglicerideos': float(perfil.triglicerideos) if hasattr(perfil, 'triglicerideos') and perfil.triglicerideos else 150
        }
        
        return dados
    
    def _mapear_atividade_fisica(self, nivel: Optional[str]) -> int:
        """Mapeia nível de atividade física para valor numérico"""
        mapeamento = {
            'sedentario': 0,
            'leve': 1,
            'moderado': 2,
            'ativo': 3,
            'atleta': 4
        }
        return mapeamento.get(nivel, 0)
    
    def _preparar_dados_para_modelo(
        self,
        dados: Dict[str, Any],
        features_utilizadas: List[str],
        preprocessador: Optional[Any],
        encoder: Optional[Any]
    ) -> np.ndarray:
        """Prepara dados para entrada no modelo"""
        # Criar DataFrame com as features esperadas
        df = pd.DataFrame([dados])
        
        # Garantir que todas as features esperadas existem
        for feature in features_utilizadas:
            if feature not in df.columns:
                df[feature] = 0  # Valor padrão
        
        # Selecionar apenas as features esperadas
        df = df[features_utilizadas]
        
        # Aplicar pré-processamento se disponível
        if preprocessador:
            df = preprocessador.transform(df)
        
        # Aplicar encoding se disponível
        if encoder:
            df = encoder.transform(df)
        
        return df.values
    
    def _mapear_probabilidade_para_risco(
        self,
        probabilidade: float,
        limiar_decision: Optional[float] = None
    ) -> ClassificacaoRiscoEnum:
        """Mapeia probabilidade para classificação de risco"""
        if limiar_decision is None:
            limiar_decision = 0.5
        
        if probabilidade < 0.1:
            return ClassificacaoRiscoEnum.MUITO_BAIXO
        elif probabilidade < 0.3:
            return ClassificacaoRiscoEnum.BAIXO
        elif probabilidade < 0.5:
            return ClassificacaoRiscoEnum.MODERADO
        elif probabilidade < 0.7:
            return ClassificacaoRiscoEnum.ALTO
        elif probabilidade < 0.9:
            return ClassificacaoRiscoEnum.MUITO_ALTO
        else:
            return ClassificacaoRiscoEnum.CRITICO
    
    def _mapear_valor_para_risco(self, valor: float) -> ClassificacaoRiscoEnum:
        """Mapeia valor direto para classificação de risco"""
        # Esta função depende da escala do seu modelo de regressão
        # Ajuste conforme necessário
        if valor < 0.1:
            return ClassificacaoRiscoEnum.MUITO_BAIXO
        elif valor < 0.25:
            return ClassificacaoRiscoEnum.BAIXO
        elif valor < 0.5:
            return ClassificacaoRiscoEnum.MODERADO
        elif valor < 0.75:
            return ClassificacaoRiscoEnum.ALTO
        else:
            return ClassificacaoRiscoEnum.MUITO_ALTO
    
    def _calcular_intervalo_confianca(
        self,
        probabilidade: np.ndarray,
        n_amostras: int,
        nivel_confianca: float = 0.95
    ) -> Tuple[float, float]:
        """Calcula intervalo de confiança para a previsão"""
        # Método simplificado - em produção, use métodos estatísticos apropriados
        z = 1.96  # Para 95% de confiança
        p = probabilidade[1] if len(probabilidade) > 1 else probabilidade
        margem_erro = z * np.sqrt((p * (1 - p)) / n_amostras)
        
        inferior = max(0, p - margem_erro)
        superior = min(1, p + margem_erro)
        
        return float(inferior), float(superior)
    
    def _gerar_explicacao_risco(
        self,
        classificacao: ClassificacaoRiscoEnum,
        dados: Dict[str, Any]
    ) -> str:
        """Gera explicação para o resultado do risco"""
        explicacoes = {
            ClassificacaoRiscoEnum.MUITO_BAIXO: "Seu risco cardiovascular é muito baixo. Continue mantendo hábitos saudáveis.",
            ClassificacaoRiscoEnum.BAIXO: "Seu risco cardiovascular é baixo. Mantenha seu estilo de vida atual.",
            ClassificacaoRiscoEnum.MODERADO: "Seu risco cardiovascular é moderado. Considere fazer ajustes em seu estilo de vida.",
            ClassificacaoRiscoEnum.ALTO: "Seu risco cardiovascular é alto. Recomenda-se consultar um profissional de saúde.",
            ClassificacaoRiscoEnum.MUITO_ALTO: "Seu risco cardiovascular é muito alto. Procure atendimento médico para avaliação.",
            ClassificacaoRiscoEnum.CRITICO: "Seu risco cardiovascular é crítico. Procure atendimento médico imediatamente."
        }
        
        # Adicionar fatores contribuintes específicos
        fatores = []
        if dados.get('fumante') == 1:
            fatores.append("tabagismo")
        if dados.get('diabetico') == 1:
            fatores.append("diabetes")
        if dados.get('pressao_sistolica_media', 0) > 140:
            fatores.append("pressão arterial elevada")
        if dados.get('imc', 0) > 30:
            fatores.append("obesidade")
        
        explicacao_base = explicacoes.get(classificacao, "Risco cardiovascular calculado.")
        
        if fatores:
            explicacao_base += f" Principais fatores: {', '.join(fatores)}."
        
        return explicacao_base
    
    def _gerar_recomendacoes_imediatas(self, classificacao: ClassificacaoRiscoEnum) -> List[str]:
        """Gera recomendações imediatas baseadas no risco"""
        recomendacoes = {
            ClassificacaoRiscoEnum.MUITO_BAIXO: [
                "Continue com sua rotina de exercícios",
                "Mantenha alimentação balanceada",
                "Realize check-ups anuais"
            ],
            ClassificacaoRiscoEnum.BAIXO: [
                "Monitore pressão arterial regularmente",
                "Mantenha peso saudável",
                "Controle consumo de sal"
            ],
            ClassificacaoRiscoEnum.MODERADO: [
                "Consulte médico para avaliação",
                "Aumente atividade física",
                "Reduza consumo de alimentos processados"
            ],
            ClassificacaoRiscoEnum.ALTO: [
                "Procure atendimento médico em até 7 dias",
                "Monitore pressão arterial diariamente",
                "Inicie programa de exercícios supervisionado"
            ],
            ClassificacaoRiscoEnum.MUITO_ALTO: [
                "Procure atendimento médico em até 48 horas",
                "Evite esforços físicos intensos",
                "Mantenha medicação regular se prescrita"
            ],
            ClassificacaoRiscoEnum.CRITICO: [
                "Procure atendimento médico IMEDIATAMENTE",
                "Não pratique atividades físicas",
                "Mantenha acompanhamento constante"
            ]
        }
        
        return recomendacoes.get(classificacao, [
            "Consulte um profissional de saúde",
            "Monitore seus parâmetros regularmente"
        ])
    
    def _gerar_recomendacoes_longo_prazo(
        self,
        classificacao: ClassificacaoRiscoEnum,
        dados: Dict[str, Any]
    ) -> List[str]:
        """Gera recomendações de longo prazo personalizadas"""
        recomendacoes = []
        
        # Baseado nos fatores de risco
        if dados.get('fumante') == 1:
            recomendacoes.append("Considere programas para parar de fumar")
        
        if dados.get('imc', 0) > 25:
            recomendacoes.append("Estabeleça meta de perda de peso com nutricionista")
        
        if dados.get('pressao_sistolica_media', 0) > 130:
            recomendacoes.append("Controle rigoroso da pressão arterial")
        
        if dados.get('atividade_fisica', 0) < 2:
            recomendacoes.append("Aumente gradualmente atividade física para 150min/semana")
        
        if dados.get('glicemia_jejum_media', 0) > 100:
            recomendacoes.append("Controle glicêmico com acompanhamento médico")
        
        # Recomendações gerais baseadas no risco
        if classificacao.value in ['alto', 'muito_alto', 'critico']:
            recomendacoes.extend([
                "Acompanhamento médico trimestral",
                "Exames laboratoriais semestrais",
                "Monitoramento diário de parâmetros vitais"
            ])
        
        return recomendacoes
    
    def _determinar_nivel_alerta(self, classificacao: ClassificacaoRiscoEnum) -> str:
        """Determina nível de alerta baseado na classificação"""
        mapeamento = {
            ClassificacaoRiscoEnum.MUITO_BAIXO: None,
            ClassificacaoRiscoEnum.BAIXO: None,
            ClassificacaoRiscoEnum.MODERADO: 'baixo',
            ClassificacaoRiscoEnum.ALTO: 'moderado',
            ClassificacaoRiscoEnum.MUITO_ALTO: 'alto',
            ClassificacaoRiscoEnum.CRITICO: 'critico'
        }
        
        return mapeamento.get(classificacao, 'moderado')
    
    def obter_historico_previsoes(
        self,
        usuario_id: str,
        tipo_analise: Optional[str] = None,
        limite: int = 20,
        pagina: int = 1
    ) -> Tuple[List[PrevisaoAnalise], int]:
        """
        Obtém histórico de previsões do usuário
        
        Args:
            usuario_id: ID do usuário
            tipo_analise: Filtrar por tipo de análise
            limite: Número máximo de resultados
            pagina: Número da página
            
        Returns:
            Tuple[List[PrevisaoAnalise], int]: Lista de previsões e total
        """
        try:
            query = self.sessao.query(PrevisaoAnalise).filter(
                PrevisaoAnalise.usuario_id == usuario_id
            )
            
            if tipo_analise:
                query = query.filter(PrevisaoAnalise.tipo_analise == tipo_analise)
            
            # Calcular total
            total = query.count()
            
            # Aplicar paginação
            offset = (pagina - 1) * limite
            previsoes = query.order_by(desc(PrevisaoAnalise.data_hora_analise))\
                             .offset(offset)\
                             .limit(limite)\
                             .all()
            
            return previsoes, total
            
        except Exception as erro:
            logger.error(f"Erro ao obter histórico de previsões: {erro}")
            raise
    
    def treinar_novo_modelo(
        self,
        nome_modelo: str,
        dados_treinamento: pd.DataFrame,
        tipo_modelo: TipoModeloMLEnum,
        algoritmo: str,
        parametros: Dict[str, Any],
        teste_percentual: float = 0.2
    ) -> ModeloAprendizadoMaquina:
        """
        Treina um novo modelo de machine learning
        
        Args:
            nome_modelo: Nome do modelo
            dados_treinamento: DataFrame com dados de treinamento
            tipo_modelo: Tipo do modelo
            algoritmo: Algoritmo a ser utilizado
            parametros: Parâmetros do modelo
            teste_percentual: Percentual para teste
            
        Returns:
            ModeloAprendizadoMaquina: Modelo treinado salvo no banco
        """
        try:
            from sklearn.model_selection import train_test_split
            from sklearn.preprocessing import StandardScaler
            from sklearn.ensemble import RandomForestClassifier
            import xgboost as xgb
            from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
            
            # Preparar dados
            X = dados_treinamento.drop('target', axis=1)
            y = dados_treinamento['target']
            
            # Dividir em treino e teste
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=teste_percentual, random_state=42
            )
            
            # Pré-processamento
            scaler = StandardScaler()
            X_train_scaled = scaler.fit_transform(X_train)
            X_test_scaled = scaler.transform(X_test)
            
            # Treinar modelo
            if algoritmo == 'random_forest':
                model = RandomForestClassifier(**parametros)
            elif algoritmo == 'xgboost':
                model = xgb.XGBClassifier(**parametros)
            else:
                raise ValueError(f"Algoritmo não suportado: {algoritmo}")
            
            model.fit(X_train_scaled, y_train)
            
            # Avaliar modelo
            y_pred = model.predict(X_test_scaled)
            y_pred_proba = model.predict_proba(X_test_scaled)[:, 1] if hasattr(model, 'predict_proba') else None
            
            # Calcular métricas
            acuracia = accuracy_score(y_test, y_pred)
            precisao = precision_score(y_test, y_pred)
            recall = recall_score(y_test, y_pred)
            f1 = f1_score(y_test, y_pred)
            auc_roc = roc_auc_score(y_test, y_pred_proba) if y_pred_proba is not None else None
            matriz_conf = confusion_matrix(y_test, y_pred)
            
            # Salvar modelo
            versao = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            nome_arquivo = f"{nome_modelo}_{versao}.joblib"
            caminho_modelo = self.diretorio_modelos / nome_arquivo
            
            # Salvar arquivos
            joblib.dump(model, caminho_modelo)
            
            nome_preprocessador = f"preprocessador_{nome_modelo}_{versao}.joblib"
            caminho_preprocessador = self.diretorio_modelos / nome_preprocessador
            joblib.dump(scaler, caminho_preprocessador)
            
            # Criar registro no banco
            modelo_db = ModeloAprendizadoMaquina(
                nome_modelo=nome_modelo,
                versao_modelo=versao,
                tipo_modelo=tipo_modelo,
                algoritmo_principal=algoritmo,
                data_treinamento=datetime.utcnow().date(),
                duracao_treinamento_segundos=0,  # Seria calculado em produção
                parametros_treinamento=json.dumps(parametros),
                acuracia_treinamento=acuracia,
                acuracia_teste=acuracia,  # Usando mesma para simplificação
                precisao=precisao,
                recall=recall,
                f1_score=f1,
                auc_roc=auc_roc,
                matriz_confusao=json.dumps(matriz_conf.tolist()),
                features_utilizadas=X.columns.tolist(),
                arquivo_modelo_path=str(caminho_modelo),
                arquivo_preprocessador_path=str(caminho_preprocessador),
                descricao_modelo=f"Modelo {nome_modelo} treinado em {datetime.utcnow().date()}",
                status=StatusModeloEnum.TREINADO
            )
            
            # Verificar se atende acurácia mínima
            if acuracia >= configuracoes.acuracia_minima_modelos:
                modelo_db.status = StatusModeloEnum.VALIDADO
                
                # Se for o primeiro modelo válido ou melhor que o atual, colocar em produção
                modelo_atual = self.sessao.query(ModeloAprendizadoMaquina).filter(
                    ModeloAprendizadoMaquina.nome_modelo == nome_modelo,
                    ModeloAprendizadoMaquina.modelo_producao == True
                ).first()
                
                if not modelo_atual or acuracia > (modelo_atual.acuracia_teste or 0):
                    # Remover produção do modelo anterior
                    if modelo_atual:
                        modelo_atual.modelo_producao = False
                    
                    # Colocar novo modelo em produção
                    modelo_db.modelo_producao = True
                    modelo_db.status = StatusModeloEnum.PRODUCAO
            
            self.sessao.add(modelo_db)
            self.sessao.commit()
            
            logger.info(f"Modelo {nome_modelo} treinado com acurácia {acuracia:.4f}")
            
            return modelo_db
            
        except Exception as erro:
            self.sessao.rollback()
            logger.error(f"Erro ao treinar modelo: {erro}")
            raise
    
    def validar_modelo_existente(self, modelo_id: str, dados_validacao: pd.DataFrame) -> bool:
        """
        Valida modelo existente com novos dados
        
        Args:
            modelo_id: ID do modelo
            dados_validacao: Dados para validação
            
        Returns:
            bool: True se modelo validado com sucesso
        """
        try:
            modelo_db = self.sessao.query(ModeloAprendizadoMaquina).get(modelo_id)
            if not modelo_db:
                raise ValueError("Modelo não encontrado")
            
            # Carregar modelo
            modelo = joblib.load(Path(modelo_db.arquivo_modelo_path))
            preprocessador = joblib.load(Path(modelo_db.arquivo_preprocessador_path))
            
            # Preparar dados
            X = dados_validacao.drop('target', axis=1)
            y = dados_validacao['target']
            
            X_scaled = preprocessador.transform(X)
            
            # Avaliar
            from sklearn.metrics import accuracy_score
            y_pred = modelo.predict(X_scaled)
            acuracia = accuracy_score(y, y_pred)
            
            # Atualizar modelo
            modelo_db.acuracia_validacao = acuracia
            
            if acuracia >= configuracoes.acuracia_minima_modelos:
                modelo_db.status = StatusModeloEnum.VALIDADO
                
                # Se não há modelo em produção ou este é melhor
                modelo_producao = self.sessao.query(ModeloAprendizadoMaquina).filter(
                    ModeloAprendizadoMaquina.nome_modelo == modelo_db.nome_modelo,
                    ModeloAprendizadoMaquina.modelo_producao == True
                ).first()
                
                if (not modelo_producao or 
                    (acuracia > (modelo_producao.acuracia_validacao or 0))):
                    # Atualizar produção
                    if modelo_producao:
                        modelo_producao.modelo_producao = False
                    
                    modelo_db.modelo_producao = True
                    modelo_db.status = StatusModeloEnum.PRODUCAO
            else:
                modelo_db.status = StatusModeloEnum.DEPRECIADO
                modelo_db.modelo_producao = False
            
            self.sessao.commit()
            
            logger.info(f"Modelo {modelo_db.nome_modelo} validado com acurácia {acuracia:.4f}")
            
            return True
            
        except Exception as erro:
            self.sessao.rollback()
            logger.error(f"Erro ao validar modelo: {erro}")
            return False
    
    def monitorar_desempenho_modelos(self):
        """Monitora desempenho dos modelos em produção"""
        try:
            modelos_producao = self.sessao.query(ModeloAprendizadoMaquina).filter(
                ModeloAprendizadoMaquina.modelo_producao == True
            ).all()
            
            resultados = []
            for modelo in modelos_producao:
                # Verificar se precisa retreinar
                dias_desde_treinamento = (datetime.utcnow().date() - modelo.data_treinamento).days
                
                if dias_desde_treinamento >= configuracoes.intervalo_retreinamento_dias:
                    resultados.append({
                        'modelo': modelo.nome_modelo,
                        'versao': modelo.versao_modelo,
                        'acao': 'necessita_retreinamento',
                        'dias_desde_treinamento': dias_desde_treinamento
                    })
                
                # Verificar se acurácia ainda é aceitável
                if modelo.acuracia_teste and modelo.acuracia_teste < configuracoes.acuracia_minima_modelos:
                    resultados.append({
                        'modelo': modelo.nome_modelo,
                        'versao': modelo.versao_modelo,
                        'acao': 'acuracia_abaixo_limite',
                        'acuracia_atual': float(modelo.acuracia_teste)
                    })
            
            return resultados
            
        except Exception as erro:
            logger.error(f"Erro ao monitorar desempenho dos modelos: {erro}")
            return []