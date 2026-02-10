# Dockerfile para CardioSafe Plus Backend
FROM python:3.11-slim

# Variáveis de ambiente
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Diretório de trabalho
WORKDIR /app

# Instalar dependências do sistema
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    postgresql-client \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Instalar dependências Python
COPY backend/requirements.txt .
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# Copiar código da aplicação
COPY backend/aplicacao ./aplicacao
COPY backend/aprendizado-maquina ./aprendizado-maquina

# Criar diretórios necessários
RUN mkdir -p /app/uploads /app/modelos_ml /app/logs

# Variáveis de ambiente padrão
ENV UPLOAD_DIR=/app/uploads \
    MODEL_DIR=/app/modelos_ml \
    LOG_DIR=/app/logs

# Expor porta
EXPOSE 8000

# Comando de inicialização
CMD ["uvicorn", "aplicacao.api.main:app", "--host", "0.0.0.0", "--port", "8000"]