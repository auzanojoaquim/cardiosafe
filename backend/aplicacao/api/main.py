"""
API principal do CardioSafe usando FastAPI
"""

from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
import logging
from typing import List, Optional
import time

from ..nucleo.configuracoes import configuracoes
from ..nucleo.base_dados import gerenciador_sessoes, inicializar_base_dados
from ..nucleo.seguranca import gerenciador_tokens, validador_dados
from ..modelos.modelos_usuario import Usuario
from .rotas import (
    rota_autenticacao,
    rota_usuarios,
    rota_medicoes,
    rota_alertas,
    rota_ml,
    rota_recomendacoes,
    rota_consultas,
    rota_relatorios
)

# Configurar logging
logging.basicConfig(
    level=getattr(logging, configuracoes.log_nivel),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Criar aplicação FastAPI
app = FastAPI(
    title=configuracoes.nome_aplicacao,
    version=configuracoes.versao_aplicacao,
    description="Sistema completo de saúde cardiovascular",
    docs_url="/docs" if configuracoes.debug else None,
    redoc_url="/redoc" if configuracoes.debug else None,
    openapi_url="/openapi.json" if configuracoes.debug else None
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=configuracoes.origens_permitidas_cors,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Middleware de logging
@app.middleware("http")
async def log_requisicoes(request: Request, call_next):
    start_time = time.time()
    
    response = await call_next(request)
    
    process_time = time.time() - start_time
    
    logger.info(
        f"{request.method} {request.url.path} - "
        f"Status: {response.status_code} - "
        f"Tempo: {process_time:.3f}s"
    )
    
    # Adicionar tempo de processamento ao header
    response.headers["X-Process-Time"] = str(process_time)
    
    return response

# Dependência para obter sessão do banco de dados
def obter_sessao():
    sessao = gerenciador_sessoes.criar_sessao()
    try:
        yield sessao
    finally:
        sessao.close()

# Dependência para autenticação
async def obter_usuario_autenticado(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    sessao: Session = Depends(obter_sessao)
) -> Usuario:
    """Valida token JWT e retorna usuário autenticado"""
    try:
        token = credentials.credentials
        dados_usuario = gerenciador_tokens.extrair_usuario_token(token)
        
        usuario = sessao.query(Usuario).get(dados_usuario["id_usuario"])
        if not usuario or not usuario.ativo:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Usuário não encontrado ou inativo"
            )
        
        # Atualizar última atividade
        usuario.atualizar_ultima_atividade()
        sessao.commit()
        
        return usuario
        
    except ValueError as erro:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token inválido: {str(erro)}"
        )
    except Exception as erro:
        logger.error(f"Erro na autenticação: {erro}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Erro na autenticação"
        )

# Registrar rotas
app.include_router(
    rota_autenticacao.router,
    prefix="/api/auth",
    tags=["Autenticação"]
)

app.include_router(
    rota_usuarios.router,
    prefix="/api/usuarios",
    tags=["Usuários"],
    dependencies=[Depends(obter_usuario_autenticado)]
)

app.include_router(
    rota_medicoes.router,
    prefix="/api/medicoes",
    tags=["Medições"],
    dependencies=[Depends(obter_usuario_autenticado)]
)

app.include_router(
    rota_alertas.router,
    prefix="/api/alertas",
    tags=["Alertas"],
    dependencies=[Depends(obter_usuario_autenticado)]
)

app.include_router(
    rota_ml.router,
    prefix="/api/ml",
    tags=["Machine Learning"],
    dependencies=[Depends(obter_usuario_autenticado)]
)

app.include_router(
    rota_recomendacoes.router,
    prefix="/api/recomendacoes",
    tags=["Recomendações"],
    dependencies=[Depends(obter_usuario_autenticado)]
)

app.include_router(
    rota_consultas.router,
    prefix="/api/consultas",
    tags=["Consultas"],
    dependencies=[Depends(obter_usuario_autenticado)]
)

app.include_router(
    rota_relatorios.router,
    prefix="/api/relatorios",
    tags=["Relatórios"],
    dependencies=[Depends(obter_usuario_autenticado)]
)

# Rotas de saúde do sistema
@app.get("/health", tags=["Sistema"])
async def health_check(sessao: Session = Depends(obter_sessao)):
    """Endpoint de saúde do sistema"""
    try:
        # Verificar banco de dados
        sessao.execute("SELECT 1")
        
        return {
            "status": "healthy",
            "nome": configuracoes.nome_aplicacao,
            "versao": configuracoes.versao_aplicacao,
            "ambiente": configuracoes.ambiente,
            "timestamp": time.time()
        }
    except Exception as erro:
        logger.error(f"Health check falhou: {erro}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Serviço indisponível"
        )

@app.get("/", tags=["Sistema"])
async def root():
    """Endpoint raiz"""
    return {
        "mensagem": f"Bem-vindo ao {configuracoes.nome_aplicacao}",
        "versao": configuracoes.versao_aplicacao,
        "documentacao": "/docs" if configuracoes.debug else None
    }

# Handler de erros global
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "erro": exc.detail,
            "caminho": request.url.path,
            "metodo": request.method
        }
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Erro não tratado: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "erro": "Erro interno do servidor",
            "caminho": request.url.path,
            "metodo": request.method
        }
    )

# Eventos da aplicação
@app.on_event("startup")
async def startup_event():
    """Executado ao iniciar a aplicação"""
    logger.info(f"Iniciando {configuracoes.nome_aplicacao} v{configuracoes.versao_aplicacao}")
    logger.info(f"Ambiente: {configuracoes.ambiente}")
    logger.info(f"Debug: {configuracoes.debug}")
    
    # Inicializar banco de dados
    try:
        inicializar_base_dados()
        logger.info("Banco de dados inicializado")
    except Exception as erro:
        logger.error(f"Erro ao inicializar banco de dados: {erro}")
        raise
    
    # Verificar diretórios necessários
    configuracoes.diretorio_uploads.mkdir(parents=True, exist_ok=True)
    configuracoes.diretorio_modelos_ml.mkdir(parents=True, exist_ok=True)
    
    logger.info("Aplicação iniciada com sucesso!")

@app.on_event("shutdown")
async def shutdown_event():
    """Executado ao encerrar a aplicação"""
    logger.info("Encerrando aplicação...")

# Execução principal
if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host=configuracoes.host,
        port=configuracoes.porta,
        reload=configuracoes.debug,
        workers=configuracoes.workers if not configuracoes.debug else 1
    )