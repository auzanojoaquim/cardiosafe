"""
Sistema de auditoria e segurança para CardioSafe Plus
"""

import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc, func, and_, or_
import hashlib
import json
from enum import Enum


class TipoEventoAuditoria(str, Enum):
    """Tipos de eventos de auditoria"""
    LOGIN = "login"
    LOGOUT = "logout"
    ACESSO_DADOS = "acesso_dados"
    ALTERACAO_DADOS = "alteracao_dados"
    EXCLUSAO_DADOS = "exclusao_dados"
    ALERTA_GERADO = "alerta_gerado"
    ALERTA_RESOLVIDO = "alerta_resolvido"
    CONSULTA_MEDICA = "consulta_medica"
    ADMINISTRACAO_MEDICAMENTO = "administracao_medicamento"
    SISTEMA = "sistema"


class NivelSeveridade(str, Enum):
    """Níveis de severidade"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class ServicoAuditoria:
    """Serviço de auditoria e segurança"""
    
    def __init__(self, sessao: Session):
        self.sessao = sessao
        self.logger = logging.getLogger(__name__)
    
    def registrar_evento(
        self,
        usuario_id: Optional[str],
        tipo_evento: TipoEventoAuditoria,
        modulo: str,
        acao: str,
        dados_anteriores: Optional[Dict] = None,
        dados_novos: Optional[Dict] = None,
        ip_origem: Optional[str] = None,
        user_agent: Optional[str] = None,
        sucesso: bool = True,
        mensagem_erro: Optional[str] = None,
        nivel_severidade: NivelSeveridade = NivelSeveridade.INFO
    ):
        """
        Registra um evento de auditoria
        
        Args:
            usuario_id: ID do usuário (opcional)
            tipo_evento: Tipo do evento
            modulo: Módulo do sistema
            acao: Descrição da ação
            dados_anteriores: Dados anteriores (para alterações)
            dados_novos: Dados novos (para alterações)
            ip_origem: IP de origem
            user_agent: User agent
            sucesso: Se a ação foi bem sucedida
            mensagem_erro: Mensagem de erro se houver
            nivel_severidade: Nível de severidade
        """
        try:
            from ..modelos.modelos_sistema import LogAuditoria
            
            # Calcular hash dos dados sensíveis
            hash_anterior = self._calcular_hash_dados(dados_anteriores) if dados_anteriores else None
            hash_novo = self._calcular_hash_dados(dados_novos) if dados_novos else None
            
            # Registrar diferenças
            diferencas = None
            if dados_anteriores and dados_novos:
                diferencas = self._calcular_diferencas(dados_anteriores, dados_novos)
            
            # Criar registro
            log = LogAuditoria(
                usuario_id=usuario_id,
                tipo_evento=tipo_evento.value,
                modulo_sistema=modulo,
                acao_realizada=acao,
                dados_anteriores=json.dumps(dados_anteriores) if dados_anteriores else None,
                dados_novos=json.dumps(dados_novos) if dados_novos else None,
                diferencas=json.dumps(diferencas) if diferencas else None,
                ip_origem=ip_origem,
                user_agent=user_agent,
                sucesso=sucesso,
                mensagem_erro=mensagem_erro,
                nivel_severidade=nivel_severidade.value
            )
            
            self.sessao.add(log)
            self.sessao.commit()
            
            self.logger.info(f"Evento de auditoria registrado: {tipo_evento.value} - {acao}")
            
            # Se for evento crítico, notificar administradores
            if nivel_severidade in [NivelSeveridade.ERROR, NivelSeveridade.CRITICAL]:
                self._notificar_administradores(log)
            
        except Exception as erro:
            self.sessao.rollback()
            self.logger.error(f"Erro ao registrar evento de auditoria: {erro}")
    
    def _calcular_hash_dados(self, dados: Dict) -> str:
        """Calcula hash SHA-256 dos dados para integridade"""
        dados_str = json.dumps(dados, sort_keys=True)
        return hashlib.sha256(dados_str.encode()).hexdigest()
    
    def _calcular_diferencas(self, anterior: Dict, novo: Dict) -> Dict:
        """Calcula diferenças entre dois conjuntos de dados"""
        diferencas = {}
        
        # Encontrar campos alterados
        todos_campos = set(anterior.keys()) | set(novo.keys())
        
        for campo in todos_campos:
            valor_anterior = anterior.get(campo)
            valor_novo = novo.get(campo)
            
            if valor_anterior != valor_novo:
                diferencas[campo] = {
                    'anterior': valor_anterior,
                    'novo': valor_novo
                }
        
        return diferencas
    
    def _notificar_administradores(self, log):
        """Notifica administradores sobre eventos críticos"""
        try:
            from ..servicos.servico_alertas import ServicoAlertas
            servico_alertas = ServicoAlertas(self.sessao)
            
            # Buscar administradores
            from ..modelos.modelos_usuario import Usuario, TipoContaEnum
            administradores = self.sessao.query(Usuario).filter(
                Usuario.tipo_conta == TipoContaEnum.ADMINISTRADOR,
                Usuario.ativo == True
            ).all()
            
            for admin in administradores:
                servico_alertas.criar_alerta(
                    usuario_id=admin.id,
                    tipo_alerta='sistema',
                    nivel='alto',
                    titulo=f'Evento de Auditoria {log.nivel_severidade.upper()}',
                    mensagem=f'{log.tipo_evento} no módulo {log.modulo_sistema}: {log.acao_realizada}',
                    dados_origem={
                        'log_id': str(log.id),
                        'usuario_id': log.usuario_id,
                        'ip_origem': log.ip_origem
                    }
                )
                
        except Exception as erro:
            self.logger.error(f"Erro ao notificar administradores: {erro}")
    
    def obter_logs_auditoria(
        self,
        usuario_id: Optional[str] = None,
        tipo_evento: Optional[str] = None,
        modulo: Optional[str] = None,
        data_inicio: Optional[datetime] = None,
        data_fim: Optional[datetime] = None,
        nivel_severidade: Optional[str] = None,
        sucesso: Optional[bool] = None,
        limite: int = 100,
        pagina: int = 1
    ) -> List[Dict[str, Any]]:
        """
        Obtém logs de auditoria com filtros
        
        Args:
            usuario_id: Filtrar por usuário
            tipo_evento: Filtrar por tipo de evento
            modulo: Filtrar por módulo
            data_inicio: Data inicial
            data_fim: Data final
            nivel_severidade: Filtrar por nível de severidade
            sucesso: Filtrar por sucesso
            limite: Número máximo de resultados
            pagina: Número da página
            
        Returns:
            List[Dict]: Lista de logs formatados
        """
        try:
            from ..modelos.modelos_sistema import LogAuditoria
            
            query = self.sessao.query(LogAuditoria)
            
            # Aplicar filtros
            if usuario_id:
                query = query.filter(LogAuditoria.usuario_id == usuario_id)
            
            if tipo_evento:
                query = query.filter(LogAuditoria.tipo_evento == tipo_evento)
            
            if modulo:
                query = query.filter(LogAuditoria.modulo_sistema == modulo)
            
            if data_inicio:
                query = query.filter(LogAuditoria.created_at >= data_inicio)
            
            if data_fim:
                query = query.filter(LogAuditoria.created_at <= data_fim)
            
            if nivel_severidade:
                query = query.filter(LogAuditoria.nivel_severidade == nivel_severidade)
            
            if sucesso is not None:
                query = query.filter(LogAuditoria.sucesso == sucesso)
            
            # Aplicar paginação
            offset = (pagina - 1) * limite
            logs = query.order_by(desc(LogAuditoria.created_at))\
                       .offset(offset)\
                       .limit(limite)\
                       .all()
            
            # Formatar resultados
            resultados = []
            for log in logs:
                resultados.append({
                    'id': str(log.id),
                    'usuario_id': log.usuario_id,
                    'tipo_evento': log.tipo_evento,
                    'modulo': log.modulo_sistema,
                    'acao': log.acao_realizada,
                    'sucesso': log.sucesso,
                    'nivel_severidade': log.nivel_severidade,
                    'ip_origem': log.ip_origem,
                    'data_hora': log.created_at.isoformat(),
                    'mensagem_erro': log.mensagem_erro,
                    'diferencas': json.loads(log.diferencas) if log.diferencas else None
                })
            
            return resultados
            
        except Exception as erro:
            self.logger.error(f"Erro ao obter logs de auditoria: {erro}")
            return []
    
    def gerar_relatorio_seguranca(
        self,
        periodo_dias: int = 30
    ) -> Dict[str, Any]:
        """
        Gera relatório de segurança
        
        Args:
            periodo_dias: Período para análise
            
        Returns:
            Dict: Relatório de segurança
        """
        try:
            from ..modelos.modelos_sistema import LogAuditoria
            
            data_limite = datetime.utcnow() - timedelta(days=periodo_dias)
            
            # Estatísticas gerais
            total_eventos = self.sessao.query(func.count(LogAuditoria.id)).filter(
                LogAuditoria.created_at >= data_limite
            ).scalar()
            
            # Eventos por tipo
            eventos_por_tipo = self.sessao.query(
                LogAuditoria.tipo_evento,
                func.count(LogAuditoria.id)
            ).filter(
                LogAuditoria.created_at >= data_limite
            ).group_by(LogAuditoria.tipo_evento).all()
            
            # Eventos por severidade
            eventos_por_severidade = self.sessao.query(
                LogAuditoria.nivel_severidade,
                func.count(LogAuditoria.id)
            ).filter(
                LogAuditoria.created_at >= data_limite
            ).group_by(LogAuditoria.nivel_severidade).all()
            
            # Taxa de sucesso
            eventos_sucesso = self.sessao.query(func.count(LogAuditoria.id)).filter(
                LogAuditoria.created_at >= data_limite,
                LogAuditoria.sucesso == True
            ).scalar()
            
            taxa_sucesso = (eventos_sucesso / total_eventos * 100) if total_eventos > 0 else 0
            
            # Tentativas de login suspeitas
            login_suspeitos = self.sessao.query(LogAuditoria).filter(
                LogAuditoria.created_at >= data_limite,
                LogAuditoria.tipo_evento == TipoEventoAuditoria.LOGIN.value,
                LogAuditoria.sucesso == False,
                or_(
                    LogAuditoria.ip_origem.like('%.%.%.%'),
                    LogAuditoria.user_agent.contains('bot'),
                    LogAuditoria.user_agent.contains('crawler')
                )
            ).limit(10).all()
            
            # Alertas de segurança
            alertas_seguranca = self._analisar_alertas_seguranca(data_limite)
            
            return {
                'periodo_analise_dias': periodo_dias,
                'estatisticas_gerais': {
                    'total_eventos': total_eventos,
                    'taxa_sucesso': round(taxa_sucesso, 1),
                    'eventos_por_dia': round(total_eventos / periodo_dias, 1)
                },
                'distribuicao_tipos': dict(eventos_por_tipo),
                'distribuicao_severidade': dict(eventos_por_severidade),
                'tentativas_suspeitas': len(login_suspeitos),
                'alertas_seguranca': alertas_seguranca,
                'recomendacoes': self._gerar_recomendacoes_seguranca(
                    total_eventos,
                    dict(eventos_por_severidade),
                    len(login_suspeitos)
                ),
                'data_geracao': datetime.utcnow().isoformat()
            }
            
        except Exception as erro:
            self.logger.error(f"Erro ao gerar relatório de segurança: {erro}")
            raise
    
    def _analisar_alertas_seguranca(self, data_limite: datetime) -> List[Dict[str, Any]]:
        """Analisa logs em busca de alertas de segurança"""
        alertas = []
        
        # Verificar múltiplas falhas de login do mesmo IP
        falhas_login = self.sessao.query(
            LogAuditoria.ip_origem,
            func.count(LogAuditoria.id).label('total_falhas')
        ).filter(
            LogAuditoria.created_at >= data_limite,
            LogAuditoria.tipo_evento == TipoEventoAuditoria.LOGIN.value,
            LogAuditoria.sucesso == False,
            LogAuditoria.ip_origem.isnot(None)
        ).group_by(LogAuditoria.ip_origem).having(
            func.count(LogAuditoria.id) >= 5
        ).all()
        
        for ip, total in falhas_login:
            alertas.append({
                'tipo': 'tentativas_login_excessivas',
                'severidade': 'alta',
                'descricao': f'{total} tentativas de login falhas do IP {ip}',
                'recomendacao': 'Considerar bloquear este IP temporariamente'
            })
        
        # Verificar acesso a dados sensíveis fora do horário normal
        acessos_fora_horario = self.sessao.query(func.count(LogAuditoria.id)).filter(
            LogAuditoria.created_at >= data_limite,
            LogAuditoria.tipo_evento == TipoEventoAuditoria.ACESSO_DADOS.value,
            or_(
                extract('hour', LogAuditoria.created_at) < 6,
                extract('hour', LogAuditoria.created_at) > 22
            )
        ).scalar()
        
        if acessos_fora_horario >= 10:
            alertas.append({
                'tipo': 'acessos_fora_horario_comercial',
                'severidade': 'media',
                'descricao': f'{acessos_fora_horario} acessos a dados sensíveis fora do horário comercial',
                'recomendacao': 'Verificar se são acessos legítimos'
            })
        
        # Verificar exclusões em massa
        exclusoes = self.sessao.query(func.count(LogAuditoria.id)).filter(
            LogAuditoria.created_at >= data_limite,
            LogAuditoria.tipo_evento == TipoEventoAuditoria.EXCLUSAO_DADOS.value,
            LogAuditoria.created_at >= datetime.utcnow() - timedelta(hours=1)
        ).scalar()
        
        if exclusoes >= 5:
            alertas.append({
                'tipo': 'exclusoes_em_massa',
                'severidade': 'critica',
                'descricao': f'{exclusoes} exclusões de dados na última hora',
                'recomendacao': 'Investigar imediatamente'
            })
        
        return alertas
    
    def _gerar_recomendacoes_seguranca(
        self,
        total_eventos: int,
        eventos_por_severidade: Dict[str, int],
        tentativas_suspeitas: int
    ) -> List[str]:
        """Gera recomendações de segurança baseadas na análise"""
        recomendacoes = []
        
        # Recomendações baseadas no volume de eventos
        if total_eventos > 10000:
            recomendacoes.append(
                "Alto volume de eventos de auditoria. Considere aumentar a retenção de logs."
            )
        
        # Recomendações baseadas em severidade
        eventos_criticos = eventos_por_severidade.get('critical', 0)
        if eventos_criticos >= 10:
            recomendacoes.append(
                f"{eventos_criticos} eventos críticos detectados. "
                "Revisar políticas de segurança urgentemente."
            )
        
        # Recomendações baseadas em tentativas suspeitas
        if tentativas_suspeitas >= 5:
            recomendacoes.append(
                f"{tentativas_suspeitas} tentativas de login suspeitas detectadas. "
                "Considerar implementar verificação em duas etapas."
            )
        
        # Recomendações gerais
        recomendacoes.extend([
            "Realizar revisão periódica dos logs de auditoria",
            "Manter políticas de senha fortes e rotativas",
            "Implementar autenticação multifator para administradores",
            "Realizar backups regulares dos logs de auditoria"
        ])
        
        return recomendacoes[:5]  # Limitar a 5 recomendações
    
    def monitorar_compliance_hipaa(self) -> Dict[str, Any]:
        """
        Monitora compliance com HIPAA (Health Insurance Portability and Accountability Act)
        
        Returns:
            Dict: Status de compliance
        """
        try:
            # Verificar controles de acesso
            acessos_nao_autorizados = self.sessao.query(func.count(LogAuditoria.id)).filter(
                LogAuditoria.tipo_evento == TipoEventoAuditoria.ACESSO_DADOS.value,
                LogAuditoria.sucesso == False,
                LogAuditoria.created_at >= datetime.utcnow() - timedelta(days=30)
            ).scalar()
            
            # Verificar alterações em registros de saúde
            alteracoes_registros = self.sessao.query(func.count(LogAuditoria.id)).filter(
                LogAuditoria.tipo_evento == TipoEventoAuditoria.ALTERACAO_DADOS.value,
                LogAuditoria.modulo_sistema.in_(['medicoes', 'consultas', 'exames']),
                LogAuditoria.created_at >= datetime.utcnow() - timedelta(days=30)
            ).scalar()
            
            # Verificar exclusões
            exclusoes_registros = self.sessao.query(func.count(LogAuditoria.id)).filter(
                LogAuditoria.tipo_evento == TipoEventoAuditoria.EXCLUSAO_DADOS.value,
                LogAuditoria.modulo_sistema.in_(['medicoes', 'consultas', 'exames']),
                LogAuditoria.created_at >= datetime.utcnow() - timedelta(days=30)
            ).scalar()
            
            return {
                'data_verificacao': datetime.utcnow().isoformat(),
                'controles_acesso': {
                    'acessos_nao_autorizados': acessos_nao_autorizados,
                    'compliance': acessos_nao_autorizados < 10
                },
                'integridade_dados': {
                    'alteracoes_registradas': alteracoes_registros,
                    'exclusoes_registradas': exclusoes_registros,
                    'compliance': alteracoes_registros > 0 and exclusoes_registros > 0
                },
                'auditoria': {
                    'total_eventos_30_dias': self.sessao.query(func.count(LogAuditoria.id)).filter(
                        LogAuditoria.created_at >= datetime.utcnow() - timedelta(days=30)
                    ).scalar(),
                    'compliance': True  # Sempre true se estamos rodando esta verificação
                },
                'status_geral': acessos_nao_autorizados < 10 and alteracoes_registros > 0 and exclusoes_registros > 0,
                'recomendacoes': self._gerar_recomendacoes_hipaa(
                    acessos_nao_autorizados,
                    alteracoes_registros,
                    exclusoes_registros
                )
            }
            
        except Exception as erro:
            self.logger.error(f"Erro ao monitorar compliance HIPAA: {erro}")
            return {'erro': str(erro)}
    
    def _gerar_recomendacoes_hipaa(
        self,
        acessos_nao_autorizados: int,
        alteracoes_registradas: int,
        exclusoes_registradas: int
    ) -> List[str]:
        """Gera recomendações específicas para compliance HIPAA"""
        recomendacoes = []
        
        if acessos_nao_autorizados >= 10:
            recomendacoes.append(
                f"{acessos_nao_autorizados} acessos não autorizados detectados. "
                "Reforçar controles de acesso e treinamento."
            )
        
        if alteracoes_registradas == 0:
            recomendacoes.append(
                "Nenhuma alteração em registros de saúde registrada. "
                "Verificar se todas as alterações estão sendo auditadas."
            )
        
        if exclusoes_registradas == 0:
            recomendacoes.append(
                "Nenhuma exclusão de registros de saúde registrada. "
                "Verificar se todas as exclusões estão sendo auditadas."
            )
        
        # Recomendações gerais HIPAA
        recomendacoes.extend([
            "Manter registros de auditoria por pelo menos 6 anos",
            "Implementar criptografia para dados em repouso e em trânsito",
            "Realizar treinamentos anuais de segurança para todos os funcionários",
            "Estabelecer políticas de senha fortes e rotativas",
            "Implementar controle de acesso baseado em função (RBAC)"
        ])
        
        return recomendacoes