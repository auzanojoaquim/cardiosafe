"""
Serviço para gerenciamento de medições de saúde
"""

import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_, desc
import statistics

from ..modelos.modelos_saude import (
    MedicaoSaude, TipoMedicaoEnum, ClassificacaoPressaoEnum, NivelConfiancaEnum
)
from ..modelos.modelos_usuario import Usuario
from ..nucleo.configuracoes import configuracoes
from ..nucleo.seguranca import validador_dados

logger = logging.getLogger(__name__)


class ServicoMedicoes:
    """Serviço para gerenciar medições de saúde"""
    
    def __init__(self, sessao: Session):
        self.sessao = sessao
    
    def registrar_medicao(self, dados_medicao: Dict[str, Any], usuario_id: str) -> MedicaoSaude:
        """
        Registra uma nova medição de saúde
        
        Args:
            dados_medicao: Dicionário com dados da medição
            usuario_id: ID do usuário
            
        Returns:
            MedicaoSaude: Objeto da medição registrada
        """
        try:
            # Validar usuário
            usuario = self.sessao.query(Usuario).get(usuario_id)
            if not usuario:
                raise ValueError("Usuário não encontrado")
            
            # Validar dados básicos
            tipo_medicao = dados_medicao.get('tipo_medicao')
            if not tipo_medicao:
                raise ValueError("Tipo de medição não especificado")
            
            # Criar objeto de medição
            medicao = MedicaoSaude(
                usuario_id=usuario_id,
                tipo_medicao=TipoMedicaoEnum(tipo_medicao),
                dispositivo_origem=dados_medicao.get('dispositivo_origem'),
                data_hora_medicao=dados_medicao.get('data_hora_medicao', datetime.utcnow()),
                observacoes=dados_medicao.get('observacoes')
            )
            
            # Processar dados específicos
            self._processar_dados_medicao(medicao, dados_medicao)
            
            # Calcular métricas derivadas
            self._calcular_metricas_derivadas(medicao)
            
            # Determinar confiança da medição
            medicao.confianca_medicao = medicao.determinar_confianca_medicao()
            
            # Salvar no banco de dados
            self.sessao.add(medicao)
            self.sessao.commit()
            
            logger.info(f"Medição registrada: {medicao.id} para usuário {usuario_id}")
            
            # Verificar se precisa gerar alerta
            self._verificar_alerta_medicao(medicao, usuario)
            
            return medicao
            
        except Exception as erro:
            self.sessao.rollback()
            logger.error(f"Erro ao registrar medição: {erro}")
            raise
    
    def _processar_dados_medicao(self, medicao: MedicaoSaude, dados: Dict[str, Any]):
        """Processa e valida dados específicos da medição"""
        
        # Pressão arterial
        if 'pressao_sistolica' in dados and 'pressao_diastolica' in dados:
            sistolica = dados['pressao_sistolica']
            diastolica = dados['pressao_diastolica']
            
            if not validador_dados.validar_pressao_arterial(sistolica, diastolica):
                raise ValueError("Valores de pressão arterial inválidos")
            
            medicao.pressao_sistolica = sistolica
            medicao.pressao_diastolica = diastolica
        
        # Glicemia
        if 'glicemia_jejum_mg_dl' in dados:
            valor = dados['glicemia_jejum_mg_dl']
            if not validador_dados.validar_glicemia(valor):
                raise ValueError("Valor de glicemia inválido")
            medicao.glicemia_jejum_mg_dl = valor
        
        if 'glicemia_pos_prandial_mg_dl' in dados:
            valor = dados['glicemia_pos_prandial_mg_dl']
            if not validador_dados.validar_glicemia(valor):
                raise ValueError("Valor de glicemia pós-prandial inválido")
            medicao.glicemia_pos_prandial_mg_dl = valor
        
        # Frequência cardíaca
        if 'frequencia_cardiaca_bpm' in dados:
            valor = dados['frequencia_cardiaca_bpm']
            if not validador_dados.validar_frequencia_cardiaca(valor):
                raise ValueError("Frequência cardíaca inválida")
            medicao.frequencia_cardiaca_bpm = valor
        
        # Saturação de oxigênio
        if 'saturacao_oxigenio_percentual' in dados:
            valor = dados['saturacao_oxigenio_percentual']
            if not (70 <= valor <= 100):
                raise ValueError("Saturação de oxigênio deve estar entre 70 e 100%")
            medicao.saturacao_oxigenio_percentual = valor
        
        # Peso e altura
        if 'peso_kg' in dados:
            peso = dados['peso_kg']
            if not (20 <= peso <= 300):
                raise ValueError("Peso deve estar entre 20 e 300 kg")
            medicao.peso_kg = peso
        
        if 'altura_cm' in dados:
            altura = dados['altura_cm']
            if not (100 <= altura <= 250):
                raise ValueError("Altura deve estar entre 100 e 250 cm")
            medicao.altura_cm = altura
        
        # Outros dados
        campos_simples = [
            'sintomas_presentes', 'sintomas_severidade', 'contexto_medicao',
            'posicao_corporal', 'braco_utilizado', 'localizacao_descricao'
        ]
        
        for campo in campos_simples:
            if campo in dados:
                setattr(medicao, campo, dados[campo])
    
    def _calcular_metricas_derivadas(self, medicao: MedicaoSaude):
        """Calcula métricas derivadas da medição"""
        
        # Calcular IMC
        medicao.calcular_imc()
        
        # Processar pressão arterial
        if medicao.pressao_sistolica and medicao.pressao_diastolica:
            medicao.calcular_pressao_media()
            medicao.calcular_pressao_pulso()
            medicao.classificacao_pressao = medicao.classificar_pressao()
        
        # Calcular relação colesterol total/HDL se disponível
        if (medicao.colesterol_total_mg_dl and medicao.colesterol_hdl_mg_dl and
            medicao.colesterol_hdl_mg_dl > 0):
            medicao.relacao_colesterol_total_hdl = round(
                medicao.colesterol_total_mg_dl / medicao.colesterol_hdl_mg_dl, 2
            )
    
    def _verificar_alerta_medicao(self, medicao: MedicaoSaude, usuario: Usuario):
        """Verifica se a medição requer geração de alerta"""
        alertas = []
        
        # Verificar pressão arterial
        if medicao.classificacao_pressao:
            if medicao.classificacao_pressao == ClassificacaoPressaoEnum.CRISE_HIPERTENSIVA:
                alertas.append({
                    'nivel': 'critico',
                    'titulo': 'Crise Hipertensiva Detectada',
                    'mensagem': f'Pressão arterial crítica: {medicao.pressao_sistolica}/{medicao.pressao_diastolica} mmHg. Procure atendimento médico imediatamente.'
                })
            elif medicao.classificacao_pressao == ClassificacaoPressaoEnum.HIPERTENSAO_ESTAGIO_2:
                alertas.append({
                    'nivel': 'alto',
                    'titulo': 'Hipertensão Estágio 2',
                    'mensagem': f'Pressão arterial elevada: {medicao.pressao_sistolica}/{medicao.pressao_diastolica} mmHg. Consulte seu médico.'
                })
        
                # Verificar glicemia
        if medicao.glicemia_jejum_mg_dl:
            if medicao.glicemia_jejum_mg_dl >= configuracoes.limite_glicemia_jejum_alerta:
                alertas.append({
                    'nivel': 'alto',
                    'titulo': 'Glicemia Elevada em Jejum',
                    'mensagem': f'Glicemia em jejum elevada: {medicao.glicemia_jejum_mg_dl} mg/dL. Valor acima do limite recomendado.'
                })
    
    # Verificar frequência cardíaca
    if medicao.frequencia_cardiaca_bpm:
        if medicao.frequencia_cardiaca_bpm >= configuracoes.limite_frequencia_cardiaca_alerta:
            alertas.append({
                'nivel': 'moderado',
                'titulo': 'Frequência Cardíaca Elevada',
                'mensagem': f'Frequência cardíaca elevada: {medicao.frequencia_cardiaca_bpm} bpm.'
            })
        elif medicao.frequencia_cardiaca_bpm < 50:
            alertas.append({
                'nivel': 'moderado',
                'titulo': 'Bradicardia',
                'mensagem': f'Frequência cardíaca baixa: {medicao.frequencia_cardiaca_bpm} bpm.'
            })
    
    # Verificar saturação de oxigênio
    if medicao.saturacao_oxigenio_percentual:
        if medicao.saturacao_oxigenio_percentual < 94:
            alertas.append({
                'nivel': 'alto',
                'titulo': 'Saturação de Oxigênio Baixa',
                'mensagem': f'Saturação de oxigênio baixa: {medicao.saturacao_oxigenio_percentual}%.'
            })
        elif medicao.saturacao_oxigenio_percentual < 90:
            alertas.append({
                'nivel': 'critico',
                'titulo': 'Hipoxemia',
                'mensagem': f'Saturação de oxigênio crítica: {medicao.saturacao_oxigenio_percentual}%. Procure atendimento médico.'
            })
    
    # Se houver alertas, registrar no serviço de alertas
    if alertas:
        from .servico_alertas import ServicoAlertas
        servico_alertas = ServicoAlertas(self.sessao)
        
        for alerta_info in alertas:
            servico_alertas.criar_alerta(
                usuario_id=usuario.id,
                tipo_alerta='medicao',
                nivel=alerta_info['nivel'],
                titulo=alerta_info['titulo'],
                mensagem=alerta_info['mensagem'],
                dados_origem={
                    'medicao_id': str(medicao.id),
                    'tipo_medicao': medicao.tipo_medicao.value,
                    'valores': medicao.to_dict()
                }
            )

