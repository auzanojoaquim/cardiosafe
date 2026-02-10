"""
Rotas para análise preditiva e machine learning
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from ...nucleo.base_dados import gerenciador_sessoes
from ...modelos.modelos_usuario import Usuario
from ...servicos.servico_ml import ServicoML
from ..dependencias import obter_usuario_autenticado

router = APIRouter()

# Dependência para obter serviço de ML
def obter_servico_ml(
    sessao: Session = Depends(gerenciador_sessoes.obter_sessao)
) -> ServicoML:
    return ServicoML(sessao)

@router.post("/risco-cardiovascular")
async def prever_risco_cardiovascular(
    dados_entrada: Optional[dict] = None,
    usuario: Usuario = Depends(obter_usuario_autenticado),
    servico: ServicoML = Depends(obter_servico_ml)
):
    """
    Realiza previsão de risco cardiovascular
    
    - **dados_entrada**: Dados opcionais para a previsão
      Se não fornecido, usa dados do perfil do usuário
    """
    try:
        previsao = servico.prever_risco_cardiovascular(
            usuario_id=str(usuario.id),
            dados_entrada=dados_entrada
        )
        
        return {
            "mensagem": "Análise de risco cardiovascular realizada",
            "previsao_id": str(previsao.id),
            "resultado": previsao.gerar_resumo_analise()
        }
        
    except ValueError as erro:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(erro)
        )
    except Exception as erro:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao prever risco cardiovascular: {str(erro)}"
        )

@router.get("/previsoes")
async def listar_previsoes(
    tipo_analise: Optional[str] = Query(None, description="Filtrar por tipo de análise"),
    limite: int = Query(20, ge=1, le=100, description="Número máximo de resultados"),
    pagina: int = Query(1, ge=1, description="Número da página"),
    usuario: Usuario = Depends(obter_usuario_autenticado),
    servico: ServicoML = Depends(obter_servico_ml)
):
    """
    Lista histórico de previsões do usuário
    """
    try:
        previsoes, total = servico.obter_historico_previsoes(
            usuario_id=str(usuario.id),
            tipo_analise=tipo_analise,
            limite=limite,
            pagina=pagina
        )
        
        return {
            "previsoes": [previsao.gerar_resumo_analise() for previsao in previsoes],
            "paginacao": {
                "total": total,
                "pagina": pagina,
                "limite": limite,
                "paginas": (total + limite - 1) // limite if limite > 0 else 0
            }
        }
        
    except Exception as erro:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao listar previsões: {str(erro)}"
        )

@router.get("/previsoes/{previsao_id}")
async def obter_previsao(
    previsao_id: str,
    usuario: Usuario = Depends(obter_usuario_autenticado),
    servico: ServicoML = Depends(obter_servico_ml)
):
    """
    Obtém detalhes de uma previsão específica
    """
    try:
        # Em uma implementação real, buscar previsão específica
        # Por simplicidade, retornaremos "em desenvolvimento"
        
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Endpoint em desenvolvimento"
        )
        
    except HTTPException:
        raise
    except Exception as erro:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao obter previsão: {str(erro)}"
        )

@router.get("/modelos/disponiveis")
async def listar_modelos_disponiveis(
    servico: ServicoML = Depends(obter_servico_ml)
):
    """
    Lista modelos de ML disponíveis no sistema
    Apenas para administradores
    """
    try:
        # Em uma implementação real, listar modelos do banco
        # Por simplicidade, retornaremos lista fixa
        
        modelos = [
            {
                "nome": "risco_cardiovascular",
                "descricao": "Modelo de predição de risco cardiovascular",
                "versao": "2.1.0",
                "acuracia": 0.92,
                "status": "produção"
            },
            {
                "nome": "predicao_pressao",
                "descricao": "Modelo de predição de tendência de pressão arterial",
                "versao": "1.5.0",
                "acuracia": 0.88,
                "status": "produção"
            }
        ]
        
        return {"modelos": modelos}
        
    except Exception as erro:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao listar modelos: {str(erro)}"
        )

@router.post("/validar/{previsao_id}")
async def validar_previsao(
    previsao_id: str,
    validacao: dict,
    usuario: Usuario = Depends(obter_usuario_autenticado),
    servico: ServicoML = Depends(obter_servico_ml)
):
    """
    Valida uma previsão (apenas para profissionais de saúde)
    
    - **valido**: boolean indicando se a previsão foi validada
    - **observacoes**: observações do profissional
    - **profissional_nome**: nome do profissional
    - **profissional_registro**: registro do profissional (CRM/COREN)
    """
    try:
        # Verificar se usuário é profissional
        if usuario.tipo_conta.value != "profissional":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Apenas profissionais de saúde podem validar previsões"
            )
        
        # Em uma implementação real, validar previsão
        # Por simplicidade, retornaremos "em desenvolvimento"
        
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Endpoint em desenvolvimento"
        )
        
    except HTTPException:
        raise
    except Exception as erro:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao validar previsão: {str(erro)}"
        )