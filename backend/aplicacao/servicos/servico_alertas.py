"""
Serviço para gerenciamento de alertas e notificações
"""

import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func
import json

from ..modelos.modelos_sistema import AlertaNotificacao
from ..modelos.modelos_usuario import Usuario
from ..nucleo.configuracoes import configuracoes

logger = logging.getLogger(__name__)


class ServicoAlertas:
    """Serviço para gerenciar alertas e notificações"""
    
    def __init__(self, sessao: Session):
        self.sessao = sessao
    
    def criar_alerta(
        self,
        usuario_id: str,
        tipo_alerta: str,
        nivel: str,
        titulo: str,
        mensagem: str,
        dados_origem: Optional[Dict] = None,
        acoes_disponiveis: Optional[List[Dict]] = None,
        expiracao_horas: int = 24
    ) -> AlertaNotificacao:
        """
        Cria um novo alerta/notificação
        
        Args:
            usuario_id: ID do usuário
            tipo_alerta: Tipo do alerta
            nivel: Nível do alerta
            titulo: Título do alerta
            mensagem: Mensagem do alerta
            dados_origem: Dados que originaram o alerta
            acoes_disponiveis: Ações disponíveis para o usuário
            expiracao_horas: Horas até expirar
            
        Returns:
            AlertaNotificacao: Objeto do alerta criado
        """
        try:
            # Verificar usuário
            usuario = self.sessao.query(Usuario).get(usuario_id)
            if not usuario:
                raise ValueError("Usuário não encontrado")
            
            # Verificar limite de alertas
            if not self._verificar_limite_alertas(usuario_id):
                logger.warning(f"Usuário {usuario_id} atingiu limite de alertas")
                # Poderia criar alerta com nível mais baixo ou não criar
            
            # Criar alerta
            alerta = AlertaNotificacao(
                usuario_id=usuario_id,
                tipo_alerta=tipo_alerta,
                nivel=nivel,
                titulo=titulo,
                mensagem=mensagem,
                data_hora_criacao=datetime.utcnow(),
                data_hora_disparo=datetime.utcnow(),
                status='ativo',
                dados_origem=json.dumps(dados_origem) if dados_origem else None
            )
            
            # Configurar expiração
            if expiracao_horas > 0:
                alerta.data_hora_expiracao = datetime.utcnow() + timedelta(hours=expiracao_horas)
            
            # Configurar ações
            if acoes_disponiveis:
                alerta.acoes_disponiveis = json.dumps(acoes_disponiveis)
            
            # Salvar
            self.sessao.add(alerta)
            self.sessao.commit()
            
            logger.info(f"Alerta criado: {alerta.id} para usuário {usuario_id}")
            
            # Disparar notificação em tempo real (se configurado)
            self._disparar_notificacao_tempo_real(alerta, usuario)
            
            # Enviar por outros canais (email, SMS, etc.)
            self._enviar_por_outros_canais(alerta, usuario)
            
            return alerta
            
        except Exception as erro:
            self.sessao.rollback()
            logger.error(f"Erro ao criar alerta: {erro}")
            raise
    
    def _verificar_limite_alertas(self, usuario_id: str) -> bool:
        """Verifica se usuário excedeu limite de alertas"""
        hoje = datetime.utcnow().date()
        inicio_dia = datetime.combine(hoje, datetime.min.time())
        
        count = self.sessao.query(func.count(AlertaNotificacao.id)).filter(
            AlertaNotificacao.usuario_id == usuario_id,
            AlertaNotificacao.data_hora_criacao >= inicio_dia,
            AlertaNotificacao.nivel.in_(['alto', 'critico', 'emergencia'])
        ).scalar()
        
        return count < configuracoes.limite_alertas_diarios
    
    def _disparar_notificacao_tempo_real(self, alerta: AlertaNotificacao, usuario: Usuario):
        """Dispara notificação em tempo real (WebSocket, Push, etc.)"""
        try:
            # Aqui integraria com WebSocket, Firebase Cloud Messaging, etc.
            # Por enquanto, apenas log
            logger.info(f"Notificação em tempo real para {usuario.email}: {alerta.titulo}")
            
            # Exemplo de integração com WebSocket
            # from ..api.websocket import gerenciador_websocket
            # gerenciador_websocket.enviar_para_usuario(
            #     usuario_id=usuario.id,
            #     evento='novo_alerta',
            #     dados=alerta.to_dict()
            # )
            
        except Exception as erro:
            logger.error(f"Erro ao disparar notificação em tempo real: {erro}")
    
    def _enviar_por_outros_canais(self, alerta: AlertaNotificacao, usuario: Usuario):
        """Envia alerta por outros canais (email, SMS, WhatsApp)"""
        try:
            # Verificar preferências do usuário
            if alerta.nivel in ['critico', 'emergencia']:
                # Alertas críticos sempre enviam por múltiplos canais
                self._enviar_email(alerta, usuario)
                if usuario.notificacoes_sms:
                    self._enviar_sms(alerta, usuario)
                
            elif alerta.nivel in ['alto', 'moderado']:
                if usuario.notificacoes_email:
                    self._enviar_email(alerta, usuario)
            
            # Sempre registrar no sistema de push se habilitado
            if usuario.notificacoes_push:
                self._enviar_push(alerta, usuario)
                
        except Exception as erro:
            logger.error(f"Erro ao enviar por outros canais: {erro}")
    
    def _enviar_email(self, alerta: AlertaNotificacao, usuario: Usuario):
        """Envia alerta por email"""
        try:
            # Aqui integraria com serviço de email
            # Por enquanto, apenas log
            logger.info(f"Email enviado para {usuario.email}: {alerta.titulo}")
            
            # Exemplo com serviço de email
            # from ..servicos.servico_email import ServicoEmail
            # servico_email = ServicoEmail()
            # servico_email.enviar_alerta(usuario.email, alerta)
            
        except Exception as erro:
            logger.error(f"Erro ao enviar email: {erro}")
    
    def _enviar_sms(self, alerta: AlertaNotificacao, usuario: Usuario):
        """Envia alerta por SMS"""
        try:
            if usuario.telefone_principal:
                logger.info(f"SMS enviado para {usuario.telefone_principal}: {alerta.titulo}")
        except Exception as erro:
            logger.error(f"Erro ao enviar SMS: {erro}")
    
    def _enviar_push(self, alerta: AlertaNotificacao, usuario: Usuario):
        """Envia notificação push"""
        try:
            logger.info(f"Push enviado para usuário {usuario.id}: {alerta.titulo}")
        except Exception as erro:
            logger.error(f"Erro ao enviar push: {erro}")
    
    def obter_alertas_usuario(
        self,
        usuario_id: str,
        status: Optional[str] = None,
        nivel: Optional[str] = None,
        tipo: Optional[str] = None,
        limite: int = 50,
        pagina: int = 1
    ) -> Tuple[List[AlertaNotificacao], int]:
        """
        Obtém alertas do usuário com filtros
        
        Args:
            usuario_id: ID do usuário
            status: Filtrar por status
            nivel: Filtrar por nível
            tipo: Filtrar por tipo
            limite: Número máximo de resultados
            pagina: Número da página
            
        Returns:
            Tuple[List[AlertaNotificacao], int]: Lista de alertas e total
        """
        try:
            query = self.sessao.query(AlertaNotificacao).filter(
                AlertaNotificacao.usuario_id == usuario_id
            )
            
            # Aplicar filtros
            if status:
                query = query.filter(AlertaNotificacao.status == status)
            
            if nivel:
                query = query.filter(AlertaNotificacao.nivel == nivel)
            
            if tipo:
                query = query.filter(AlertaNotificacao.tipo_alerta == tipo)
            
            # Não mostrar expirados
            query = query.filter(
                or_(
                    AlertaNotificacao.data_hora_expiracao.is_(None),
                    AlertaNotificacao.data_hora_expiracao > datetime.utcnow()
                )
            )
            
            # Calcular total
            total = query.count()
            
            # Aplicar paginação
            offset = (pagina - 1) * limite
            alertas = query.order_by(desc(AlertaNotificacao.data_hora_criacao))\
                           .offset(offset)\
                           .limit(limite)\
                           .all()
            
            return alertas, total
            
        except Exception as erro:
            logger.error(f"Erro ao obter alertas: {erro}")
            raise
    
    def marcar_como_visualizado(self, alerta_id: str, usuario_id: str) -> bool:
        """
        Marca alerta como visualizado
        
        Args:
            alerta_id: ID do alerta
            usuario_id: ID do usuário
            
        Returns:
            bool: True se atualizado com sucesso
        """
        try:
            alerta = self.sessao.query(AlertaNotificacao).filter(
                AlertaNotificacao.id == alerta_id,
                AlertaNotificacao.usuario_id == usuario_id
            ).first()
            
            if not alerta:
                logger.warning(f"Alerta {alerta_id} não encontrado")
                return False
            
            if alerta.status == 'ativo':
                alerta.status = 'visualizado'
                alerta.data_hora_visualizacao = datetime.utcnow()
                self.sessao.commit()
                
                logger.info(f"Alerta {alerta_id} marcado como visualizado")
                return True
            
            return False
            
        except Exception as erro:
            self.sessao.rollback()
            logger.error(f"Erro ao marcar alerta como visualizado: {erro}")
            return False
    
    def confirmar_alerta(
        self,
        alerta_id: str,
        usuario_id: str,
        acao_realizada: Optional[str] = None,
        dados_acao: Optional[Dict] = None
    ) -> bool:
        """
        Confirma um alerta (usuário tomou ação)
        
        Args:
            alerta_id: ID do alerta
            usuario_id: ID do usuário
            acao_realizada: Ação realizada pelo usuário
            dados_acao: Dados relacionados à ação
            
        Returns:
            bool: True se confirmado com sucesso
        """
        try:
            alerta = self.sessao.query(AlertaNotificacao).filter(
                AlertaNotificacao.id == alerta_id,
                AlertaNotificacao.usuario_id == usuario_id
            ).first()
            
            if not alerta:
                logger.warning(f"Alerta {alerta_id} não encontrado")
                return False
            
            if alerta.status in ['ativo', 'visualizado']:
                alerta.status = 'confirmado'
                alerta.data_hora_confirmacao = datetime.utcnow()
                
                if acao_realizada:
                    alerta.acao_realizada = acao_realizada
                
                if dados_acao:
                    alerta.dados_acao = json.dumps(dados_acao)
                
                self.sessao.commit()
                
                logger.info(f"Alerta {alerta_id} confirmado pelo usuário")
                return True
            
            return False
            
        except Exception as erro:
            self.sessao.rollback()
            logger.error(f"Erro ao confirmar alerta: {erro}")
            return False
    
    def resolver_alerta(
        self,
        alerta_id: str,
        usuario_id: str,
        metodo_resolucao: str,
        resolvido_por: str = 'sistema'
    ) -> bool:
        """
        Marca alerta como resolvido
        
        Args:
            alerta_id: ID do alerta
            usuario_id: ID do usuário
            metodo_resolucao: Método de resolução
            resolvido_por: Quem resolveu ('usuario', 'sistema', 'profissional')
            
        Returns:
            bool: True se resolvido com sucesso
        """
        try:
            alerta = self.sessao.query(AlertaNotificacao).filter(
                AlertaNotificacao.id == alerta_id,
                AlertaNotificacao.usuario_id == usuario_id
            ).first()
            
            if not alerta:
                logger.warning(f"Alerta {alerta_id} não encontrado")
                return False
            
            if alerta.status != 'resolvido':
                alerta.status = 'resolvido'
                alerta.data_hora_resolucao = datetime.utcnow()
                alerta.resolvido_por = resolvido_por
                alerta.metodo_resolucao = metodo_resolucao
                
                self.sessao.commit()
                
                logger.info(f"Alerta {alerta_id} resolvido por {resolvido_por}")
                return True
            
            return False
            
        except Exception as erro:
            self.sessao.rollback()
            logger.error(f"Erro ao resolver alerta: {erro}")
            return False
    
    def obter_estatisticas_alertas(self, usuario_id: str, periodo_dias: int = 30) -> Dict[str, Any]:
        """
        Obtém estatísticas de alertas do usuário
        
        Args:
            usuario_id: ID do usuário
            periodo_dias: Período para análise
            
        Returns:
            Dict: Estatísticas de alertas
        """
        try:
            data_limite = datetime.utcnow() - timedelta(days=periodo_dias)
            
            # Consultar alertas do período
            alertas = self.sessao.query(AlertaNotificacao).filter(
                AlertaNotificacao.usuario_id == usuario_id,
                AlertaNotificacao.data_hora_criacao >= data_limite
            ).all()
            
            if not alertas:
                return {
                    'total_alertas': 0,
                    'periodo_dias': periodo_dias,
                    'mensagem': 'Nenhum alerta no período'
                }
            
            # Calcular estatísticas
            estatisticas = {
                'total_alertas': len(alertas),
                'periodo_dias': periodo_dias,
                'por_nivel': {},
                'por_tipo': {},
                'por_status': {},
                'taxa_resolucao': 0
            }
            
            # Contar por nível
            for alerta in alertas:
                nivel = alerta.nivel
                tipo = alerta.tipo_alerta
                status = alerta.status
                
                estatisticas['por_nivel'][nivel] = estatisticas['por_nivel'].get(nivel, 0) + 1
                estatisticas['por_tipo'][tipo] = estatisticas['por_tipo'].get(tipo, 0) + 1
                estatisticas['por_status'][status] = estatisticas['por_status'].get(status, 0) + 1
            
            # Calcular taxa de resolução
            total_resolvidos = estatisticas['por_status'].get('resolvido', 0)
            if len(alertas) > 0:
                estatisticas['taxa_resolucao'] = round((total_resolvidos / len(alertas)) * 100, 1)
            
            # Alertas mais frequentes
            estatisticas['tendencia'] = self._analisar_tendencia_alertas(alertas, periodo_dias)
            
            return estatisticas
            
        except Exception as erro:
            logger.error(f"Erro ao obter estatísticas de alertas: {erro}")
            raise
    
    def _analisar_tendencia_alertas(self, alertas: List[AlertaNotificacao], periodo_dias: int) -> Dict[str, Any]:
        """Analisa tendência dos alertas"""
        if len(alertas) < 5:
            return {'status': 'dados_insuficientes'}
        
        # Agrupar por semana
        alertas_por_semana = {}
        for alerta in alertas:
            semana = alerta.data_hora_criacao.isocalendar()[1]
            if semana not in alertas_por_semana:
                alertas_por_semana[semana] = []
            alertas_por_semana[semana].append(alerta)
        
        # Analisar tendência
        semanas_ordenadas = sorted(alertas_por_semana.keys())
        if len(semanas_ordenadas) >= 3:
            primeira_semana = semanas_ordenadas[0]
            ultima_semana = semanas_ordenadas[-1]
            
            alertas_primeira = len(alertas_por_semana[primeira_semana])
            alertas_ultima = len(alertas_por_semana[ultima_semana])
            
            tendencia = "estavel"
            if alertas_ultima > alertas_primeira * 1.5:
                tendencia = "aumentando"
            elif alertas_ultima < alertas_primeira * 0.5:
                tendencia = "diminuindo"
            
            return {
                'status': 'analisado',
                'tendencia': tendencia,
                'variacao_percentual': round(((alertas_ultima - alertas_primeira) / alertas_primeira) * 100, 1) if alertas_primeira > 0 else 0
            }
        
        return {'status': 'dados_insuficientes'}
    
    def limpar_alertas_expirados(self) -> int:
        """
        Limpa alertas expirados do sistema
        
        Returns:
            int: Número de alertas limpos
        """
        try:
            agora = datetime.utcnow()
            
            # Encontrar alertas expirados
            alertas_expirados = self.sessao.query(AlertaNotificacao).filter(
                AlertaNotificacao.data_hora_expiracao.isnot(None),
                AlertaNotificacao.data_hora_expiracao < agora,
                AlertaNotificacao.status.in_(['ativo', 'visualizado'])
            ).all()
            
            count = 0
            for alerta in alertas_expirados:
                alerta.status = 'expirado'
                count += 1
            
            self.sessao.commit()
            
            if count > 0:
                logger.info(f"Limpos {count} alertas expirados")
            
            return count
            
        except Exception as erro:
            self.sessao.rollback()
            logger.error(f"Erro ao limpar alertas expirados: {erro}")
            return 0