def obter_medicoes_usuario(
    self,
    usuario_id: str,
    tipo_medicao: Optional[str] = None,
    data_inicio: Optional[datetime] = None,
    data_fim: Optional[datetime] = None,
    limite: int = 100,
    pagina: int = 1
) -> Tuple[List[MedicaoSaude], int]:
    """
    Obtém medições do usuário com filtros
    
    Args:
        usuario_id: ID do usuário
        tipo_medicao: Tipo de medição para filtrar
        data_inicio: Data inicial para filtro
        data_fim: Data final para filtro
        limite: Número máximo de resultados por página
        pagina: Número da página
        
    Returns:
        Tuple[List[MedicaoSaude], int]: Lista de medições e total
    """
    try:
        query = self.sessao.query(MedicaoSaude).filter(
            MedicaoSaude.usuario_id == usuario_id
        )
        
        # Aplicar filtros
        if tipo_medicao:
            query = query.filter(MedicaoSaude.tipo_medicao == tipo_medicao)
        
        if data_inicio:
            query = query.filter(MedicaoSaude.data_hora_medicao >= data_inicio)
        
        if data_fim:
            query = query.filter(MedicaoSaude.data_hora_medicao <= data_fim)
        
        # Calcular total
        total = query.count()
        
        # Aplicar paginação
        offset = (pagina - 1) * limite
        medicoes = query.order_by(desc(MedicaoSaude.data_hora_medicao))\
                       .offset(offset)\
                       .limit(limite)\
                       .all()
        
        return medicoes, total
        
    except Exception as erro:
        logger.error(f"Erro ao obter medições: {erro}")
        raise

