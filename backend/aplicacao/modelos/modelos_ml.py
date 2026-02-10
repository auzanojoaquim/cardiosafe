"""
Modelos SQLAlchemy para aprendizado de máquina
"""

from sqlalchemy import (
    Column, String, Integer, Boolean, Date, DateTime, 
    DECIMAL, Text, ForeignKey, UniqueConstraint, Index,
    ARRAY, JSON, LargeBinary, Enum, func
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship, validates
import enum
from datetime import datetime
import uuid

from ..nucleo.base_dados import Base


class TipoModeloMLEnum(enum.Enum):
    """Tipos de modelos de machine learning"""
    CLASSIFICACAO = "classificacao"
    REGRESSAO = "regressao"
    CLUSTERIZACAO = "clusterizacao"
    SERIE_TEMPORAL = "serie_temporal"


class StatusModeloEnum(enum.Enum):
    """Status dos modelos ML"""
    TREINANDO = "treinando"
    TREINADO = "treinado"
    VALIDADO = "validado"
    PRODUCAO = "produção"
    ARQUIVADO = "arquivado"
    DEPRECIADO = "depreciado"


class ModeloAprendizadoMaquina(Base):
    """Modelo para armazenar informações de modelos ML"""
    
    __tablename__ = "modelos_aprendizado_maquina"
    
    # Identificação
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nome_modelo = Column(String(100), nullable=False)
    versao_modelo = Column(String(20), nullable=False)
    tipo_modelo = Column(
        Enum(TipoModeloMLEnum, name="tipo_modelo_enum"),
        nullable=False
    )
    algoritmo_principal = Column(String(100), nullable=False)
    
    # Treinamento
    dataset_treinamento = Column(String(200))
    tamanho_dataset_treinamento = Column(Integer)
    data_treinamento = Column(Date, nullable=False)
    duracao_treinamento_segundos = Column(Integer)
    parametros_treinamento = Column(JSONB)
    
    # Performance
    acuracia_treinamento = Column(DECIMAL(5, 4))
    acuracia_validacao = Column(DECIMAL(5, 4))
    acuracia_teste = Column(DECIMAL(5, 4))
    precisao = Column(DECIMAL(5, 4))
    recall = Column(DECIMAL(5, 4))
    f1_score = Column(DECIMAL(5, 4))
    auc_roc = Column(DECIMAL(5, 4))
    matriz_confusao = Column(JSONB)
    metricas_adicionais = Column(JSONB)
    
    # Características
    features_utilizadas = Column(ARRAY(Text))
    importancia_features = Column(JSONB)
    limiar_decision = Column(DECIMAL(5, 4))
    
    # Arquivos
    arquivo_modelo_path = Column(String(500), nullable=False)
    arquivo_preprocessador_path = Column(String(500))
    arquivo_encoder_path = Column(String(500))
    
    # Status
    status = Column(
        Enum(StatusModeloEnum, name="status_modelo_enum"),
        default=StatusModeloEnum.TREINADO
    )
    modelo_producao = Column(Boolean, default=False)
    
    # Metadados
    descricao_modelo = Column(Text)
    limitacoes_modelo = Column(Text)
    recomendacoes_uso = Column(Text)
    versao_api_compativel = Column(String(20))
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Constraints
    __table_args__ = (
        UniqueConstraint('nome_modelo', 'versao_modelo', name='uq_modelo_versao'),
        Index('idx_modelos_status', 'status'),
        Index('idx_modelos_producao', 'modelo_producao'),
    )
    
    @property
    def acuracia_media(self) -> float:
        """Calcula acurácia média do modelo"""
        acuracias = []
        if self.acuracia_treinamento:
            acuracias.append(float(self.acuracia_treinamento))
        if self.acuracia_validacao:
            acuracias.append(float(self.acuracia_validacao))
        if self.acuracia_teste:
            acuracias.append(float(self.acuracia_teste))
        
        if acuracias:
            return sum(acuracias) / len(acuracias)
        return 0.0
    
    @property
    def metadados_completos(self) -> dict:
        """Retorna todos os metadados do modelo"""
        return {
            'id': str(self.id),
            'nome': self.nome_modelo,
            'versao': self.versao_modelo,
            'tipo': self.tipo_modelo.value,
            'algoritmo': self.algoritmo_principal,
            'status': self.status.value,
            'em_producao': self.modelo_producao,
            'acuracia_treinamento': float(self.acuracia_treinamento) if self.acuracia_treinamento else None,
            'acuracia_teste': float(self.acuracia_teste) if self.acuracia_teste else None,
            'acuracia_media': self.acuracia_media,
            'features_utilizadas': self.features_utilizadas,
            'data_treinamento': self.data_treinamento.isoformat() if self.data_treinamento else None,
            'descricao': self.descricao_modelo,
            'limitacoes': self.limitacoes_modelo
        }
    
    def verificar_acuracia_minima(self, acuracia_minima: float = 0.90) -> bool:
        """Verifica se o modelo atende à acurácia mínima"""
        return self.acuracia_media >= acuracia_minima
    
    def __repr__(self):
        return f"<ModeloAprendizadoMaquina(nome={self.nome_modelo}, versao={self.versao_modelo}, acuracia={self.acuracia_media:.4f})>"


class TipoAnaliseEnum(enum.Enum):
    """Tipos de análise preditiva"""
    RISCO_CARDIOVASCULAR = "risco_cardiovascular"
    RISCO_DIABETES = "risco_diabetes"
    PREDICAO_PRESTACAO = "predicao_pressao"
    CLASSIFICACAO_GLICEMIA = "classificacao_glicemia"
    DETECCAO_ANOMALIAS = "detecao_anomalias"
    RECOMENDACAO_TRATAMENTO = "recomendacao_tratamento"


class ClassificacaoRiscoEnum(enum.Enum):
    """Classificações de risco"""
    MUITO_BAIXO = "muito_baixo"
    BAIXO = "baixo"
    MODERADO = "moderado"
    ALTO = "alto"
    MUITO_ALTO = "muito_alto"
    CRITICO = "critico"


class PrevisaoAnalise(Base):
    """Modelo para armazenar previsões e análises"""
    
    __tablename__ = "previsoes_analises"
    
    # Identificação
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    usuario_id = Column(
        UUID(as_uuid=True),
        ForeignKey('usuarios.id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )
    modelo_id = Column(
        UUID(as_uuid=True),
        ForeignKey('modelos_aprendizado_maquina.id'),
        nullable=False,
        index=True
    )
    
    # Contexto
    tipo_analise = Column(
        Enum(TipoAnaliseEnum, name="tipo_analise_enum"),
        nullable=False
    )
    data_hora_analise = Column(DateTime, default=datetime.utcnow)
    dados_entrada = Column(JSONB, nullable=False)
    
    # Resultados
    resultado_bruto = Column(JSONB)
    pontuacao_risco = Column(DECIMAL(5, 4))
    classificacao_risco = Column(
        Enum(ClassificacaoRiscoEnum, name="classificacao_risco_enum")
    )
    probabilidade_positiva = Column(DECIMAL(5, 4))
    intervalo_confianca_inferior = Column(DECIMAL(5, 4))
    intervalo_confianca_superior = Column(DECIMAL(5, 4))
    
    # Explicabilidade
    fatores_contribuintes = Column(JSONB)
    importancia_features = Column(JSONB)
    explicacao_resultado = Column(Text)
    
    # Recomendações
    recomendacoes_imediatas = Column(ARRAY(Text))
    recomendacoes_longo_prazo = Column(ARRAY(Text))
    acoes_sugeridas = Column(ARRAY(Text))
    
    # Alertas
    alerta_gerado = Column(Boolean, default=False)
    nivel_alerta = Column(String(30))
    mensagem_alerta = Column(Text)
    
    # Validação
    validado_por_profissional = Column(Boolean, default=False)
    profissional_validacao = Column(String(150))
    data_validacao = Column(Date)
    observacoes_validacao = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relacionamentos
    usuario = relationship("Usuario")
    modelo = relationship("ModeloAprendizadoMaquina")
    
    # Índices
    __table_args__ = (
        Index('idx_previsoes_usuario_tipo', 'usuario_id', 'tipo_analise'),
        Index('idx_previsoes_classificacao_data', 'classificacao_risco', 'data_hora_analise'),
        Index('idx_previsoes_alerta', 'alerta_gerado'),
    )
    
    @property
    def risco_elevado(self) -> bool:
        """Verifica se o risco é elevado"""
        riscos_elevados = [
            ClassificacaoRiscoEnum.ALTO,
            ClassificacaoRiscoEnum.MUITO_ALTO,
            ClassificacaoRiscoEnum.CRITICO
        ]
        return self.classificacao_risco in riscos_elevados
    
    @property
    def intervalo_confianca_texto(self) -> str:
        """Retorna intervalo de confiança formatado"""
        if (self.intervalo_confianca_inferior and 
            self.intervalo_confianca_superior):
            inferior = float(self.intervalo_confianca_inferior) * 100
            superior = float(self.intervalo_confianca_superior) * 100
            return f"{inferior:.1f}% - {superior:.1f}%"
        return "N/A"
    
    def gerar_resumo_analise(self) -> dict:
        """Gera resumo da análise para exibição"""
        return {
            'id': str(self.id),
            'tipo_analise': self.tipo_analise.value,
            'data_analise': self.data_hora_analise.isoformat(),
            'classificacao_risco': self.classificacao_risco.value if self.classificacao_risco else None,
            'pontuacao_risco': float(self.pontuacao_risco) if self.pontuacao_risco else None,
            'probabilidade_positiva': float(self.probabilidade_positiva) * 100 if self.probabilidade_positiva else None,
            'intervalo_confianca': self.intervalo_confianca_texto,
            'alerta_gerado': self.alerta_gerado,
            'nivel_alerta': self.nivel_alerta,
            'recomendacoes_imediatas': self.recomendacoes_imediatas[:3] if self.recomendacoes_imediatas else [],
            'validado_por_profissional': self.validado_por_profissional
        }
    
    def calcular_severidade_alerta(self) -> Optional[str]:
        """Calcula severidade do alerta baseado no risco"""
        if not self.classificacao_risco:
            return None
        
        severidade_map = {
            ClassificacaoRiscoEnum.MUITO_BAIXO: None,
            ClassificacaoRiscoEnum.BAIXO: None,
            ClassificacaoRiscoEnum.MODERADO: "baixo",
            ClassificacaoRiscoEnum.ALTO: "medio",
            ClassificacaoRiscoEnum.MUITO_ALTO: "alto",
            ClassificacaoRiscoEnum.CRITICO: "critico"
        }
        
        return severidade_map.get(self.classificacao_risco)
    
    def __repr__(self):
        return f"<PrevisaoAnalise(id={self.id}, tipo={self.tipo_analise.value}, risco={self.classificacao_risco.value if self.classificacao_risco else 'N/A'})>"