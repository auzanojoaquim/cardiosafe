"""
Modelos SQLAlchemy para usuários e perfis
"""

from sqlalchemy import (
    Column, String, Integer, Boolean, Date, DateTime, 
    DECIMAL, Text, ForeignKey, UniqueConstraint, Index,
    ARRAY, JSON, LargeBinary, Enum, func
)
from sqlalchemy.dialects.postgresql import UUID, ENUM
from sqlalchemy.orm import relationship, validates
import enum
from datetime import datetime, date
import uuid

from ..nucleo.base_dados import Base
from ..nucleo.seguranca import validador_dados, criptografia


class TipoContaEnum(enum.Enum):
    """Tipos de conta do sistema"""
    PACIENTE = "paciente"
    FAMILIAR = "familiar"
    PROFISSIONAL = "profissional"
    ADMINISTRADOR = "administrador"


class GeneroEnum(enum.Enum):
    """Gêneros disponíveis"""
    MASCULINO = "masculino"
    FEMININO = "feminino"
    NAO_INFORMADO = "nao_informado"
    OUTRO = "outro"


class Usuario(Base):
    """Modelo de usuário do sistema"""
    
    __tablename__ = "usuarios"
    
    # Identificação
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    senha_hash = Column(String(255), nullable=False)
    
    # Dados pessoais
    nome_completo = Column(String(150), nullable=False)
    nome_apresentacao = Column(String(100))
    data_nascimento = Column(Date)
    genero = Column(
        ENUM(GeneroEnum, name="genero_enum"),
        default=GeneroEnum.NAO_INFORMADO
    )
    
    # Contato
    telefone_principal = Column(String(20))
    telefone_secundario = Column(String(20))
    cpf = Column(String(14), unique=True)
    foto_perfil_url = Column(Text)
    
    # Endereço (criptografado)
    cep = Column(String(10))
    logradouro_criptografado = Column(LargeBinary)
    numero_criptografado = Column(LargeBinary)
    complemento_criptografado = Column(LargeBinary)
    bairro_criptografado = Column(LargeBinary)
    cidade_criptografado = Column(LargeBinary)
    estado = Column(String(2))
    pais = Column(String(50), default="Brasil")
    
    # Preferências
    idioma = Column(String(10), default="pt-BR")
    fuso_horario = Column(String(50), default="America/Sao_Paulo")
    tema = Column(String(20), default="claro")
    notificacoes_email = Column(Boolean, default=True)
    notificacoes_push = Column(Boolean, default=True)
    notificacoes_sms = Column(Boolean, default=False)
    
    # Status
    ativo = Column(Boolean, default=True)
    verificado = Column(Boolean, default=False)
    tipo_conta = Column(
        ENUM(TipoContaEnum, name="tipo_conta_enum"),
        default=TipoContaEnum.PACIENTE
    )
    nivel_acesso = Column(Integer, default=1)
    
    # Auditoria
    data_ultimo_login = Column(DateTime)
    data_ultima_atividade = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    perfil_saude = relationship(
        "PerfilSaude",
        back_populates="usuario",
        uselist=False,
        cascade="all, delete-orphan"
    )
    
    # Índices
    __table_args__ = (
        Index('idx_usuarios_email', 'email'),
        Index('idx_usuarios_cpf', 'cpf'),
        Index('idx_usuarios_tipo_conta', 'tipo_conta'),
        Index('idx_usuarios_ultima_atividade', 'data_ultima_atividade'),
    )
    
    @validates('email')
    def validar_email(self, chave, email):
        """Valida formato do email"""
        if not validador_dados.validar_email(email):
            raise ValueError("Formato de email inválido")
        return email.lower()
    
    @validates('cpf')
    def validar_cpf(self, chave, cpf):
        """Valida CPF"""
        if cpf and not validador_dados.validar_cpf(cpf):
            raise ValueError("CPF inválido")
        return cpf
    
    @validates('data_nascimento')
    def validar_data_nascimento(self, chave, data_nascimento):
        """Valida data de nascimento"""
        if data_nascimento:
            if not validador_dados.validar_data_nascimento(data_nascimento.isoformat()):
                raise ValueError("Data de nascimento inválida")
            
            # Não permitir data futura
            if data_nascimento > date.today():
                raise ValueError("Data de nascimento não pode ser futura")
        
        return data_nascimento
    
    @property
    def idade(self) -> Optional[int]:
        """Calcula idade do usuário"""
        if not self.data_nascimento:
            return None
        
        hoje = date.today()
        idade = hoje.year - self.data_nascimento.year
        
        # Ajustar se ainda não fez aniversário este ano
        if (hoje.month, hoje.day) < (self.data_nascimento.month, self.data_nascimento.day):
            idade -= 1
        
        return idade
    
    @property
    def logradouro(self) -> Optional[str]:
        """Descriptografa logradouro"""
        if self.logradouro_criptografado:
            return criptografia.descriptografar(
                self.logradouro_criptografado.decode('utf-8')
            )
        return None
    
    @logradouro.setter
    def logradouro(self, valor: str):
        """Criptografa logradouro"""
        if valor:
            self.logradouro_criptografado = criptografia.criptografar(
                valor
            ).encode('utf-8')
        else:
            self.logradouro_criptografado = None
    
    # Propriedades similares para outros campos criptografados
    @property
    def numero(self) -> Optional[str]:
        if self.numero_criptografado:
            return criptografia.descriptografar(
                self.numero_criptografado.decode('utf-8')
            )
        return None
    
    @numero.setter
    def numero(self, valor: str):
        if valor:
            self.numero_criptografado = criptografia.criptografar(
                valor
            ).encode('utf-8')
        else:
            self.numero_criptografado = None
    
    def atualizar_ultima_atividade(self):
        """Atualiza timestamp da última atividade"""
        self.data_ultima_atividade = datetime.utcnow()
    
    def tem_permissao(self, permissao: str) -> bool:
        """Verifica se usuário tem determinada permissão"""
        # Em uma implementação real, verificar contra tabela de permissões
        permissoes_por_tipo = {
            TipoContaEnum.PACIENTE: ['ler_dados', 'escrever_dados'],
            TipoContaEnum.PROFISSIONAL: ['ler_dados', 'escrever_dados', 'acesso_pacientes'],
            TipoContaEnum.ADMINISTRADOR: ['ler_dados', 'escrever_dados', 'acesso_pacientes', 'administrar_sistema']
        }
        
        return permissao in permissoes_por_tipo.get(self.tipo_conta, [])
    
    def __repr__(self):
        return f"<Usuario(id={self.id}, email={self.email}, tipo={self.tipo_conta.value})>"


