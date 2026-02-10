"""
Serviço para geração e gerenciamento de recomendações personalizadas
"""

import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta, date
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func, text
import random
from enum import Enum

from ..modelos.modelos_saude import RecomendacaoPersonalizada
from ..modelos.modelos_usuario import Usuario, PerfilSaude
from ..modelos.modelos_saude import MedicaoSaude
from ..nucleo.configuracoes import configuracoes

logger = logging.getLogger(__name__)


class CategoriaRecomendacao(str, Enum):
    """Categorias de recomendações"""
    ALIMENTACAO = "alimentacao"
    EXERCICIO = "exercicio"
    MEDICACAO = "medicacao"
    MONITORAMENTO = "monitoramento"
    CONSULTA = "consulta"
    EXAME = "exame"
    ESTILO_VIDA = "estilo_vida"
    EMERGENCIA = "emergencia"


class PrioridadeRecomendacao(str, Enum):
    """Prioridades de recomendações"""
    BAIXA = "baixa"
    MEDIA = "media"
    ALTA = "alta"
    URGENTE = "urgente"


class ServicoRecomendacoes:
    """Serviço para gerenciar recomendações personalizadas"""
    
    def __init__(self, sessao: Session):
        self.sessao = sessao
        
        # Banco de conhecimento de recomendações
        self.recomendacoes_base = self._carregar_recomendacoes_base()
    
    def _carregar_recomendacoes_base(self) -> Dict[str, List[Dict[str, Any]]]:
        """Carrega o banco de conhecimento de recomendações"""
        return {
            CategoriaRecomendacao.ALIMENTACAO: [
                {
                    "titulo": "Reduza o consumo de sal",
                    "descricao": "Limite o consumo de sal a menos de 5g por dia (1 colher de chá)",
                    "prioridade": PrioridadeRecomendacao.ALTA,
                    "condicoes": ["hipertensao_diagnosticada", "pressao_elevada"],
                    "evidencia": ["Diretrizes Brasileiras de Hipertensão"]
                },
                {
                    "titulo": "Aumente consumo de frutas e vegetais",
                    "descricao": "Consuma pelo menos 5 porções de frutas e vegetais por dia",
                    "prioridade": PrioridadeRecomendacao.MEDIA,
                    "condicoes": [],
                    "evidencia": ["OMS - Alimentação Saudável"]
                },
                {
                    "titulo": "Reduza alimentos processados",
                    "descricao": "Evite alimentos ultraprocessados ricos em sódio e açúcar",
                    "prioridade": PrioridadeRecomendacao.MEDIA,
                    "condicoes": ["sobrepeso", "diabetes_diagnosticada"],
                    "evidencia": ["Guia Alimentar para População Brasileira"]
                }
            ],
            CategoriaRecomendacao.EXERCICIO: [
                {
                    "titulo": "Atividade física regular",
                    "descricao": "Realize 150 minutos de atividade física moderada por semana",
                    "prioridade": PrioridadeRecomendacao.ALTA,
                    "condicoes": ["sedentario"],
                    "evidencia": ["OMS - Atividade Física"]
                },
                {
                    "titulo": "Exercícios de força",
                    "descricao": "Inclua exercícios de força 2-3 vezes por semana",
                    "prioridade": PrioridadeRecomendacao.MEDIA,
                    "condicoes": [],
                    "evidencia": ["American Heart Association"]
                }
            ],
            CategoriaRecomendacao.MONITORAMENTO: [
                {
                    "titulo": "Monitoramento diário da pressão",
                    "descricao": "Meça sua pressão arterial diariamente, pela manhã e à noite",
                    "prioridade": PrioridadeRecomendacao.ALTA,
                    "condicoes": ["hipertensao_diagnosticada", "pressao_elevada"],
                    "evidencia": ["Diretrizes de Monitoramento Ambulatorial"]
                },
                {
                    "titulo": "Controle glicêmico",
                    "descricao": "Monitore sua glicemia em jejum regularmente",
                    "prioridade": PrioridadeRecomendacao.ALTA,
                    "condicoes": ["diabetes_diagnosticada", "glicemia_elevada"],
                    "evidencia": ["Diretrizes da Sociedade Brasileira de Diabetes"]
                }
            ]
        }
    
    def gerar_recomendacoes_personalizadas(
        self,
        usuario_id: str,
        contexto: Optional[Dict[str, Any]] = None
    ) -> List[RecomendacaoPersonalizada]:
        """
        Gera recomendações personalizadas para o usuário
        
        Args:
            usuario_id: ID do usuário
            contexto: Contexto adicional para geração
            
        Returns:
            List[RecomendacaoPersonalizada]: Lista de recomendações geradas
        """
        try:
            # Buscar informações do usuário
            usuario = self.sessao.query(Usuario).get(usuario_id)
            if not usuario:
                raise ValueError("Usuário não encontrado")
            
            perfil = usuario.perfil_saude
            medicoes_recentes = self._obter_medicoes_recentes(usuario_id)
            
            # Analisar perfil e medições
            condicoes_usuario = self._analisar_condicoes_usuario(perfil, medicoes_recentes)
            
            # Gerar recomendações baseadas nas condições
            recomendacoes = []
            categorias_prioritarias = self._identificar_categorias_prioritarias(condicoes_usuario)
            
            for categoria in categorias_prioritarias:
                recomendacoes_categoria = self._gerar_recomendacoes_para_categoria(
                    categoria, condicoes_usuario, usuario, contexto
                )
                recomendacoes.extend(recomendacoes_categoria[:2])  # Limitar a 2 por categoria
            
            # Salvar recomendações
            recomendacoes_salvas = []
            for recomendacao in recomendacoes:
                recomendacao_salva = RecomendacaoPersonalizada(
                    usuario_id=usuario_id,
                    titulo=recomendacao["titulo"],
                    descricao=recomendacao["descricao"],
                    categoria=recomendacao["categoria"],
                    prioridade=recomendacao["prioridade"],
                    status="pendente",
                    fonte_recomendacao="sistema",
                    data_criacao=date.today(),
                    data_validade=date.today() + timedelta(days=7)
                )
                
                # Preencher campos adicionais
                if "subcategoria" in recomendacao:
                    recomendacao_salva.subcategoria = recomendacao["subcategoria"]
                
                if "acao_requerida" in recomendacao:
                    recomendacao_salva.acao_requerida = recomendacao["acao_requerida"]
                
                if "detalhes_acao" in recomendacao:
                    recomendacao_salva.detalhes_acao = recomendacao["detalhes_acao"]
                
                self.sessao.add(recomendacao_salva)
                recomendacoes_salvas.append(recomendacao_salva)
            
            self.sessao.commit()
            
            logger.info(f"Geradas {len(recomendacoes_salvas)} recomendações para usuário {usuario_id}")
            
            return recomendacoes_salvas
            
        except Exception as erro:
            self.sessao.rollback()
            logger.error(f"Erro ao gerar recomendações: {erro}")
            raise
    
    def _obter_medicoes_recentes(self, usuario_id: str) -> List[MedicaoSaude]:
        """Obtém medições recentes do usuário"""
        data_limite = datetime.utcnow() - timedelta(days=7)
        
        medicoes = self.sessao.query(MedicaoSaude).filter(
            MedicaoSaude.usuario_id == usuario_id,
            MedicaoSaude.data_hora_medicao >= data_limite
        ).order_by(desc(MedicaoSaude.data_hora_medicao)).limit(20).all()
        
        return medicoes
    
    def _analisar_condicoes_usuario(
        self,
        perfil: Optional[PerfilSaude],
        medicoes: List[MedicaoSaude]
    ) -> Dict[str, bool]:
        """Analisa condições do usuário baseadas em perfil e medições"""
        condicoes = {
            "hipertensao_diagnosticada": False,
            "pressao_elevada": False,
            "diabetes_diagnosticada": False,
            "glicemia_elevada": False,
            "sobrepeso": False,
            "obesidade": False,
            "sedentario": False,
            "fumante": False,
            "colesterol_elevado": False
        }
        
        # Analisar perfil
        if perfil:
            if perfil.hipertensao_diagnosticada:
                condicoes["hipertensao_diagnosticada"] = True
            
            if perfil.diabetes_diagnosticada:
                condicoes["diabetes_diagnosticada"] = True
            
            if perfil.imc:
                if 25 <= perfil.imc < 30:
                    condicoes["sobrepeso"] = True
                elif perfil.imc >= 30:
                    condicoes["obesidade"] = True
            
            if perfil.atividade_fisica in ["sedentario", "leve"]:
                condicoes["sedentario"] = True
            
            if perfil.tabagismo_status in ["fumante_ocasional", "fumante_frequente"]:
                condicoes["fumante"] = True
        
        # Analisar medições
        pressoes_sistolicas = [m.pressao_sistolica for m in medicoes if m.pressao_sistolica]
        pressoes_diastolicas = [m.pressao_diastolica for m in medicoes if m.pressao_diastolica]
        glicemias = [m.glicemia_jejum_mg_dl for m in medicoes if m.glicemia_jejum_mg_dl]
        
        if pressoes_sistolicas and pressoes_diastolicas:
            media_sistolica = sum(pressoes_sistolicas) / len(pressoes_sistolicas)
            media_diastolica = sum(pressoes_diastolicas) / len(pressoes_diastolicas)
            
            if media_sistolica >= 130 or media_diastolica >= 85:
                condicoes["pressao_elevada"] = True
        
        if glicemias:
            media_glicemia = sum(glicemias) / len(glicemias)
            if media_glicemia >= 100:
                condicoes["glicemia_elevada"] = True
        
        return condicoes
    
    def _identificar_categorias_prioritarias(
        self,
        condicoes: Dict[str, bool]
    ) -> List[CategoriaRecomendacao]:
        """Identifica categorias prioritárias baseadas nas condições"""
        categorias = set()
        
        # Mapeamento condição -> categoria
        mapeamento = {
            "hipertensao_diagnosticada": [CategoriaRecomendacao.ALIMENTACAO, CategoriaRecomendacao.EXERCICIO, CategoriaRecomendacao.MONITORAMENTO],
            "pressao_elevada": [CategoriaRecomendacao.MONITORAMENTO, CategoriaRecomendacao.ALIMENTACAO],
            "diabetes_diagnosticada": [CategoriaRecomendacao.ALIMENTACAO, CategoriaRecomendacao.MONITORAMENTO],
            "glicemia_elevada": [CategoriaRecomendacao.MONITORAMENTO, CategoriaRecomendacao.ALIMENTACAO],
            "sobrepeso": [CategoriaRecomendacao.EXERCICIO, CategoriaRecomendacao.ALIMENTACAO],
            "obesidade": [CategoriaRecomendacao.EXERCICIO, CategoriaRecomendacao.ALIMENTACAO],
            "sedentario": [CategoriaRecomendacao.EXERCICIO],
            "fumante": [CategoriaRecomendacao.ESTILO_VIDA]
        }
        
        for condicao, ativa in condicoes.items():
            if ativa and condicao in mapeamento:
                categorias.update(mapeamento[condicao])
        
        # Se nenhuma condição específica, recomendações gerais
        if not categorias:
            categorias = [
                CategoriaRecomendacao.ALIMENTACAO,
                CategoriaRecomendacao.EXERCICIO,
                CategoriaRecomendacao.ESTILO_VIDA
            ]
        
        return list(categorias)
    
    def _gerar_recomendacoes_para_categoria(
        self,
        categoria: CategoriaRecomendacao,
        condicoes: Dict[str, bool],
        usuario: Usuario,
        contexto: Optional[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Gera recomendações específicas para uma categoria"""
        recomendacoes = []
        
        # Recomendações da base de conhecimento
        if categoria.value in self.recomendacoes_base:
            for recomendacao_base in self.recomendacoes_base[categoria.value]:
                # Verificar se a recomendação se aplica
                if self._recomendacao_aplicavel(recomendacao_base, condicoes):
                    recomendacoes.append({
                        **recomendacao_base,
                        "categoria": categoria.value
                    })
        
        # Recomendações dinâmicas baseadas em contexto
        if contexto and "medicoes_anormais" in contexto:
            recomendacoes.extend(
                self._gerar_recomendacoes_contexto(categoria, contexto, usuario)
            )
        
        # Ordenar por prioridade
        prioridade_ordem = {
            PrioridadeRecomendacao.URGENTE: 0,
            PrioridadeRecomendacao.ALTA: 1,
            PrioridadeRecomendacao.MEDIA: 2,
            PrioridadeRecomendacao.BAIXA: 3
        }
        
        recomendacoes.sort(key=lambda x: prioridade_ordem.get(x["prioridade"], 4))
        
        return recomendacoes
    
    def _recomendacao_aplicavel(
        self,
        recomendacao: Dict[str, Any],
        condicoes: Dict[str, bool]
    ) -> bool:
        """Verifica se uma recomendação se aplica às condições do usuário"""
        condicoes_necessarias = recomendacao.get("condicoes", [])
        
        if not condicoes_necessarias:
            return True
        
        for condicao in condicoes_necessarias:
            if condicoes.get(condicao, False):
                return True
        
        return False
    
    def _gerar_recomendacoes_contexto(
        self,
        categoria: CategoriaRecomendacao,
        contexto: Dict[str, Any],
        usuario: Usuario
    ) -> List[Dict[str, Any]]:
        """Gera recomendações baseadas em contexto específico"""
        recomendacoes = []
        
        if categoria == CategoriaRecomendacao.MONITORAMENTO:
            if "pressao_muito_alta" in contexto.get("medicoes_anormais", []):
                recomendacoes.append({
                    "titulo": "Pressão arterial muito elevada",
                    "descricao": "Sua pressão arterial está consistentemente acima de 140/90 mmHg. "
                                "Consulte um médico para ajuste do tratamento.",
                    "prioridade": PrioridadeRecomendacao.URGENTE,
                    "categoria": CategoriaRecomendacao.MONITORAMENTO.value,
                    "subcategoria": "pressao_arterial",
                    "acao_requerida": True,
                    "detalhes_acao": "Agendar consulta com cardiologista"
                })
        
        elif categoria == CategoriaRecomendacao.CONSULTA:
            # Verificar última consulta
            ultima_consulta = self._obter_ultima_consulta(usuario.id)
            if ultima_consulta:
                meses_desde_consulta = (date.today() - ultima_consulta).days // 30
                if meses_desde_consulta >= 6:
                    recomendacoes.append({
                        "titulo": "Consulta de rotina atrasada",
                        "descricao": f"Faz {meses_desde_consulta} meses desde sua última consulta. "
                                    "Agende uma consulta de acompanhamento.",
                        "prioridade": PrioridadeRecomendacao.MEDIA,
                        "categoria": CategoriaRecomendacao.CONSULTA.value,
                        "acao_requerida": True,
                        "detalhes_acao": "Agendar consulta médica de rotina"
                    })
        
        return recomendacoes
    
    def _obter_ultima_consulta(self, usuario_id: str) -> Optional[date]:
        """Obtém a data da última consulta do usuário"""
        from ..modelos.modelos_saude import ConsultaMedica
        
        ultima_consulta = self.sessao.query(ConsultaMedica).filter(
            ConsultaMedica.usuario_id == usuario_id,
            ConsultaMedica.status == "realizada"
        ).order_by(desc(ConsultaMedica.data_hora_consulta)).first()
        
        return ultima_consulta.data_hora_consulta.date() if ultima_consulta else None
    
    def obter_recomendacoes_usuario(
        self,
        usuario_id: str,
        status: Optional[str] = None,
        categoria: Optional[str] = None,
        prioridade: Optional[str] = None,
        limite: int = 20,
        pagina: int = 1
    ) -> Tuple[List[RecomendacaoPersonalizada], int]:
        """
        Obtém recomendações do usuário com filtros
        
        Args:
            usuario_id: ID do usuário
            status: Filtrar por status
            categoria: Filtrar por categoria
            prioridade: Filtrar por prioridade
            limite: Número máximo de resultados
            pagina: Número da página
            
        Returns:
            Tuple[List[RecomendacaoPersonalizada], int]: Lista de recomendações e total
        """
        try:
            query = self.sessao.query(RecomendacaoPersonalizada).filter(
                RecomendacaoPersonalizada.usuario_id == usuario_id
            )
            
            # Aplicar filtros
            if status:
                query = query.filter(RecomendacaoPersonalizada.status == status)
            
            if categoria:
                query = query.filter(RecomendacaoPersonalizada.categoria == categoria)
            
            if prioridade:
                query = query.filter(RecomendacaoPersonalizada.prioridade == prioridade)
            
            # Não mostrar expiradas
            query = query.filter(
                or_(
                    RecomendacaoPersonalizada.data_validade.is_(None),
                    RecomendacaoPersonalizada.data_validade >= date.today()
                )
            )
            
            # Calcular total
            total = query.count()
            
            # Aplicar paginação
            offset = (pagina - 1) * limite
            recomendacoes = query.order_by(
                desc(RecomendacaoPersonalizada.prioridade),
                desc(RecomendacaoPersonalizada.created_at)
            ).offset(offset).limit(limite).all()
            
            return recomendacoes, total
            
        except Exception as erro:
            logger.error(f"Erro ao obter recomendações: {erro}")
            raise
    
    def marcar_como_concluida(
        self,
        recomendacao_id: str,
        usuario_id: str,
        feedback: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Marca uma recomendação como concluída
        
        Args:
            recomendacao_id: ID da recomendação
            usuario_id: ID do usuário
            feedback: Feedback do usuário sobre a recomendação
            
        Returns:
            bool: True se atualizada com sucesso
        """
        try:
            recomendacao = self.sessao.query(RecomendacaoPersonalizada).filter(
                RecomendacaoPersonalizada.id == recomendacao_id,
                RecomendacaoPersonalizada.usuario_id == usuario_id
            ).first()
            
            if not recomendacao:
                logger.warning(f"Recomendação {recomendacao_id} não encontrada")
                return False
            
            recomendacao.status = "concluida"
            recomendacao.data_conclusao = date.today()
            
            # Registrar feedback se fornecido
            if feedback:
                if "dificuldade_execucao" in feedback:
                    recomendacao.dificuldade_execucao = feedback["dificuldade_execucao"]
                
                if "satisfacao_usuario" in feedback:
                    recomendacao.satisfacao_usuario = feedback["satisfacao_usuario"]
                
                if "feedback_texto" in feedback:
                    recomendacao.feedback_usuario = feedback["feedback_texto"]
                
                if "eficacia_percebida" in feedback:
                    recomendacao.eficacia_percebida = feedback["eficacia_percebida"]
            
            self.sessao.commit()
            
            logger.info(f"Recomendação {recomendacao_id} marcada como concluída")
            
            return True
            
        except Exception as erro:
            self.sessao.rollback()
            logger.error(f"Erro ao marcar recomendação como concluída: {erro}")
            return False
    
    def adiar_recomendacao(
        self,
        recomendacao_id: str,
        usuario_id: str,
        dias_adiamento: int = 3,
        motivo: Optional[str] = None
    ) -> bool:
        """
        Adia uma recomendação
        
        Args:
            recomendacao_id: ID da recomendação
            usuario_id: ID do usuário
            dias_adiamento: Número de dias para adiar
            motivo: Motivo do adiamento
            
        Returns:
            bool: True se adiada com sucesso
        """
        try:
            recomendacao = self.sessao.query(RecomendacaoPersonalizada).filter(
                RecomendacaoPersonalizada.id == recomendacao_id,
                RecomendacaoPersonalizada.usuario_id == usuario_id
            ).first()
            
            if not recomendacao:
                logger.warning(f"Recomendação {recomendacao_id} não encontrada")
                return False
            
            recomendacao.status = "adiada"
            recomendacao.data_validade = date.today() + timedelta(days=dias_adiamento)
            
            if motivo:
                if recomendacao.observacoes:
                    recomendacao.observacoes += f"\nAdiada em {date.today()}: {motivo}"
                else:
                    recomendacao.observacoes = f"Adiada em {date.today()}: {motivo}"
            
            self.sessao.commit()
            
            logger.info(f"Recomendação {recomendacao_id} adiada por {dias_adiamento} dias")
            
            return True
            
        except Exception as erro:
            self.sessao.rollback()
            logger.error(f"Erro ao adiar recomendação: {erro}")
            return False
    
    def ignorar_recomendacao(
        self,
        recomendacao_id: str,
        usuario_id: str,
        motivo: Optional[str] = None
    ) -> bool:
        """
        Ignora uma recomendação
        
        Args:
            recomendacao_id: ID da recomendação
            usuario_id: ID do usuário
            motivo: Motivo para ignorar
            
        Returns:
            bool: True se ignorada com sucesso
        """
        try:
            recomendacao = self.sessao.query(RecomendacaoPersonalizada).filter(
                RecomendacaoPersonalizada.id == recomendacao_id,
                RecomendacaoPersonalizada.usuario_id == usuario_id
            ).first()
            
            if not recomendacao:
                logger.warning(f"Recomendação {recomendacao_id} não encontrada")
                return False
            
            recomendacao.status = "ignorada"
            
            if motivo:
                if recomendacao.observacoes:
                    recomendacao.observacoes += f"\nIgnorada em {date.today()}: {motivo}"
                else:
                    recomendacao.observacoes = f"Ignorada em {date.today()}: {motivo}"
            
            self.sessao.commit()
            
            logger.info(f"Recomendação {recomendacao_id} ignorada")
            
            return True
            
        except Exception as erro:
            self.sessao.rollback()
            logger.error(f"Erro ao ignorar recomendação: {erro}")
            return False
    
    def analisar_eficacia_recomendacoes(
        self,
        usuario_id: str,
        periodo_meses: int = 3
    ) -> Dict[str, Any]:
        """
        Analisa eficácia das recomendações concluídas
        
        Args:
            usuario_id: ID do usuário
            periodo_meses: Período para análise
            
        Returns:
            Dict: Análise de eficácia
        """
        try:
            data_limite = date.today() - timedelta(days=periodo_meses * 30)
            
            # Buscar recomendações concluídas no período
            recomendacoes = self.sessao.query(RecomendacaoPersonalizada).filter(
                RecomendacaoPersonalizada.usuario_id == usuario_id,
                RecomendacaoPersonalizada.status == "concluida",
                RecomendacaoPersonalizada.data_conclusao >= data_limite
            ).all()
            
            if not recomendacoes:
                return {
                    "total_recomendacoes": 0,
                    "periodo_meses": periodo_meses,
                    "mensagem": "Nenhuma recomendação concluída no período"
                }
            
            # Estatísticas gerais
            total_recomendacoes = len(recomendacoes)
            
            # Análise por categoria
            categorias = {}
            for recomendacao in recomendacoes:
                categoria = recomendacao.categoria
                if categoria not in categorias:
                    categorias[categoria] = {
                        "total": 0,
                        "satisfacao_media": 0,
                        "dificuldade_media": 0,
                        "eficacia_media": 0
                    }
                
                categorias[categoria]["total"] += 1
                
                if recomendacao.satisfacao_usuario:
                    categorias[categoria]["satisfacao_media"] += recomendacao.satisfacao_usuario
                
                if recomendacao.eficacia_percebida:
                    categorias[categoria]["eficacia_media"] += recomendacao.eficacia_percebida
            
            # Calcular médias
            for categoria in categorias:
                if categorias[categoria]["total"] > 0:
                    categorias[categoria]["satisfacao_media"] = round(
                        categorias[categoria]["satisfacao_media"] / categorias[categoria]["total"], 1
                    )
                    categorias[categoria]["eficacia_media"] = round(
                        categorias[categoria]["eficacia_media"] / categorias[categoria]["total"], 1
                    )
            
            # Taxa de conclusão por prioridade
            prioridades = {}
            for recomendacao in recomendacoes:
                prioridade = recomendacao.prioridade
                if prioridade not in prioridades:
                    prioridades[prioridade] = 0
                prioridades[prioridade] += 1
            
            # Recomendações mais eficazes
            recomendacoes_eficazes = sorted(
                [r for r in recomendacoes if r.eficacia_percebida],
                key=lambda x: x.eficacia_percebida,
                reverse=True
            )[:5]
            
            return {
                "periodo_analise_meses": periodo_meses,
                "estatisticas_gerais": {
                    "total_recomendacoes": total_recomendacoes,
                    "taxa_conclusao": self._calcular_taxa_conclusao(usuario_id, periodo_meses),
                    "satisfacao_media_geral": round(
                        sum(r.satisfacao_usuario for r in recomendacoes if r.satisfacao_usuario) /
                        len([r for r in recomendacoes if r.satisfacao_usuario]), 1
                    ) if any(r.satisfacao_usuario for r in recomendacoes) else None
                },
                "analise_por_categoria": categorias,
                "distribuicao_prioridades": prioridades,
                "recomendacoes_mais_eficazes": [
                    {
                        "id": str(r.id),
                        "titulo": r.titulo,
                        "categoria": r.categoria,
                        "eficacia_percebida": r.eficacia_percebida,
                        "satisfacao_usuario": r.satisfacao_usuario
                    }
                    for r in recomendacoes_eficazes
                ],
                "insights": self._gerar_insights_eficacia(recomendacoes)
            }
            
        except Exception as erro:
            logger.error(f"Erro ao analisar eficácia: {erro}")
            raise
    
    def _calcular_taxa_conclusao(
        self,
        usuario_id: str,
        periodo_meses: int
    ) -> float:
        """Calcula taxa de conclusão de recomendações"""
        data_limite = date.today() - timedelta(days=periodo_meses * 30)
        
        # Total de recomendações no período
        total = self.sessao.query(RecomendacaoPersonalizada).filter(
            RecomendacaoPersonalizada.usuario_id == usuario_id,
            RecomendacaoPersonalizada.created_at >= data_limite
        ).count()
        
        # Recomendações concluídas
        concluidas = self.sessao.query(RecomendacaoPersonalizada).filter(
            RecomendacaoPersonalizada.usuario_id == usuario_id,
            RecomendacaoPersonalizada.status == "concluida",
            RecomendacaoPersonalizada.created_at >= data_limite
        ).count()
        
        return round((concluidas / total * 100), 1) if total > 0 else 0
    
    def _gerar_insights_eficacia(
        self,
        recomendacoes: List[RecomendacaoPersonalizada]
    ) -> List[str]:
        """Gera insights baseados na eficácia das recomendações"""
        insights = []
        
        # Agrupar por categoria e calcular eficácia média
        eficacia_por_categoria = {}
        for recomendacao in recomendacoes:
            if recomendacao.eficacia_percebida:
                categoria = recomendacao.categoria
                if categoria not in eficacia_por_categoria:
                    eficacia_por_categoria[categoria] = []
                eficacia_por_categoria[categoria].append(recomendacao.eficacia_percebida)
        
        # Identificar categorias mais eficazes
        for categoria, valores in eficacia_por_categoria.items():
            if valores:
                media = sum(valores) / len(valores)
                if media >= 4:
                    insights.append(
                        f"Recomendações de {categoria} são muito eficazes para você "
                        f"(média: {media:.1f}/5)"
                    )
                elif media <= 2:
                    insights.append(
                        f"Recomendações de {categoria} têm baixa eficácia percebida "
                        f"(média: {media:.1f}/5)"
                    )
        
        # Identificar padrões de satisfação
        recomendacoes_com_feedback = [
            r for r in recomendacoes 
            if r.satisfacao_usuario and r.feedback_usuario
        ]
        
        if recomendacoes_com_feedback:
            # Verificar feedbacks negativos comuns
            feedbacks_negativos = [
                r.feedback_usuario.lower() 
                for r in recomendacoes_com_feedback 
                if r.satisfacao_usuario <= 2
            ]
            
            palavras_negativas = ["dificil", "complexo", "caro", "tempo"]
            for palavra in palavras_negativas:
                if any(palavra in feedback for feedback in feedbacks_negativos):
                    insights.append(
                        f"Algumas recomendações são percebidas como {palavra}. "
                        "Considere ajustar o nível de dificuldade."
                    )
        
        return insights[:3]  # Limitar a 3 insights