def obter_estatisticas_usuario(
    self,
    usuario_id: str,
    periodo_dias: int = 30
) -> Dict[str, Any]:
    """
    Calcula estatísticas das medições do usuário
    
    Args:
        usuario_id: ID do usuário
        periodo_dias: Número de dias para análise
        
    Returns:
        Dict: Estatísticas calculadas
    """
    try:
        data_limite = datetime.utcnow() - timedelta(days=periodo_dias)
        
        # Consultar medições do período
        medicoes = self.sessao.query(MedicaoSaude).filter(
            MedicaoSaude.usuario_id == usuario_id,
            MedicaoSaude.data_hora_medicao >= data_limite
        ).all()
        
        if not medicoes:
            return {
                'total_medicoes': 0,
                'periodo_dias': periodo_dias,
                'mensagem': 'Nenhuma medição encontrada no período'
            }
        
        # Inicializar estruturas para estatísticas
        estatisticas = {
            'total_medicoes': len(medicoes),
            'periodo_dias': periodo_dias,
            'tipos_medicao': {},
            'tendencias': {}
        }
        
        # Agrupar por tipo de medição
        tipos_medicao = {}
        for medicao in medicoes:
            tipo = medicao.tipo_medicao.value
            if tipo not in tipos_medicao:
                tipos_medicao[tipo] = []
            tipos_medicao[tipo].append(medicao)
        
        # Calcular estatísticas por tipo
        for tipo, lista_medicoes in tipos_medicao.items():
            estatisticas_tipo = self._calcular_estatisticas_tipo(lista_medicoes)
            estatisticas['tipos_medicao'][tipo] = estatisticas_tipo
        
        # Calcular tendências
        estatisticas['tendencias'] = self._calcular_tendencias(medicoes)
        
        # Calcular compliance (frequência de medições)
        estatisticas['compliance'] = self._calcular_compliance(medicoes, periodo_dias)
        
        return estatisticas
        
    except Exception as erro:
        logger.error(f"Erro ao calcular estatísticas: {erro}")
        raise

