"""
Serviço para gerenciamento de medicamentos e horários
"""

import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta, date, time
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func, extract
import json
from dateutil import rrule
from enum import Enum

from ..modelos.modelos_saude import Medicamento, RegistroMedicacao
from ..modelos.modelos_usuario import Usuario
from ..nucleo.configuracoes import configuracoes

logger = logging.getLogger(__name__)


class StatusMedicamento(str, Enum):
    """Status dos medicamentos"""
    ATIVO = "ativo"
    EM_USO = "em_uso"
    CONCLUIDO = "concluido"
    CANCELADO = "cancelado"
    SUSPENSO = "suspenso"


class ServicoMedicamentos:
    """Serviço para gerenciar medicamentos e horários"""
    
    def __init__(self, sessao: Session):
        self.sessao = sessao
    
    def criar_medicamento(
        self,
        usuario_id: str,
        dados_medicamento: Dict[str, Any]
    ) -> Medicamento:
        """
        Cria um novo medicamento no sistema
        
        Args:
            usuario_id: ID do usuário
            dados_medicamento: Dados do medicamento
            
        Returns:
            Medicamento: Objeto do medicamento criado
        """
        try:
            # Verificar usuário
            usuario = self.sessao.query(Usuario).get(usuario_id)
            if not usuario:
                raise ValueError("Usuário não encontrado")
            
            # Validar dados obrigatórios
            campos_obrigatorios = ['nome_medicamento', 'dosagem', 'data_inicio']
            for campo in campos_obrigatorios:
                if campo not in dados_medicamento:
                    raise ValueError(f"Campo obrigatório faltando: {campo}")
            
            # Criar medicamento
            medicamento = Medicamento(
                usuario_id=usuario_id,
                nome_medicamento=dados_medicamento['nome_medicamento'],
                dosagem=dados_medicamento['dosagem'],
                data_inicio=dados_medicamento['data_inicio'],
                ativo=True,
                em_uso=True
            )
            
            # Preencher campos opcionais
            campos_opcionais = [
                'nome_generico', 'principio_ativo', 'concentracao',
                'forma_farmaceutica', 'laboratorio', 'codigo_barras',
                'via_administracao', 'frequencia_diaria', 'horarios_administracao',
                'duracao_tratamento_dias', 'data_termino', 'motivo_prescricao',
                'estoque_atual', 'estoque_minimo', 'local_armazenamento',
                'necessidade_receita', 'interacoes_medicamentosas',
                'precaucoes', 'efeitos_colaterais', 'prescrito_por',
                'crm_coren', 'contato_prescritor'
            ]
            
            for campo in campos_opcionais:
                if campo in dados_medicamento:
                    setattr(medicamento, campo, dados_medicamento[campo])
            
            # Calcular data de término se não fornecida
            if not medicamento.data_termino and medicamento.duracao_tratamento_dias:
                medicamento.data_termino = medicamento.data_inicio + timedelta(
                    days=medicamento.duracao_tratamento_dias
                )
            
            # Calcular próxima administração
            if medicamento.horarios_administracao:
                medicamento.proxima_administracao = self._calcular_proxima_administracao(
                    medicamento.horarios_administracao
                )
            
            # Salvar
            self.sessao.add(medicamento)
            self.sessao.commit()
            
            logger.info(f"Medicamento criado: {medicamento.id} para usuário {usuario_id}")
            
            # Criar alertas para próximas administrações
            self._criar_alertas_medicamento(medicamento, usuario)
            
            return medicamento
            
        except Exception as erro:
            self.sessao.rollback()
            logger.error(f"Erro ao criar medicamento: {erro}")
            raise
    
    def _calcular_proxima_administracao(self, horarios: List[time]) -> datetime:
        """Calcula a próxima administração baseada nos horários"""
        agora = datetime.now()
        hoje = agora.date()
        
        # Encontrar próximo horário hoje
        for horario in sorted(horarios):
            hora_administracao = datetime.combine(hoje, horario)
            if hora_administracao > agora:
                return hora_administracao
        
        # Se não há mais horários hoje, primeiro horário amanhã
        amanha = hoje + timedelta(days=1)
        primeiro_horario = min(horarios)
        return datetime.combine(amanha, primeiro_horario)
    
    def _criar_alertas_medicamento(self, medicamento: Medicamento, usuario: Usuario):
        """Cria alertas para o medicamento"""
        try:
            from .servico_alertas import ServicoAlertas
            servico_alertas = ServicoAlertas(self.sessao)
            
            # Criar alerta para estoque baixo se aplicável
            if (medicamento.estoque_atual is not None and 
                medicamento.estoque_minimo is not None and
                medicamento.estoque_atual <= medicamento.estoque_minimo):
                
                servico_alertas.criar_alerta(
                    usuario_id=usuario.id,
                    tipo_alerta='medicamento',
                    nivel='moderado',
                    titulo='Estoque de Medicamento Baixo',
                    mensagem=f'Estoque de {medicamento.nome_medicamento} está baixo. Restam {medicamento.estoque_atual} unidades.',
                    dados_origem={
                        'medicamento_id': str(medicamento.id),
                        'estoque_atual': medicamento.estoque_atual,
                        'estoque_minimo': medicamento.estoque_minimo
                    }
                )
            
            # Criar alerta para término do tratamento
            if medicamento.data_termino:
                dias_para_termino = (medicamento.data_termino - date.today()).days
                if 0 <= dias_para_termino <= 3:
                    servico_alertas.criar_alerta(
                        usuario_id=usuario.id,
                        tipo_alerta='medicamento',
                        nivel='baixo',
                        titulo='Tratamento Prestes a Terminar',
                        mensagem=f'O tratamento com {medicamento.nome_medicamento} termina em {dias_para_termino} dias.',
                        dados_origem={
                            'medicamento_id': str(medicamento.id),
                            'dias_para_termino': dias_para_termino
                        }
                    )
                
        except Exception as erro:
            logger.error(f"Erro ao criar alertas do medicamento: {erro}")
    
    def registrar_administracao(
        self,
        usuario_id: str,
        medicamento_id: str,
        dados_administracao: Dict[str, Any]
    ) -> RegistroMedicacao:
        """
        Registra a administração de um medicamento
        
        Args:
            usuario_id: ID do usuário
            medicamento_id: ID do medicamento
            dados_administracao: Dados da administração
            
        Returns:
            RegistroMedicacao: Registro da administração
        """
        try:
            # Verificar medicamento
            medicamento = self.sessao.query(Medicamento).filter(
                Medicamento.id == medicamento_id,
                Medicamento.usuario_id == usuario_id,
                Medicamento.ativo == True,
                Medicamento.em_uso == True
            ).first()
            
            if not medicamento:
                raise ValueError("Medicamento não encontrado ou não está em uso")
            
            # Criar registro
            registro = RegistroMedicacao(
                usuario_id=usuario_id,
                medicamento_id=medicamento_id,
                data_hora_administracao=dados_administracao.get(
                    'data_hora_administracao', 
                    datetime.utcnow()
                ),
                dose_administrada=dados_administracao.get('dose_administrada', medicamento.dosagem),
                via_administracao=dados_administracao.get('via_administracao', medicamento.via_administracao),
                administrado_por=dados_administracao.get('administrado_por', 'usuario')
            )
            
            # Calcular atraso se houver horário planejado
            if medicamento.horarios_administracao:
                horario_mais_proximo = self._encontrar_horario_mais_proximo(
                    registro.data_hora_administracao.time(),
                    medicamento.horarios_administracao
                )
                registro.horario_planejado = horario_mais_proximo
                
                # Calcular atraso em minutos
                horario_planejado_dt = datetime.combine(
                    registro.data_hora_administracao.date(),
                    horario_mais_proximo
                )
                registro.atraso_minutos = int(
                    (registro.data_hora_administracao - horario_planejado_dt).total_seconds() / 60
                )
            
            # Preencher campos opcionais
            if 'efeitos_observados' in dados_administracao:
                registro.efeitos_observados = dados_administracao['efeitos_observados']
            
            if 'efeitos_adversos' in dados_administracao:
                registro.efeitos_adversos = dados_administracao['efeitos_adversos']
                self._registrar_efeito_adverso(medicamento, dados_administracao['efeitos_adversos'])
            
            if 'observacoes' in dados_administracao:
                registro.observacoes = dados_administracao['observacoes']
            
            # Atualizar medicamento
            medicamento.data_ultima_administracao = registro.data_hora_administracao
            medicamento.proxima_administracao = self._calcular_proxima_administracao(
                medicamento.horarios_administracao
            ) if medicamento.horarios_administracao else None
            
            # Reduzir estoque
            if medicamento.estoque_atual is not None and medicamento.estoque_atual > 0:
                medicamento.estoque_atual -= 1
                
                # Verificar estoque baixo
                if (medicamento.estoque_minimo is not None and 
                    medicamento.estoque_atual <= medicamento.estoque_minimo):
                    self._criar_alerta_estoque_baixo(medicamento)
            
            # Salvar
            self.sessao.add(registro)
            self.sessao.commit()
            
            logger.info(f"Administração registrada: {registro.id} para medicamento {medicamento_id}")
            
            return registro
            
        except Exception as erro:
            self.sessao.rollback()
            logger.error(f"Erro ao registrar administração: {erro}")
            raise
    
    def _encontrar_horario_mais_proximo(self, hora_administracao: time, horarios: List[time]) -> time:
        """Encontra o horário planejado mais próximo da hora de administração"""
        horarios_ordenados = sorted(horarios)
        
        # Converter para minutos do dia para facilitar comparação
        minutos_administracao = hora_administracao.hour * 60 + hora_administracao.minute
        
        menor_diferenca = float('inf')
        horario_mais_proximo = None
        
        for horario in horarios_ordenados:
            minutos_horario = horario.hour * 60 + horario.minute
            diferenca = abs(minutos_administracao - minutos_horario)
            
            if diferenca < menor_diferenca:
                menor_diferenca = diferenca
                horario_mais_proximo = horario
        
        return horario_mais_proximo
    
    def _registrar_efeito_adverso(self, medicamento: Medicamento, efeito: str):
        """Registra efeito adverso do medicamento"""
        try:
            # Atualizar campo de efeitos colaterais
            efeitos_atual = []
            if medicamento.efeitos_colaterais:
                efeitos_atual = json.loads(medicamento.efeitos_colaterais)
            
            efeito_registro = {
                'efeito': efeito,
                'data': datetime.utcnow().isoformat(),
                'gravidade': 'leve'  # Poderia ser detectada por análise de texto
            }
            
            efeitos_atual.append(efeito_registro)
            medicamento.efeitos_colaterais = json.dumps(efeitos_atual)
            
            # Criar alerta se for efeito grave
            if any(palavra in efeito.lower() for palavra in ['grave', 'intenso', 'forte', 'urgente']):
                from .servico_alertas import ServicoAlertas
                servico_alertas = ServicoAlertas(self.sessao)
                
                servico_alertas.criar_alerta(
                    usuario_id=medicamento.usuario_id,
                    tipo_alerta='medicamento',
                    nivel='alto',
                    titulo='Efeito Adverso Grave Detectado',
                    mensagem=f'Efeito adverso grave registrado para {medicamento.nome_medicamento}: {efeito}',
                    dados_origem={
                        'medicamento_id': str(medicamento.id),
                        'efeito': efeito,
                        'gravidade': 'grave'
                    }
                )
                
        except Exception as erro:
            logger.error(f"Erro ao registrar efeito adverso: {erro}")
    
    def _criar_alerta_estoque_baixo(self, medicamento: Medicamento):
        """Cria alerta para estoque baixo do medicamento"""
        try:
            from .servico_alertas import ServicoAlertas
            servico_alertas = ServicoAlertas(self.sessao)
            
            servico_alertas.criar_alerta(
                usuario_id=medicamento.usuario_id,
                tipo_alerta='medicamento',
                nivel='moderado',
                titulo='Estoque de Medicamento Baixo',
                mensagem=f'Estoque de {medicamento.nome_medicamento} está baixo. Restam {medicamento.estoque_atual} unidades.',
                dados_origem={
                    'medicamento_id': str(medicamento.id),
                    'estoque_atual': medicamento.estoque_atual,
                    'estoque_minimo': medicamento.estoque_minimo
                }
            )
            
        except Exception as erro:
            logger.error(f"Erro ao criar alerta de estoque baixo: {erro}")
    
    def obter_medicamentos_usuario(
        self,
        usuario_id: str,
        status: Optional[str] = None,
        em_uso: Optional[bool] = None,
        limite: int = 50,
        pagina: int = 1
    ) -> Tuple[List[Medicamento], int]:
        """
        Obtém medicamentos do usuário com filtros
        
        Args:
            usuario_id: ID do usuário
            status: Filtrar por status
            em_uso: Filtrar por em uso
            limite: Número máximo de resultados
            pagina: Número da página
            
        Returns:
            Tuple[List[Medicamento], int]: Lista de medicamentos e total
        """
        try:
            query = self.sessao.query(Medicamento).filter(
                Medicamento.usuario_id == usuario_id
            )
            
            # Aplicar filtros
            if status:
                query = query.filter(Medicamento.status == status)
            
            if em_uso is not None:
                query = query.filter(Medicamento.em_uso == em_uso)
            
            # Calcular total
            total = query.count()
            
            # Aplicar paginação
            offset = (pagina - 1) * limite
            medicamentos = query.order_by(
                desc(Medicamento.em_uso),
                desc(Medicamento.proxima_administracao),
                desc(Medicamento.created_at)
            ).offset(offset).limit(limite).all()
            
            return medicamentos, total
            
        except Exception as erro:
            logger.error(f"Erro ao obter medicamentos: {erro}")
            raise
    
    def obter_medicamento_proxima_administracao(
        self,
        usuario_id: str
    ) -> List[Dict[str, Any]]:
        """
        Obtém medicamentos com próxima administração para hoje
        
        Args:
            usuario_id: ID do usuário
            
        Returns:
            List[Dict]: Lista de medicamentos com horários
        """
        try:
            hoje = date.today()
            
            # Buscar medicamentos ativos e em uso
            medicamentos = self.sessao.query(Medicamento).filter(
                Medicamento.usuario_id == usuario_id,
                Medicamento.ativo == True,
                Medicamento.em_uso == True,
                or_(
                    Medicamento.data_termino.is_(None),
                    Medicamento.data_termino >= hoje
                ),
                Medicamento.data_inicio <= hoje
            ).all()
            
            resultado = []
            
            for medicamento in medicamentos:
                if medicamento.horarios_administracao:
                    for horario in medicamento.horarios_administracao:
                        hora_administracao = datetime.combine(hoje, horario)
                        
                        # Verificar se já foi administrado hoje
                        administrado_hoje = self.sessao.query(RegistroMedicacao).filter(
                            RegistroMedicacao.medicamento_id == medicamento.id,
                            func.date(RegistroMedicacao.data_hora_administracao) == hoje,
                            func.extract('hour', RegistroMedicacao.data_hora_administracao) == horario.hour,
                            func.extract('minute', RegistroMedicacao.data_hora_administracao) == horario.minute
                        ).first()
                        
                        resultado.append({
                            'medicamento_id': str(medicamento.id),
                            'nome_medicamento': medicamento.nome_medicamento,
                            'dosagem': medicamento.dosagem,
                            'via_administracao': medicamento.via_administracao,
                            'horario': horario.strftime('%H:%M'),
                            'horario_datetime': hora_administracao,
                            'administrado': administrado_hoje is not None,
                            'administracao_id': str(administrado_hoje.id) if administrado_hoje else None,
                            'estoque_atual': medicamento.estoque_atual,
                            'estoque_minimo': medicamento.estoque_minimo
                        })
            
            # Ordenar por horário
            resultado.sort(key=lambda x: x['horario_datetime'])
            
            return resultado
            
        except Exception as erro:
            logger.error(f"Erro ao obter próximas administrações: {erro}")
            raise
    
    def obter_historico_administracao(
        self,
        usuario_id: str,
        medicamento_id: Optional[str] = None,
        data_inicio: Optional[date] = None,
        data_fim: Optional[date] = None,
        limite: int = 100,
        pagina: int = 1
    ) -> Tuple[List[RegistroMedicacao], int]:
        """
        Obtém histórico de administração
        
        Args:
            usuario_id: ID do usuário
            medicamento_id: Filtrar por medicamento
            data_inicio: Data inicial
            data_fim: Data final
            limite: Número máximo de resultados
            pagina: Número da página
            
        Returns:
            Tuple[List[RegistroMedicacao], int]: Lista de registros e total
        """
        try:
            query = self.sessao.query(RegistroMedicacao).filter(
                RegistroMedicacao.usuario_id == usuario_id
            )
            
            # Aplicar filtros
            if medicamento_id:
                query = query.filter(RegistroMedicacao.medicamento_id == medicamento_id)
            
            if data_inicio:
                query = query.filter(
                    RegistroMedicacao.data_hora_administracao >= datetime.combine(data_inicio, datetime.min.time())
                )
            
            if data_fim:
                query = query.filter(
                    RegistroMedicacao.data_hora_administracao <= datetime.combine(data_fim, datetime.max.time())
                )
            
            # Calcular total
            total = query.count()
            
            # Aplicar paginação
            offset = (pagina - 1) * limite
            registros = query.order_by(
                desc(RegistroMedicacao.data_hora_administracao)
            ).offset(offset).limit(limite).all()
            
            return registros, total
            
        except Exception as erro:
            logger.error(f"Erro ao obter histórico de administração: {erro}")
            raise
    
    def calcular_aderencia_medicamento(
        self,
        medicamento_id: str,
        periodo_dias: int = 30
    ) -> Dict[str, Any]:
        """
        Calcula aderência ao medicamento
        
        Args:
            medicamento_id: ID do medicamento
            periodo_dias: Período para análise
            
        Returns:
            Dict: Métricas de aderência
        """
        try:
            medicamento = self.sessao.query(Medicamento).get(medicamento_id)
            if not medicamento:
                raise ValueError("Medicamento não encontrado")
            
            data_limite = datetime.utcnow() - timedelta(days=periodo_dias)
            
            # Obter registros do período
            registros = self.sessao.query(RegistroMedicacao).filter(
                RegistroMedicacao.medicamento_id == medicamento_id,
                RegistroMedicacao.data_hora_administracao >= data_limite
            ).all()
            
            # Se não há horários definidos, não é possível calcular aderência
            if not medicamento.horarios_administracao:
                return {
                    'aderencia_percentual': None,
                    'total_administracoes': len(registros),
                    'periodo_dias': periodo_dias,
                    'mensagem': 'Medicamento sem horários definidos'
                }
            
            # Calcular total de administrações esperadas
            horarios_por_dia = len(medicamento.horarios_administracao)
            dias_ativos = min(periodo_dias, (datetime.utcnow().date() - medicamento.data_inicio).days)
            
            if dias_ativos <= 0:
                return {
                    'aderencia_percentual': 0,
                    'total_administracoes': 0,
                    'administracoes_esperadas': 0,
                    'periodo_dias': periodo_dias,
                    'dias_ativos': 0
                }
            
            total_esperado = horarios_por_dia * dias_ativos
            total_real = len(registros)
            
            # Calcular percentual de aderência
            aderencia_percentual = (total_real / total_esperado * 100) if total_esperado > 0 else 0
            
            # Análise por horário
            analise_horarios = self._analisar_aderencia_por_horario(
                registros, 
                medicamento.horarios_administracao,
                periodo_dias
            )
            
            return {
                'aderencia_percentual': round(aderencia_percentual, 1),
                'total_administracoes': total_real,
                'administracoes_esperadas': total_esperado,
                'periodo_dias': periodo_dias,
                'dias_ativos': dias_ativos,
                'classificacao': self._classificar_aderencia(aderencia_percentual),
                'analise_horarios': analise_horarios,
                'media_atraso_minutos': self._calcular_media_atraso(registros)
            }
            
        except Exception as erro:
            logger.error(f"Erro ao calcular aderência: {erro}")
            raise
    
    def _analisar_aderencia_por_horario(
        self,
        registros: List[RegistroMedicacao],
        horarios: List[time],
        periodo_dias: int
    ) -> List[Dict[str, Any]]:
        """Analisa aderência por horário específico"""
        analise = []
        
        for horario in horarios:
            # Contar registros neste horário
            registros_horario = [
                r for r in registros 
                if r.horario_planejado == horario
            ]
            
            # Calcular aderência para este horário
            total_esperado = periodo_dias  # Uma vez por dia para cada horário
            total_real = len(registros_horario)
            aderencia = (total_real / total_esperado * 100) if total_esperado > 0 else 0
            
            # Calcular atraso médio
            atrasos = [
                r.atraso_minutos for r in registros_horario 
                if r.atraso_minutos is not None
            ]
            atraso_medio = sum(atrasos) / len(atrasos) if atrasos else 0
            
            analise.append({
                'horario': horario.strftime('%H:%M'),
                'aderencia_percentual': round(aderencia, 1),
                'total_administracoes': total_real,
                'atraso_medio_minutos': round(atraso_medio, 1),
                'classificacao': self._classificar_aderencia(aderencia)
            })
        
        return analise
    
    def _calcular_media_atraso(self, registros: List[RegistroMedicacao]) -> Optional[float]:
        """Calcula atraso médio das administrações"""
        atrasos = [
            r.atraso_minutos for r in registros 
            if r.atraso_minutos is not None and r.atraso_minutos > 0
        ]
        
        if not atrasos:
            return None
        
        return round(sum(atrasos) / len(atrasos), 1)
    
    def _classificar_aderencia(self, percentual: float) -> str:
        """Classifica o nível de aderência"""
        if percentual >= 95:
            return "excelente"
        elif percentual >= 85:
            return "boa"
        elif percentual >= 75:
            return "regular"
        elif percentual >= 60:
            return "baixa"
        else:
            return "muito_baixa"
    
    def atualizar_medicamento(
        self,
        medicamento_id: str,
        usuario_id: str,
        dados_atualizacao: Dict[str, Any]
    ) -> Medicamento:
        """
        Atualiza informações de um medicamento
        
        Args:
            medicamento_id: ID do medicamento
            usuario_id: ID do usuário (para verificação)
            dados_atualizacao: Dados para atualizar
            
        Returns:
            Medicamento: Medicamento atualizado
        """
        try:
            medicamento = self.sessao.query(Medicamento).filter(
                Medicamento.id == medicamento_id,
                Medicamento.usuario_id == usuario_id
            ).first()
            
            if not medicamento:
                raise ValueError("Medicamento não encontrado")
            
            # Campos que podem ser atualizados
            campos_permitidos = [
                'nome_medicamento', 'dosagem', 'via_administracao',
                'frequencia_diaria', 'horarios_administracao',
                'duracao_tratamento_dias', 'data_termino',
                'motivo_prescricao', 'estoque_atual', 'estoque_minimo',
                'local_armazenamento', 'em_uso', 'ativo',
                'interacoes_medicamentosas', 'precaucoes',
                'efeitos_colaterais'
            ]
            
            for campo, valor in dados_atualizacao.items():
                if campo in campos_permitidos:
                    setattr(medicamento, campo, valor)
            
            # Recalcular próxima administração se horários foram alterados
            if 'horarios_administracao' in dados_atualizacao:
                if medicamento.horarios_administracao:
                    medicamento.proxima_administracao = self._calcular_proxima_administracao(
                        medicamento.horarios_administracao
                    )
                else:
                    medicamento.proxima_administracao = None
            
            # Recalcular data de término se duração foi alterada
            if ('duracao_tratamento_dias' in dados_atualizacao and 
                dados_atualizacao['duracao_tratamento_dias']):
                medicamento.data_termino = medicamento.data_inicio + timedelta(
                    days=dados_atualizacao['duracao_tratamento_dias']
                )
            
            self.sessao.commit()
            
            logger.info(f"Medicamento {medicamento_id} atualizado")
            
            return medicamento
            
        except Exception as erro:
            self.sessao.rollback()
            logger.error(f"Erro ao atualizar medicamento: {erro}")
            raise
    
    def suspender_medicamento(
        self,
        medicamento_id: str,
        usuario_id: str,
        motivo: Optional[str] = None
    ) -> bool:
        """
        Suspende um medicamento temporariamente
        
        Args:
            medicamento_id: ID do medicamento
            usuario_id: ID do usuário
            motivo: Motivo da suspensão
            
        Returns:
            bool: True se suspenso com sucesso
        """
        try:
            medicamento = self.sessao.query(Medicamento).filter(
                Medicamento.id == medicamento_id,
                Medicamento.usuario_id == usuario_id
            ).first()
            
            if not medicamento:
                raise ValueError("Medicamento não encontrado")
            
            medicamento.em_uso = False
            medicamento.proxima_administracao = None
            
            # Registrar motivo se fornecido
            if motivo:
                if medicamento.observacoes:
                    medicamento.observacoes += f"\nSuspenso em {datetime.utcnow()}: {motivo}"
                else:
                    medicamento.observacoes = f"Suspenso em {datetime.utcnow()}: {motivo}"
            
            self.sessao.commit()
            
            logger.info(f"Medicamento {medicamento_id} suspenso por usuário {usuario_id}")
            
            return True
            
        except Exception as erro:
            self.sessao.rollback()
            logger.error(f"Erro ao suspender medicamento: {erro}")
            return False
    
    def reativar_medicamento(
        self,
        medicamento_id: str,
        usuario_id: str
    ) -> bool:
        """
        Reativa um medicamento suspenso
        
        Args:
            medicamento_id: ID do medicamento
            usuario_id: ID do usuário
            
        Returns:
            bool: True se reativado com sucesso
        """
        try:
            medicamento = self.sessao.query(Medicamento).filter(
                Medicamento.id == medicamento_id,
                Medicamento.usuario_id == usuario_id,
                Medicamento.ativo == True,
                Medicamento.em_uso == False
            ).first()
            
            if not medicamento:
                raise ValueError("Medicamento não encontrado ou já está em uso")
            
            medicamento.em_uso = True
            
            # Recalcular próxima administração
            if medicamento.horarios_administracao:
                medicamento.proxima_administracao = self._calcular_proxima_administracao(
                    medicamento.horarios_administracao
                )
            
            self.sessao.commit()
            
            logger.info(f"Medicamento {medicamento_id} reativado por usuário {usuario_id}")
            
            return True
            
        except Exception as erro:
            self.sessao.rollback()
            logger.error(f"Erro ao reativar medicamento: {erro}")
            return False
    
    def verificar_interacoes_medicamentosas(
        self,
        usuario_id: str,
        novo_medicamento: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Verifica interações medicamentosas com medicamentos existentes
        
        Args:
            usuario_id: ID do usuário
            novo_medicamento: Dados do novo medicamento
            
        Returns:
            List[Dict]: Lista de interações detectadas
        """
        try:
            # Buscar medicamentos ativos do usuário
            medicamentos_ativos = self.sessao.query(Medicamento).filter(
                Medicamento.usuario_id == usuario_id,
                Medicamento.ativo == True,
                Medicamento.em_uso == True
            ).all()
            
            interacoes = []
            
            # Aqui integraria com API de interações medicamentosas
            # Por enquanto, simularemos algumas verificações
            
            principio_ativo_novo = novo_medicamento.get('principio_ativo', '').lower()
            nome_novo = novo_medicamento.get('nome_medicamento', '').lower()
            
            # Lista de interações conhecidas (em produção, usar banco de dados especializado)
            interacoes_conhecidas = {
                'warfarin': ['aspirin', 'ibuprofen', 'naproxen'],
                'digoxin': ['furosemide', 'hydrochlorothiazide'],
                'lisinopril': ['ibuprofen', 'naproxen'],
                'metformin': ['alcohol', 'contrast_dye']
            }
            
            for medicamento in medicamentos_ativos:
                # Verificar por princípio ativo
                if medicamento.principio_ativo:
                    principio_ativo_existente = medicamento.principio_ativo.lower()
                    
                    # Verificar se há interação conhecida
                    if (principio_ativo_novo in interacoes_conhecidas and 
                        principio_ativo_existente in interacoes_conhecidas[principio_ativo_novo]):
                        
                        interacoes.append({
                            'tipo': 'interacao_medicamentosa',
                            'severidade': 'alta',
                            'medicamento_existente': medicamento.nome_medicamento,
                            'novo_medicamento': novo_medicamento.get('nome_medicamento'),
                            'descricao': f'Interação conhecida entre {principio_ativo_existente} e {principio_ativo_novo}',
                            'recomendacao': 'Consulte seu médico ou farmacêutico antes de combinar estes medicamentos'
                        })
                
                # Verificar duplicação
                if (principio_ativo_novo and medicamento.principio_ativo and
                    principio_ativo_novo == medicamento.principio_ativo.lower()):
                    
                    interacoes.append({
                        'tipo': 'duplicacao',
                        'severidade': 'moderada',
                        'medicamento_existente': medicamento.nome_medicamento,
                        'novo_medicamento': novo_medicamento.get('nome_medicamento'),
                        'descricao': f'Possível duplicação do princípio ativo {principio_ativo_novo}',
                        'recomendacao': 'Verifique se não está tomando o mesmo medicamento com nomes diferentes'
                    })
            
            return interacoes
            
        except Exception as erro:
            logger.error(f"Erro ao verificar interações: {erro}")
            return []
    
    def gerar_relatorio_medicamentos(
        self,
        usuario_id: str,
        periodo_meses: int = 6
    ) -> Dict[str, Any]:
        """
        Gera relatório completo de medicamentos
        
        Args:
            usuario_id: ID do usuário
            periodo_meses: Período para análise em meses
            
        Returns:
            Dict: Relatório detalhado
        """
        try:
            data_limite = datetime.utcnow() - timedelta(days=periodo_meses * 30)
            
            # Buscar medicamentos
            medicamentos, _ = self.obter_medicamentos_usuario(
                usuario_id=usuario_id,
                limite=1000
            )
            
            # Estatísticas gerais
            total_medicamentos = len(medicamentos)
            medicamentos_ativos = len([m for m in medicamentos if m.ativo])
            medicamentos_em_uso = len([m for m in medicamentos if m.em_uso])
            
            # Análise por categoria
            categorias = {}
            for medicamento in medicamentos:
                # Extrair categoria do nome (simplificado)
                categoria = self._extrair_categoria_medicamento(medicamento.nome_medicamento)
                if categoria not in categorias:
                    categorias[categoria] = 0
                categorias[categoria] += 1
            
            # Histórico de administração
            registros, _ = self.obter_historico_administracao(
                usuario_id=usuario_id,
                data_inicio=data_limite.date(),
                limite=1000
            )
            
            # Calcular aderência média
            aderencias = []
            for medicamento in medicamentos:
                if medicamento.em_uso:
                    aderencia_info = self.calcular_aderencia_medicamento(
                        str(medicamento.id),
                        periodo_dias=30
                    )
                    if aderencia_info.get('aderencia_percentual') is not None:
                        aderencias.append(aderencia_info['aderencia_percentual'])
            
            aderencia_media = sum(aderencias) / len(aderencias) if aderencias else 0
            
            # Alertas recentes
            alertas_estoque = []
            for medicamento in medicamentos:
                if (medicamento.estoque_atual is not None and 
                    medicamento.estoque_minimo is not None and
                    medicamento.estoque_atual <= medicamento.estoque_minimo):
                    
                    alertas_estoque.append({
                        'nome': medicamento.nome_medicamento,
                        'estoque_atual': medicamento.estoque_atual,
                        'estoque_minimo': medicamento.estoque_minimo
                    })
            
            return {
                'periodo_analise_meses': periodo_meses,
                'estatisticas_gerais': {
                    'total_medicamentos': total_medicamentos,
                    'medicamentos_ativos': medicamentos_ativos,
                    'medicamentos_em_uso': medicamentos_em_uso,
                    'aderencia_media_percentual': round(aderencia_media, 1),
                    'classificacao_aderencia': self._classificar_aderencia(aderencia_media)
                },
                'distribuicao_categorias': categorias,
                'administracoes_periodo': len(registros),
                'alertas_estoque': alertas_estoque,
                'recomendacoes': self._gerar_recomendacoes_relatorio(
                    medicamentos,
                    aderencia_media,
                    alertas_estoque
                ),
                'data_geracao': datetime.utcnow().isoformat()
            }
            
        except Exception as erro:
            logger.error(f"Erro ao gerar relatório: {erro}")
            raise
    
    def _extrair_categoria_medicamento(self, nome_medicamento: str) -> str:
        """Extrai categoria simplificada do medicamento"""
        nome = nome.lower()
        
        categorias = {
            'anti-hipertensivo': ['losartan', 'enalapril', 'captopril', 'hidroclorotiazida'],
            'antidiabético': ['metformina', 'glibenclamida', 'insulina'],
            'anticoagulante': ['varfarina', 'rivaroxabana', 'dabigatrana'],
            'analgésico': ['dipirona', 'paracetamol', 'ibuprofeno'],
            'estatina': ['sinvastatina', 'atorvastatina', 'rosuvastatina']
        }
        
        for categoria, medicamentos in categorias.items():
            for medicamento in medicamentos:
                if medicamento in nome:
                    return categoria
        
        return 'outros'
    
    def _gerar_recomendacoes_relatorio(
        self,
        medicamentos: List[Medicamento],
        aderencia_media: float,
        alertas_estoque: List[Dict[str, Any]]
    ) -> List[str]:
        """Gera recomendações baseadas no relatório"""
        recomendacoes = []
        
        # Recomendações de aderência
        if aderencia_media < 80:
            recomendacoes.append(
                "A aderência aos medicamentos está baixa. Considere usar alarmes ou lembretes."
            )
        elif aderencia_media < 95:
            recomendacoes.append(
                "A aderência está boa, mas pode melhorar. Continue com sua rotina."
            )
        else:
            recomendacoes.append(
                "Excelente aderência aos medicamentos! Continue assim."
            )
        
        # Recomendações de estoque
        if alertas_estoque:
            recomendacoes.append(
                f"Existem {len(alertas_estoque)} medicamentos com estoque baixo. "
                "Considere fazer uma nova compra."
            )
        
        # Verificar medicamentos próximos do vencimento
        hoje = date.today()
        for medicamento in medicamentos:
            if medicamento.data_termino:
                dias_para_termino = (medicamento.data_termino - hoje).days
                if 0 <= dias_para_termino <= 7:
                    recomendacoes.append(
                        f"O tratamento com {medicamento.nome_medicamento} "
                        f"termina em {dias_para_termino} dias. Consulte seu médico."
                    )
        
        return recomendacoes[:5]  # Limitar a 5 recomendações