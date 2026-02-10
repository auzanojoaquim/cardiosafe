"""
Rotas para gerenciamento de medições de saúde
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, date
import uuid

from ...nucleo.base_dados import gerenciador_sessoes
from ...modelos.modelos_usuario import Usuario
from ...servicos.servico_medicoes import ServicoMedicoes
from ..dependencias import obter_usuario_autenticado

router = APIRouter()

# Dependência para obter serviço de medições
def obter_servico_medicoes(
    sessao: Session = Depends(gerenciador_sessoes.obter_sessao)
) -> ServicoMedicoes:
    return ServicoMedicoes(sessao)

@router.post("/", status_code=status.HTTP_201_CREATED)
async def criar_medicao(
    dados_medicao: dict,
    usuario: Usuario = Depends(obter_usuario_autenticado),
    servico: ServicoMedicoes = Depends(obter_servico_medicoes)
):
    """
    Registra uma nova medição de saúde
    
    - **tipo_medicao**: Tipo da medição (pressao_arterial, glicemia, etc.)
    - **pressao_sistolica**: Pressão sistólica (opcional)
    - **pressao_diastolica**: Pressão diastólica (opcional)
    - **glicemia_jejum_mg_dl**: Glicemia em jejum (opcional)
    - **frequencia_cardiaca_bpm**: Frequência cardíaca (opcional)
    - **saturacao_oxigenio_percentual**: Saturação de oxigênio (opcional)
    - **peso_kg**: Peso em kg (opcional)
    - **altura_cm**: Altura em cm (opcional)
    - **observacoes**: Observações adicionais (opcional)
    - **data_hora_medicao**: Data e hora da medição (opcional, padrão: agora)
    """
    try:
        medicao = servico.registrar_medicao(dados_medicao, str(usuario.id))
        
        return {
            "mensagem": "Medição registrada com sucesso",
            "medicao_id": str(medicao.id),
            "dados": medicao.to_dict()
        }
        
    except ValueError as erro:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(erro)
        )
    except Exception as erro:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao registrar medição: {str(erro)}"
        )

@router.get("/")
async def listar_medicoes(
    tipo_medicao: Optional[str] = Query(None, description="Filtrar por tipo de medição"),
    data_inicio: Optional[date] = Query(None, description="Data inicial (YYYY-MM-DD)"),
    data_fim: Optional[date] = Query(None, description="Data final (YYYY-MM-DD)"),
    limite: int = Query(100, ge=1, le=1000, description="Número máximo de resultados"),
    pagina: int = Query(1, ge=1, description="Número da página"),
    usuario: Usuario = Depends(obter_usuario_autenticado),
    servico: ServicoMedicoes = Depends(obter_servico_medicoes)
):
    """
    Lista medições do usuário com filtros
    """
    try:
        # Converter dates para datetimes
        data_inicio_dt = None
        data_fim_dt = None
        
        if data_inicio:
            data_inicio_dt = datetime.combine(data_inicio, datetime.min.time())
        
        if data_fim:
            data_fim_dt = datetime.combine(data_fim, datetime.max.time())
        
        medicoes, total = servico.obter_medicoes_usuario(
            usuario_id=str(usuario.id),
            tipo_medicao=tipo_medicao,
            data_inicio=data_inicio_dt,
            data_fim=data_fim_dt,
            limite=limite,
            pagina=pagina
        )
        
        return {
            "medicoes": [medicao.to_dict() for medicao in medicoes],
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
            detail=f"Erro ao listar medições: {str(erro)}"
        )

@router.get("/{medicao_id}")
async def obter_medicao(
    medicao_id: str,
    usuario: Usuario = Depends(obter_usuario_autenticado),
    servico: ServicoMedicoes = Depends(obter_servico_medicoes)
):
    """
    Obtém uma medição específica pelo ID
    """
    try:
        # Em uma implementação real, buscar medição específica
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
            detail=f"Erro ao obter medição: {str(erro)}"
        )

@router.get("/estatisticas/{periodo_dias}")
async def obter_estatisticas(
    periodo_dias: int = Query(30, ge=1, le=365, description="Período em dias para análise"),
    usuario: Usuario = Depends(obter_usuario_autenticado),
    servico: ServicoMedicoes = Depends(obter_servico_medicoes)
):
    """
    Obtém estatísticas das medições do usuário
    """
    try:
        estatisticas = servico.obter_estatisticas_usuario(
            usuario_id=str(usuario.id),
            periodo_dias=periodo_dias
        )
        
        return estatisticas
        
    except Exception as erro:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao obter estatísticas: {str(erro)}"
        )

@router.get("/ultima/{tipo_medicao}")
async def obter_ultima_medicao(
    tipo_medicao: str,
    usuario: Usuario = Depends(obter_usuario_autenticado),
    servico: ServicoMedicoes = Depends(obter_servico_medicoes)
):
    """
    Obtém a última medição de um tipo específico
    """
    try:
        medicao = servico.obter_ultima_medicao(
            usuario_id=str(usuario.id),
            tipo_medicao=tipo_medicao
        )
        
        if not medicao:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Nenhuma medição do tipo {tipo_medicao} encontrada"
            )
        
        return medicao.to_dict()
        
    except HTTPException:
        raise
    except Exception as erro:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao obter última medição: {str(erro)}"
        )

@router.get("/relatorio/diario/{data}")
async def gerar_relatorio_diario(
    data: date,
    usuario: Usuario = Depends(obter_usuario_autenticado),
    servico: ServicoMedicoes = Depends(obter_servico_medicoes)
):
    """
    Gera relatório diário de medições
    """
    try:
        relatorio = servico.gerar_relatorio_diario(
            usuario_id=str(usuario.id),
            data=data
        )
        
        return relatorio
        
    except Exception as erro:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao gerar relatório: {str(erro)}"
        )

@router.delete("/{medicao_id}")
async def excluir_medicao(
    medicao_id: str,
    usuario: Usuario = Depends(obter_usuario_autenticado),
    servico: ServicoMedicoes = Depends(obter_servico_medicoes)
):
    """
    Exclui uma medição específica
    """
    try:
        sucesso = servico.excluir_medicao(medicao_id, str(usuario.id))
        
        if not sucesso:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Medição não encontrada ou usuário não tem permissão"
            )
        
        return {"mensagem": "Medição excluída com sucesso"}
        
    except HTTPException:
        raise
    except Exception as erro:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao excluir medição: {str(erro)}"
        )