def _calcular_estatisticas_tipo(self, medicoes: List[MedicaoSaude]) -> Dict[str, Any]:
    """Calcula estatísticas para um tipo específico de medição"""
    if not medicoes:
        return {}
    
    tipo = medicoes[0].tipo_medicao.value
    estatisticas = {
        'quantidade': len(medicoes),
        'primeira_medicao': min(m.data_hora_medicao for m in medicoes).isoformat(),
        'ultima_medicao': max(m.data_hora_medicao for m in medicoes).isoformat(),
    }
    
    # Estatísticas específicas por tipo
    if tipo == 'pressao_arterial':
        sistolicas = [m.pressao_sistolica for m in medicoes if m.pressao_sistolica]
        diastolicas = [m.pressao_diastolica for m in medicoes if m.pressao_diastolica]
        
        if sistolicas and diastolicas:
            estatisticas.update({
                'sistolica_media': round(statistics.mean(sistolicas), 1),
                'sistolica_min': min(sistolicas),
                'sistolica_max': max(sistolicas),
                'diastolica_media': round(statistics.mean(diastolicas), 1),
                'diastolica_min': min(diastolicas),
                'diastolica_max': max(diastolicas),
                'classificacoes': self._contar_classificacoes(medicoes)
            })
    
    elif tipo == 'glicemia':
        valores_jejum = [m.glicemia_jejum_mg_dl for m in medicoes if m.glicemia_jejum_mg_dl]
        if valores_jejum:
            estatisticas.update({
                'jejum_media': round(statistics.mean(valores_jejum), 1),
                'jejum_min': min(valores_jejum),
                'jejum_max': max(valores_jejum),
                'jejum_acima_limite': sum(1 for v in valores_jejum if v >= 126)
            })
    
    elif tipo == 'frequencia_cardiaca':
        valores = [m.frequencia_cardiaca_bpm for m in medicoes if m.frequencia_cardiaca_bpm]
        if valores:
            estatisticas.update({
                'media': round(statistics.mean(valores), 1),
                'min': min(valores),
                'max': max(valores),
                'variabilidade': round(statistics.stdev(valores), 1) if len(valores) > 1 else 0
            })
    
    return estatisticas

def _contar_classificacoes(self, medicoes: List[MedicaoSaude]) -> Dict[str, int]:
    """Conta classificações de pressão arterial"""
    classificacoes = {}
    for medicao in medicoes:
        if medicao.classificacao_pressao:
            classificacao = medicao.classificacao_pressao.value
            classificacoes[classificacao] = classificacoes.get(classificacao, 0) + 1
    return classificacoes