class PerfilSaude(Base):
    """Perfil completo de saúde do usuário"""
    
    __tablename__ = "perfis_saude"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    usuario_id = Column(
        UUID(as_uuid=True),
        ForeignKey('usuarios.id', ondelete='CASCADE'),
        unique=True,
        nullable=False
    )
    
    # Dados antropométricos
    altura_cm = Column(DECIMAL(5, 2))  # Em centímetros
    peso_kg = Column(DECIMAL(5, 2))    # Em quilogramas
    imc = Column(DECIMAL(4, 2))
    circunferencia_abdominal_cm = Column(DECIMAL(5, 2))
    tipo_corporal = Column(String(30))
    
    # Histórico familiar
    historico_familiar_hipertensao = Column(Boolean, default=False)
    historico_familiar_diabetes = Column(Boolean, default=False)
    historico_familiar_doencas_cardiovasculares = Column(Boolean, default=False)
    historico_familiar_avc = Column(Boolean, default=False)
    historico_familiar_cancer = Column(Boolean, default=False)
    detalhes_historico_familiar = Column(Text)
    
    # Hábitos de vida
    tabagismo_status = Column(String(30))
    anos_tabagismo = Column(Integer)
    cigarros_por_dia = Column(Integer)
    data_parada = Column(Date)
    
    consumo_alcool = Column(String(30))
    copos_por_semana = Column(Integer)
    
    atividade_fisica = Column(String(30))
    horas_exercicio_semana = Column(DECIMAL(4, 2))
    tipo_exercicios = Column(Text)
    
    # Sono
    horas_sono_diarias = Column(DECIMAL(4, 2))
    qualidade_sono = Column(String(20))
    apneia_sono_suspeita = Column(Boolean, default=False)
    
    # Alimentação
    dieta_tipo = Column(String(50))
    consumo_sal = Column(String(20))
    consumo_acucar = Column(String(20))
    consumo_gordura = Column(String(20))
    consumo_frutas_legumes = Column(String(20))
    
    # Saúde mental
    nivel_estresse = Column(String(20))
    ansiedade_frequencia = Column(String(20))
    depressao_historico = Column(Boolean, default=False)
    
    # Doenças pré-existentes
    hipertensao_diagnosticada = Column(Boolean, default=False)
    diabetes_diagnosticada = Column(Boolean, default=False)
    dislipidemia_diagnosticada = Column(Boolean, default=False)
    asma_diagnosticada = Column(Boolean, default=False)
    dpoc_diagnosticada = Column(Boolean, default=False)
    doenca_renal_cronica = Column(Boolean, default=False)
    tireoide_problemas = Column(Boolean, default=False)
    outras_doencas = Column(Text)
    
    # Cirurgias e hospitalizações
    cirurgias_previas = Column(Text)
    hospitalizacoes_ultimos_5_anos = Column(Integer, default=0)
    
    # Alergias
    alergias_medicamentos = Column(Text)
    alergias_alimentos = Column(Text)
    alergias_outros = Column(Text)
    
    # Vacinação
    vacina_gripe_ultimo_ano = Column(Boolean, default=False)
    outras_vacinas = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    usuario = relationship("Usuario", back_populates="perfil_saude")
    
    # Índices
    __table_args__ = (
        Index('idx_perfil_saude_usuario', 'usuario_id'),
        Index('idx_perfil_saude_imc', 'imc'),
    )
    
    @validates('altura_cm')
    def validar_altura(self, chave, altura):
        """Valida altura em centímetros"""
        if altura is not None:
            if not (100 <= altura <= 250):
                raise ValueError("Altura deve estar entre 100 e 250 cm")
        return altura
    
    @validates('peso_kg')
    def validar_peso(self, chave, peso):
        """Valida peso em quilogramas"""
        if peso is not None:
            if not (20 <= peso <= 300):
                raise ValueError("Peso deve estar entre 20 e 300 kg")
        return peso
    
    @property
    def possui_fatores_risco(self) -> bool:
        """Verifica se possui fatores de risco cardiovascular"""
        fatores = [
            self.hipertensao_diagnosticada,
            self.diabetes_diagnosticada,
            self.dislipidemia_diagnosticada,
            self.historico_familiar_doencas_cardiovasculares,
            self.tabagismo_status in ['fumante_ocasional', 'fumante_frequente'],
            self.consumo_alcool in ['frequente', 'excessivo'],
            self.atividade_fisica in ['sedentario', 'leve'],
            self.imc and self.imc >= 30  # Obesidade
        ]
        
        return any(fatores)
    
    def calcular_imc(self):
        """Calcula IMC baseado em altura e peso"""
        if self.altura_cm and self.peso_kg and self.altura_cm > 0:
            altura_metros = float(self.altura_cm) / 100
            self.imc = round(float(self.peso_kg) / (altura_metros ** 2), 2)
    
    def classificar_imc(self) -> Optional[str]:
        """Classifica IMC de acordo com OMS"""
        if not self.imc:
            return None
        
        imc_valor = float(self.imc)
        
        if imc_valor < 18.5:
            return "abaixo_peso"
        elif imc_valor < 25:
            return "peso_normal"
        elif imc_valor < 30:
            return "sobrepeso"
        elif imc_valor < 35:
            return "obesidade_grau_1"
        elif imc_valor < 40:
            return "obesidade_grau_2"
        else:
            return "obesidade_grau_3"
    
    def atualizar_estilo_vida_score(self) -> int:
        """
        Calcula score de estilo de vida (0-100)
        Quanto maior, melhor o estilo de vida
        """
        score = 50  # Base
        
        # Atividade física
        if self.atividade_fisica == "atleta":
            score += 15
        elif self.atividade_fisica == "ativo":
            score += 10
        elif self.atividade_fisica == "moderado":
            score += 5
        elif self.atividade_fisica == "sedentario":
            score -= 10
        
        # Tabagismo
        if self.tabagismo_status == "nunca_fumou":
            score += 10
        elif self.tabagismo_status == "ex_fumante":
            score += 5
        elif self.tabagismo_status in ["fumante_ocasional", "fumante_frequente"]:
            score -= 15
        
        # Consumo de álcool
        if self.consumo_alcool in ["nunca", "social_ocasional"]:
            score += 5
        elif self.consumo_alcool in ["frequente", "excessivo"]:
            score -= 10
        
        # Sono
        if self.horas_sono_diarias:
            if 7 <= float(self.horas_sono_diarias) <= 9:
                score += 10
            elif 6 <= float(self.horas_sono_diarias) < 7:
                score += 5
            else:
                score -= 5
        
        # Alimentação
        if self.consumo_frutas_legumes == "alto":
            score += 10
        elif self.consumo_frutas_legumes == "moderado":
            score += 5
        
        if self.consumo_sal in ["baixo", "moderado"]:
            score += 5
        elif self.consumo_sal in ["alto", "muito_alto"]:
            score -= 10
        
        return max(0, min(100, score))
    
    def __repr__(self):
        return f"<PerfilSaude(usuario_id={self.usuario_id}, imc={self.imc})>"