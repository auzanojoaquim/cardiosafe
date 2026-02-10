"""
Modelos SQLAlchemy para medições e dados de saúde
"""

from sqlalchemy import (
    Column, String, Integer, Boolean, Date, DateTime, 
    DECIMAL, Text, ForeignKey, UniqueConstraint, Index,
    ARRAY, JSON, LargeBinary, Enum, func, CheckConstraint
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship, validates
import enum
from datetime import datetime
import uuid
from typing import Optional

from ..nucleo.base_dados import Base
from ..nucleo.seguranca import validador_dados


class TipoMedicaoEnum(enum.Enum):
    """Tipos de medição de saúde"""
    PRESSAO_ARTERIAL = "pressao_arterial"
    GLICEMIA = "glicemia"
    COLESTEROL = "colesterol"
    FREQUENCIA_CARDIACA = "frequencia_cardiaca"
    OXIMETRIA = "oximetria"
    PESO = "peso"
    TEMPERATURA = "temperatura"
    COMPLETA = "completa"


class ClassificacaoPressaoEnum(enum.Enum):
    """Classificação da pressão arterial"""
    HIPOTENSAO = "hipotensao"
    NORMAL = "normal"
    ELEVADA = "elevada"
    HIPERTENSAO_ESTAGIO_1 = "hipertensao_estagio_1"
    HIPERTENSAO_ESTAGIO_2 = "hipertensao_estagio_2"
    CRISE_HIPERTENSIVA = "crise_hipertensiva"
    INDETERMINADO = "indeterminado"


class NivelConfiancaEnum(enum.Enum):
    """Níveis de confiança da medição"""
    BAIXA = "baixa"
    MEDIA = "media"
    ALTA = "alta"
    MUITO_ALTA = "muito_alta"


class MedicaoSaude(Base):
    """Modelo para medições de saúde"""
    
    __tablename__ = "medicoes_saude"
    
    # Identificação
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    usuario_id = Column(
        UUID(as_uuid=True),
        ForeignKey('usuarios.id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )
    sessao_medicao_id = Column(UUID(as_uuid=True))
    tipo_medicao = Column(
        Enum(TipoMedicaoEnum, name="tipo_medicao_enum"),
        nullable=False
    )
    dispositivo_origem = Column(String(100))
    
    # Pressão arterial
    pressao_sistolica = Column(Integer)
    pressao_diastolica = Column(Integer)
    pressao_media = Column(Integer)
    pressao_pulso = Column(Integer)
    classificacao_pressao = Column(
        Enum(ClassificacaoPressaoEnum, name="classificacao_pressao_enum")
    )
    
    # Glicemia
    glicemia_jejum_mg_dl = Column(Integer)
    glicemia_pos_prandial_mg_dl = Column(Integer)
    glicemia_aleatoria_mg_dl = Column(Integer)
    hba1c_percentual = Column(DECIMAL(4, 2))
    
    # Perfil lipídico
    colesterol_total_mg_dl = Column(Integer)
    colesterol_ldl_mg_dl = Column(Integer)
    colesterol_hdl_mg_dl = Column(Integer)
    triglicerideos_mg_dl = Column(Integer)
    relacao_colesterol_total_hdl = Column(DECIMAL(4, 2))
    
    # Cardíaco
    frequencia_cardiaca_bpm = Column(Integer)
    ritmo_cardiaco = Column(String(30))
    variabilidade_frequencia_cardiaca = Column(Integer)
    pressao_arterial_media = Column(Integer)
    
    # Respiratório
    saturacao_oxigenio_percentual = Column(DECIMAL(4, 1))
    frequencia_respiratoria_rpm = Column(Integer)
    pico_fluxo_expiratorio_l_min = Column(Integer)
    
    # Antropométricos
    peso_kg = Column(DECIMAL(5, 2))
    altura_cm = Column(DECIMAL(5, 2))
    imc = Column(DECIMAL(5, 2))
    circunferencia_abdominal_cm = Column(DECIMAL(5, 2))
    percentual_gordura_corporal = Column(DECIMAL(4, 2))
    massa_muscular_kg = Column(DECIMAL(5, 2))
    
    # Outros parâmetros
    temperatura_celsius = Column(DECIMAL(4, 2))
    glicose_cetona_mmol_l = Column(DECIMAL(4, 2))
    acido_urico_mg_dl = Column(DECIMAL(5, 2))
    creatinina_mg_dl = Column(DECIMAL(4, 2))
    
    # Sintomas e contexto
    sintomas_presentes = Column(Text)
    sintomas_severidade = Column(String(20))
    contexto_medicao = Column(String(100))
    posicao_corporal = Column(String(30))
    braco_utilizado = Column(String(10))
    
    # Localização
    latitude = Column(DECIMAL(10, 8))
    longitude = Column(DECIMAL(11, 8))
    altitude = Column(DECIMAL(7, 2))
    localizacao_descricao = Column(Text)
    
    # Metadados
    data_hora_medicao = Column(DateTime, nullable=False, index=True)
    duracao_medicao_segundos = Column(Integer)
    confianca_medicao = Column(
        Enum(NivelConfiancaEnum, name="nivel_confianca_enum")
    )
    observacoes = Column(Text)
    anexos_urls = Column(ARRAY(Text))
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relacionamentos
    usuario = relationship("Usuario")
    
    # Índices e constraints
    __table_args__ = (
        Index('idx_medicoes_usuario_tipo_data', 'usuario_id', 'tipo_medicao', 'data_hora_medicao'),
        Index('idx_medicoes_data', 'data_hora_medicao'),
        Index('idx_medicoes_classificacao', 'classificacao_pressao'),
        
        # Constraints de validação
        CheckConstraint(
            'pressao_sistolica BETWEEN 50 AND 300',
            name='check_pressao_sistolica_range'
        ),
        CheckConstraint(
            'pressao_diastolica BETWEEN 30 AND 200',
            name='check_pressao_diastolica_range'
        ),
        CheckConstraint(
            'pressao_sistolica > pressao_diastolica',
            name='check_pressao_sistolica_maior'
        ),
        CheckConstraint(
            'glicemia_jejum_mg_dl BETWEEN 20 AND 500',
            name='check_glicemia_jejum_range'
        ),
        CheckConstraint(
            'frequencia_cardiaca_bpm BETWEEN 30 AND 250',
            name='check_frequencia_cardiaca_range'
        ),
        CheckConstraint(
            'saturacao_oxigenio_percentual BETWEEN 70 AND 100',
            name='check_saturacao_oxigenio_range'
        ),
    )
    
    @validates('pressao_sistolica', 'pressao_diastolica')
    def validar_pressao_arterial(self, chave, valor):
        """Valida valores de pressão arterial"""
        if valor is not None:
            if chave == 'pressao_sistolica':
                if not (50 <= valor <= 300):
                    raise ValueError("Pressão sistólica fora do intervalo válido")
            else:
                if not (30 <= valor <= 200):
                    raise ValueError("Pressão diastólica fora do intervalo válido")
        return valor
    
    @validates('glicemia_jejum_mg_dl', 'glicemia_pos_prandial_mg_dl', 'glicemia_aleatoria_mg_dl')
    def validar_glicemia(self, chave, valor):
        """Valida valores de glicemia"""
        if valor is not None:
            if not validador_dados.validar_glicemia(valor):
                raise ValueError(f"Valor de glicemia inválido: {valor}")
        return valor
    
    @validates('frequencia_cardiaca_bpm')
    def validar_frequencia_cardiaca(self, chave, valor):
        """Valida frequência cardíaca"""
        if valor is not None:
            if not validador_dados.validar_frequencia_cardiaca(valor):
                raise ValueError(f"Frequência cardíaca inválida: {valor}")
        return valor
    
    def calcular_pressao_media(self):
        """Calcula pressão arterial média"""
        if self.pressao_sistolica and self.pressao_diastolica:
            self.pressao_media = round(
                (2 * self.pressao_diastolica + self.pressao_sistolica) / 3
            )
    
    def calcular_pressao_pulso(self):
        """Calcula pressão de pulso"""
        if self.pressao_sistolica and self.pressao_diastolica:
            self.pressao_pulso = self.pressao_sistolica - self.pressao_diastolica
    
    def classificar_pressao(self) -> ClassificacaoPressaoEnum:
        """Classifica a pressão arterial conforme diretrizes"""
        if not self.pressao_sistolica or not self.pressao_diastolica:
            return ClassificacaoPressaoEnum.INDETERMINADO
        
        sistolica = self.pressao_sistolica
        diastolica = self.pressao_diastolica
        
        if sistolica < 90 or diastolica < 60:
            return ClassificacaoPressaoEnum.HIPOTENSAO
        elif sistolica < 120 and diastolica < 80:
            return ClassificacaoPressaoEnum.NORMAL
        elif 120 <= sistolica <= 129 and diastolica < 80:
            return ClassificacaoPressaoEnum.ELEVADA
        elif (130 <= sistolica <= 139) or (80 <= diastolica <= 89):
            return ClassificacaoPressaoEnum.HIPERTENSAO_ESTAGIO_1
        elif (140 <= sistolica <= 179) or (90 <= diastolica <= 119):
            return ClassificacaoPressaoEnum.HIPERTENSAO_ESTAGIO_2
        elif sistolica >= 180 or diastolica >= 120:
            return ClassificacaoPressaoEnum.CRISE_HIPERTENSIVA
        else:
            return ClassificacaoPressaoEnum.INDETERMINADO
    
    def calcular_imc(self):
        """Calcula IMC se altura e peso estiverem disponíveis"""
        if self.peso_kg and self.altura_cm and self.altura_cm > 0:
            altura_metros = float(self.altura_cm) / 100
            self.imc = round(float(self.peso_kg) / (altura_metros ** 2), 2)
    
    def determinar_confianca_medicao(self) -> NivelConfiancaEnum:
        """
        Determina nível de confiança baseado em vários fatores
        """
        fatores = []
        
        # Fator dispositivo
        if self.dispositivo_origem:
            dispositivos_confiaveis = ["Omron", "Microlife", "Garmin", "Apple Watch"]
            if any(disp in self.dispositivo_origem for disp in dispositivos_confiaveis):
                fatores.append(1)
            else:
                fatores.append(0.5)
        
        # Fator sintomas
        if self.sintomas_presentes:
            fatores.append(0.7)
        else:
            fatores.append(0.9)
        
        # Fator posição corporal
        if self.posicao_corporal == "sentado":
            fatores.append(1)
        else:
            fatores.append(0.8)
        
        # Calcular confiança média
        if fatores:
            confianca_media = sum(fatores) / len(fatores)
            
            if confianca_media >= 0.9:
                return NivelConfiancaEnum.MUITO_ALTA
            elif confianca_media >= 0.7:
                return NivelConfiancaEnum.ALTA
            elif confianca_media >= 0.5:
                return NivelConfiancaEnum.MEDIA
            else:
                return NivelConfiancaEnum.BAIXA
        
        return NivelConfiancaEnum.MEDIA
    
    def gerar_resumo_medicao(self) -> str:
        """Gera resumo textual da medição"""
        resumo = f"Medição {self.tipo_medicao.value} em {self.data_hora_medicao.strftime('%d/%m/%Y %H:%M')}"
        
        if self.pressao_sistolica and self.pressao_diastolica:
            resumo += f"\nPressão: {self.pressao_sistolica}/{self.pressao_diastolica} mmHg"
            resumo += f" ({self.classificacao_pressao.value})"
        
        if self.frequencia_cardiaca_bpm:
            resumo += f"\nFrequência cardíaca: {self.frequencia_cardiaca_bpm} bpm"
        
        if self.saturacao_oxigenio_percentual:
            resumo += f"\nSat. O2: {self.saturacao_oxigenio_percentual}%"
        
        if self.sintomas_presentes:
            resumo += f"\nSintomas: {self.sintomas_presentes}"
        
        return resumo
    
    def to_dict(self) -> dict:
        """Converte medição para dicionário"""
        return {
            'id': str(self.id),
            'tipo_medicao': self.tipo_medicao.value,
            'pressao_sistolica': self.pressao_sistolica,
            'pressao_diastolica': self.pressao_diastolica,
            'classificacao_pressao': self.classificacao_pressao.value if self.classificacao_pressao else None,
            'frequencia_cardiaca_bpm': self.frequencia_cardiaca_bpm,
            'saturacao_oxigenio_percentual': self.saturacao_oxigenio_percentual,
            'data_hora_medicao': self.data_hora_medicao.isoformat(),
            'confianca_medicao': self.confianca_medicao.value if self.confianca_medicao else None,
            'observacoes': self.observacoes
        }
    
    def __repr__(self):
        return f"<MedicaoSaude(id={self.id}, tipo={self.tipo_medicao.value}, data={self.data_hora_medicao})>"


class CondicaoDiagnostico(Base):
    """Modelo para condições e diagnósticos médicos"""
    
    __tablename__ = "condicoes_diagnosticos"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    usuario_id = Column(
        UUID(as_uuid=True),
        ForeignKey('usuarios.id', ondelete='CASCADE'),
        nullable=False,
        index=True
    )
    
    tipo_condicao = Column(String(50), nullable=False)
    codigo_cid = Column(String(10))
    nome_condicao = Column(String(200), nullable=False)
    
    data_diagnostico = Column(Date)
    diagnostico_por_profissional = Column(Boolean, default=True)
    nome_profissional = Column(String(150))
    especialidade_profissional = Column(String(100))
    instituicao_diagnostico = Column(String(200))
    
    # Status e controle
    condicao_ativa = Column(Boolean, default=True)
    gravidade = Column(String(30))
    em_tratamento = Column(Boolean, default=False)
    controlada = Column(Boolean, default=False)
    data_controle = Column(Date)
    
    # Detalhes
    detalhes_sintomas = Column(Text)
    exames_realizados = Column(Text)
    resultado_exames = Column(Text)
    observacoes = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    usuario = relationship("Usuario")
    
    # Índices
    __table_args__ = (
        Index('idx_condicoes_usuario_tipo', 'usuario_id', 'tipo_condicao'),
        Index('idx_condicoes_ativa', 'condicao_ativa'),
        Index('idx_condicoes_cid', 'codigo_cid'),
    )
    
    @property
    def tempo_desde_diagnostico(self) -> Optional[int]:
        """Calcula tempo em dias desde o diagnóstico"""
        if self.data_diagnostico:
            from datetime import date
            return (date.today() - self.data_diagnostico).days
        return None
    
    def __repr__(self):
        return f"<CondicaoDiagnostico(id={self.id}, condicao={self.nome_condicao}, ativa={self.condicao_ativa})>"