def _calcular_tendencias(self, medicoes: List[MedicaoSaude]) -> Dict[str, Any]:
    """Calcula tendências das medições"""
    if len(medicoes) < 2:
        return {'mensagem': 'Dados insuficientes para análise de tendência'}
    
    # Agrupar por dia
    medicoes_por_dia = {}
    for medicao in medicoes:
        data = medicao.data_hora_medicao.date()
        if data not in medicoes_por_dia:
            medicoes_por_dia[data] = []
        medicoes_por_dia[data].append(medicao)
    
    # Analisar tendência de pressão arterial
    tendencias = {
        'pressao_arterial': self._analisar_tendencia_pressao(medicoes_por_dia),
        'glicemia': self._analisar_tendencia_glicemia(medicoes_por_dia),
        'frequencia_cardiaca': self._analisar_tendencia_fc(medicoes_por_dia)
    }
    
    return tendencias

def _analisar_tendencia_pressao(self, medicoes_por_dia: Dict) -> Dict[str, Any]:
    """Analisa tendência da pressão arterial"""
    dias_ordenados = sorted(medicoes_por_dia.keys())
    
    if len(dias_ordenados) < 3:
        return {'status': 'dados_insuficientes'}
    
    # Calcular média móvel
    medias_sistolicas = []
    medias_diastolicas = []
    
    for dia in dias_ordenados[-7:]:  # Últimos 7 dias
        medicoes_dia = [m for m in medicoes_por_dia[dia] if m.pressao_sistolica and m.pressao_diastolica]
        if medicoes_dia:
            medias_sistolicas.append(statistics.mean([m.pressao_sistolica for m in medicoes_dia]))
            medias_diastolicas.append(statistics.mean([m.pressao_diastolica for m in medicoes_dia]))
    
    if len(medias_sistolicas) >= 3:
        # Calcular tendência simples
        primeira_sistolica = medias_sistolicas[0]
        ultima_sistolica = medias_sistolicas[-1]
        
        primeira_diastolica = medias_diastolicas[0]
        ultima_diastolica = medias_diastolicas[-1]
        
        tendencia_sistolica = "estavel"
        if ultima_sistolica - primeira_sistolica > 5:
            tendencia_sistolica = "aumentando"
        elif primeira_sistolica - ultima_sistolica > 5:
            tendencia_sistolica = "diminuindo"
        
        tendencia_diastolica = "estavel"
        if ultima_diastolica - primeira_diastolica > 3:
            tendencia_diastolica = "aumentando"
        elif primeira_diastolica - ultima_diastolica > 3:
            tendencia_diastolica = "diminuindo"
        
        return {
            'status': 'analisado',
            'tendencia_sistolica': tendencia_sistolica,
            'tendencia_diastolica': tendencia_diastolica,
            'variacao_sistolica': round(ultima_sistolica - primeira_sistolica, 1),
            'variacao_diastolica': round(ultima_diastolica - primeira_diastolica, 1)
        }
    
    return {'status': 'dados_insuficientes'}

def _analisar_tendencia_glicemia(self, medicoes_por_dia: Dict) -> Dict[str, Any]:
    """Analisa tendência da glicemia"""
    # Implementação similar à pressão arterial
    return {'status': 'implementar'}

def _analisar_tendencia_fc(self, medicoes_por_dia: Dict) -> Dict[str, Any]:
    """Analisa tendência da frequência cardíaca"""
    # Implementação similar à pressão arterial
    return {'status': 'implementar'}

def _calcular_compliance(self, medicoes: List[MedicaoSaude], periodo_dias: int) -> Dict[str, Any]:
    """Calcula compliance (aderência às medições)"""
    if periodo_dias <= 0:
        return {'percentual': 0, 'dias_com_medicoes': 0}
    
    # Contar dias únicos com medições
    dias_com_medicoes = set()
    for medicao in medicoes:
        dias_com_medicoes.add(medicao.data_hora_medicao.date())
    
    total_dias_com_medicoes = len(dias_com_medicoes)
    percentual = round((total_dias_com_medicoes / periodo_dias) * 100, 1)
    
    return {
        'percentual': percentual,
        'dias_com_medicoes': total_dias_com_medicoes,
        'dias_sem_medicoes': periodo_dias - total_dias_com_medicoes,
        'classificacao': self._classificar_compliance(percentual)
    }

