"""
Configuração do banco de dados e sessões
"""

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator, Optional
from contextlib import contextmanager
import redis
from redis import Redis
import logging

from .configuracoes import configuracoes

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Criar engine do banco de dados
engine = create_engine(
    str(configuracoes.url_base_dados),
    pool_size=configuracoes.pool_tamanho,
    max_overflow=configuracoes.pool_excesso,
    pool_pre_ping=True,
    echo=configuracoes.debug,
    echo_pool=configuracoes.debug
)

# Criar session factory
SessaoLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# Base para modelos
Base = declarative_base()


class GerenciadorSessoes:
    """Gerencia sessões do banco de dados"""
    
    def __init__(self):
        self._sessao_local = SessaoLocal
    
    def obter_sessao(self) -> Generator[Session, None, None]:
        """
        Obtém uma sessão do banco de dados.
        Uso recomendado em endpoints FastAPI com Depends.
        """
        sessao = self._sessao_local()
        try:
            yield sessao
        finally:
            sessao.close()
    
    @contextmanager
    def sessao_contexto(self):
        """
        Context manager para sessões do banco de dados.
        Útil para operações fora dos endpoints.
        """
        sessao = self._sessao_local()
        try:
            yield sessao
            sessao.commit()
        except Exception:
            sessao.rollback()
            raise
        finally:
            sessao.close()
    
    def criar_sessao(self) -> Session:
        """Cria uma nova sessão (gerenciar fechamento manualmente)"""
        return self._sessao_local()


# Instância global do gerenciador de sessões
gerenciador_sessoes = GerenciadorSessoes()


class CacheRedis:
    """Gerencia cache Redis"""
    
    def __init__(self):
        self.cliente = redis.Redis.from_url(
            str(configuracoes.url_redis),
            decode_responses=True,
            socket_timeout=5,
            socket_connect_timeout=5,
            retry_on_timeout=True
        )
    
    def ping(self) -> bool:
        """Testa conexão com Redis"""
        try:
            return self.cliente.ping()
        except redis.ConnectionError:
            logger.error("Falha na conexão com Redis")
            return False
    
    def obter(self, chave: str) -> Optional[str]:
        """Obtém valor do cache"""
        try:
            return self.cliente.get(chave)
        except redis.RedisError as erro:
            logger.warning(f"Erro ao obter do cache: {erro}")
            return None
    
    def definir(self, chave: str, valor: str, expiracao: Optional[int] = None) -> bool:
        """Define valor no cache"""
        try:
            if expiracao:
                self.cliente.setex(chave, expiracao, valor)
            else:
                self.cliente.set(chave, valor)
            return True
        except redis.RedisError as erro:
            logger.warning(f"Erro ao definir no cache: {erro}")
            return False
    
    def excluir(self, chave: str) -> bool:
        """Exclui valor do cache"""
        try:
            return bool(self.cliente.delete(chave))
        except redis.RedisError as erro:
            logger.warning(f"Erro ao excluir do cache: {erro}")
            return False
    
    def limpar_prefixo(self, prefixo: str) -> int:
        """Limpa todas as chaves com determinado prefixo"""
        try:
            chaves = self.cliente.keys(f"{prefixo}*")
            if chaves:
                return self.cliente.delete(*chaves)
            return 0
        except redis.RedisError as erro:
            logger.warning(f"Erro ao limpar cache por prefixo: {erro}")
            return 0


# Instância global do cache
cache_redis = CacheRedis()


def inicializar_base_dados():
    """Inicializa o banco de dados (cria tabelas se não existirem)"""
    logger.info("Inicializando banco de dados...")
    
    try:
        # Importar todos os modelos para que sejam registrados
        from ..modelos import (
            modelos_usuario,
            modelos_saude,
            modelos_ml,
            modelos_sistema
        )
        
        # Criar todas as tabelas
        Base.metadata.create_all(bind=engine)
        logger.info("Banco de dados inicializado com sucesso!")
        
        # Verificar conexão Redis
        if cache_redis.ping():
            logger.info("Cache Redis conectado com sucesso!")
        else:
            logger.warning("Cache Redis não disponível")
            
    except Exception as erro:
        logger.error(f"Erro ao inicializar banco de dados: {erro}")
        raise


def executar_migracao():
    """Executa migrações do banco de dados"""
    try:
        import alembic.config
        import alembic.command
        
        alembic_cfg = alembic.config.Config("alembic.ini")
        alembic.command.upgrade(alembic_cfg, "head")
        logger.info("Migrações executadas com sucesso!")
    except Exception as erro:
        logger.error(f"Erro ao executar migrações: {erro}")
        raise