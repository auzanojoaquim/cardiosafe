"""
Configurações do sistema CardioSafe
Todas as configurações em português
"""

import os
from pathlib import Path
from typing import List, Optional, Dict, Any
from pydantic_settings import BaseSettings
from pydantic import validator, PostgresDsn, RedisDsn, Field
from datetime import timedelta


class Configuracoes(BaseSettings):
    """Configurações principais da aplicação"""
    
    # ========== METADADOS ==========
    nome_aplicacao: str = "CardioSafe"
    versao_aplicacao: str = "1.0.0"
    ambiente: str = Field(default="desenvolvimento", env="AMBIENTE")
    debug: bool = Field(default=False, env="DEBUG")
    
    # ========== SERVIDOR ==========
    host: str = Field(default="0.0.0.0", env="HOST")
    porta: int = Field(default=8000, env="PORTA")
    workers: int = Field(default=4, env="WORKERS")
    
    # ========== SEGURANÇA ==========
    chave_secreta: str = Field(..., env="CHAVE_SECRETA")
    algoritmo_jwt: str = Field(default="HS256", env="ALGORITMO_JWT")
    
    # Tokens
    tempo_expiracao_token_acesso: timedelta = Field(
        default=timedelta(minutes=30),
        env="TEMPO_EXPIRACAO_TOKEN_ACESSO"
    )
    tempo_expiracao_token_atualizacao: timedelta = Field(
        default=timedelta(days=7),
        env="TEMPO_EXPIRACAO_TOKEN_ATUALIZACAO"
    )
    
    # CORS
    origens_permitidas_cors: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8080"],
        env="ORIGENS_PERMITIDAS_CORS"
    )
    
    # ========== BANCO DE DADOS ==========
    url_base_dados: PostgresDsn = Field(..., env="URL_BASE_DADOS")
    pool_tamanho: int = Field(default=20, env="POOL_TAMANHO")
    pool_excesso: int = Field(default=40, env="POOL_EXCESSO")
    
    # ========== REDIS ==========
    url_redis: RedisDsn = Field(..., env="URL_REDIS")
    tempo_vida_cache: int = Field(default=3600, env="TEMPO_VIDA_CACHE")
    
    # ========== CELERY ==========
    url_broker_celery: str = Field(..., env="URL_BROKER_CELERY")
    url_backend_celery: str = Field(..., env="URL_BACKEND_CELERY")
    
    # ========== EMAIL ==========
    host_smtp: str = Field(default="smtp.gmail.com", env="HOST_SMTP")
    porta_smtp: int = Field(default=587, env="PORTA_SMTP")
    usuario_smtp: str = Field(default="", env="USUARIO_SMTP")
    senha_smtp: str = Field(default="", env="SENHA_SMTP")
    email_remetente: str = Field(default="noreply@cardiosafe.com", env="EMAIL_REMETENTE")
    
    # ========== ARQUIVOS ==========
    tamanho_maximo_upload_mb: int = Field(default=10, env="TAMANHO_MAXIMO_UPLOAD_MB")
    extensoes_permitidas: List[str] = Field(
        default=[".jpg", ".jpeg", ".png", ".pdf", ".txt"],
        env="EXTENSOES_PERMITIDAS"
    )
    diretorio_uploads: Path = Field(default=Path("./uploads"), env="DIRETORIO_UPLOADS")
    
    # ========== APRENDIZADO DE MÁQUINA ==========
    diretorio_modelos_ml: Path = Field(
        default=Path("./modelos_ml/modelos_treinados"),
        env="DIRETORIO_MODELOS_ML"
    )
    acuracia_minima_modelos: float = Field(default=0.90, env="ACURACIA_MINIMA_MODELOS")
    intervalo_retreinamento_dias: int = Field(default=90, env="INTERVALO_RETREINAMENTO_DIAS")
    
    # ========== MONITORAMENTO ==========
    url_prometheus: str = Field(default="", env="URL_PROMETHEUS")
    url_grafana: str = Field(default="", env="URL_GRAFANA")
    log_nivel: str = Field(default="INFO", env="LOG_NIVEL")
    
    # ========== INTEGRAÇÕES ==========
    chave_api_google_maps: str = Field(default="", env="CHAVE_API_GOOGLE_MAPS")
    url_api_saude_governo: str = Field(default="", env="URL_API_SAUDE_GOVERNO")
    habilitar_telemedicina: bool = Field(default=False, env="HABILITAR_TELEMEDICINA")
    
    # ========== LIMITES ==========
    limite_medicoes_diarias: int = Field(default=100, env="LIMITE_MEDICOES_DIARIAS")
    limite_alertas_diarios: int = Field(default=50, env="LIMITE_ALERTAS_DIARIOS")
    limite_consultas_simultaneas: int = Field(default=1000, env="LIMITE_CONSULTAS_SIMULTANEAS")
    
    # ========== CONFIGURAÇÕES DE SAÚDE ==========
    limite_pressao_sistolica_alerta: int = Field(default=140, env="LIMITE_PRESTACAO_SISTOLICA_ALERTA")
    limite_pressao_diastolica_alerta: int = Field(default=90, env="LIMITE_PRESTACAO_DIASTOLICA_ALERTA")
    limite_glicemia_jejum_alerta: int = Field(default=126, env="LIMITE_GLICEMIA_JEJUM_ALERTA")
    limite_frequencia_cardiaca_alerta: int = Field(default=100, env="LIMITE_FREQUENCIA_CARDIACA_ALERTA")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
    
    @validator("ambiente")
    def validar_ambiente(cls, v):
        ambientes_validos = ["desenvolvimento", "testes", "producao"]
        if v not in ambientes_validos:
            raise ValueError(f"Ambiente deve ser um dos: {ambientes_validos}")
        return v
    
    @validator("diretorio_uploads", "diretorio_modelos_ml")
    def criar_diretorios_se_nao_existir(cls, v):
        v.mkdir(parents=True, exist_ok=True)
        return v
    
    @validator("extensoes_permitidas")
    def validar_extensoes(cls, v):
        for extensao in v:
            if not extensao.startswith("."):
                raise ValueError(f"Extensão deve começar com ponto: {extensao}")
        return v


# Instância global de configurações
configuracoes = Configuracoes()


class ConfiguracoesCache:
    """Configurações de cache otimizadas"""
    
    # Cache de usuários
    tempo_vida_cache_usuario = timedelta(minutes=15)
    tempo_vida_cache_perfil_saude = timedelta(minutes=30)
    
    # Cache de medições
    tempo_vida_cache_medicoes_recentes = timedelta(minutes=5)
    tempo_vida_cache_estatisticas = timedelta(hours=1)
    
    # Cache de modelos ML
    tempo_vida_cache_modelos = timedelta(hours=24)
    
    # Chaves de cache
    prefixo_chaves = "cardiosafe:"
    
    @classmethod
    def gerar_chave_cache(cls, tipo: str, identificador: str) -> str:
        """Gera chave de cache padronizada"""
        return f"{cls.prefixo_chaves}{tipo}:{identificador}"