def _classificar_compliance(self, percentual: float) -> str:
    """Classifica o nível de compliance"""
    if percentual >= 90:
        return "excelente"
    elif percentual >= 70:
        return "bom"
    elif percentual >= 50:
        return "regular"
    else:
        return "baixo"

def obter_ultima_medicao(self, usuario_id: str, tipo_medicao: str) -> Optional[MedicaoSaude]:
    """Obtém a última medição de um tipo específico"""
    try:
        return self.sessao.query(MedicaoSaude).filter(
            MedicaoSaude.usuario_id == usuario_id,
            MedicaoSaude.tipo_medicao == tipo_medicao
        ).order_by(desc(MedicaoSaude.data_hora_medicao)).first()
    except Exception as erro:
        logger.error(f"Erro ao obter última medição: {erro}")
        return None

def gerar_relatorio_diario(self, usuario_id: str, data: Optional[date] = None) -> Dict[str, Any]:
    """
    Gera relatório diário de medições
    
    Args:
        usuario_id: ID do usuário
        data: Data do relatório (hoje se None)
        
    Returns:
        Dict: Relatório diário
    """
    if not data:
        data = datetime.utcnow().date()
    
    data_inicio = datetime.combine(data, datetime.min.time())
    data_fim = datetime.combine(data, datetime.max.time())
    
    # Obter medições do dia
    medicoes, _ = self.obter_medicoes_usuario(
        usuario_id=usuario_id,
        data_inicio=data_inicio,
        data_fim=data_fim,
        limite=1000
    )
    
    # Organizar por tipo de medição
    relatorio = {
        'data': data.isoformat(),
        'total_medicoes': len(medicoes),
        'medicoes_por_tipo': {},
        'resumo': {},
        'alertas': []
    }
    
    for medicao in medicoes:
        tipo = medicao.tipo_medicao.value
        if tipo not in relatorio['medicoes_por_tipo']:
            relatorio['medicoes_por_tipo'][tipo] = []
        relatorio['medicoes_por_tipo'][tipo].append(medicao.to_dict())
    
    # Gerar resumo por tipo
    for tipo, lista_medicoes in relatorio['medicoes_por_tipo'].items():
        if lista_medicoes:
            if tipo == 'pressao_arterial':
                sistolicas = [m['pressao_sistolica'] for m in lista_medicoes if m.get('pressao_sistolica')]
                diastolicas = [m['pressao_diastolica'] for m in lista_medicoes if m.get('pressao_diastolica')]
                
                if sistolicas and diastolicas:
                    relatorio['resumo'][tipo] = {
                        'media': f"{statistics.mean(sistolicas):.0f}/{statistics.mean(diastolicas):.0f}",
                        'minima': f"{min(sistolicas)}/{min(diastolicas)}",
                        'maxima': f"{max(sistolicas)}/{max(diastolicas)}"
                    }
            
            elif tipo == 'glicemia':
                valores = [m['glicemia_jejum_mg_dl'] for m in lista_medicoes if m.get('glicemia_jejum_mg_dl')]
                if valores:
                    relatorio['resumo'][tipo] = {
                        'media': statistics.mean(valores),
                        'minima': min(valores),
                        'maxima': max(valores)
                    }
    
    return relatorio

def excluir_medicao(self, medicao_id: str, usuario_id: str) -> bool:
    """
    Exclui uma medição específica
    
    Args:
        medicao_id: ID da medição
        usuario_id: ID do usuário (para verificação de permissão)
        
    Returns:
        bool: True se excluído com sucesso
    """
    try:
        medicao = self.sessao.query(MedicaoSaude).filter(
            MedicaoSaude.id == medicao_id,
            MedicaoSaude.usuario_id == usuario_id
        ).first()
        
        if not medicao:
            logger.warning(f"Medição {medicao_id} não encontrada ou usuário não tem permissão")
            return False
        
        self.sessao.delete(medicao)
        self.sessao.commit()
        
        logger.info(f"Medição {medicao_id} excluída por usuário {usuario_id}")
        return True
        
    except Exception as erro:
        self.sessao.rollback()
        logger.error(f"Erro ao excluir medição: {erro}")
        return False