#!/bin/bash

# Script de deploy para CardioSafe
# Autor: Auzano Joaquim
# Versão: 1.0.0

set -e

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}🚀 Iniciando deploy do CardioSafe${NC}"

# Configurações
ENVIRONMENT=${1:-"producao"}
VERSION=${2:-"latest"}
DOCKER_REGISTRY="registry.cardiosafe.com"
NAMESPACE="cardiosafe"

# Função para log
log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1"
}

# Função para erro
error() {
    echo -e "${RED}[ERRO]${NC} $1"
    exit 1
}

# Função para aviso
warn() {
    echo -e "${YELLOW}[AVISO]${NC} $1"
}

# Verificar dependências
check_dependencies() {
    log "Verificando dependências..."
    
    command -v docker >/dev/null 2>&1 || error "Docker não encontrado"
    command -v kubectl >/dev/null 2>&1 || error "kubectl não encontrado"
    command -v helm >/dev/null 2>&1 || error "helm não encontrado"
    
    log "✓ Dependências verificadas"
}

# Verificar ambiente
check_environment() {
    log "Verificando ambiente: $ENVIRONMENT"
    
    case $ENVIRONMENT in
        "desenvolvimento")
            KUBE_CONTEXT="minikube"
            ;;
        "staging")
            KUBE_CONTEXT="staging-cluster"
            ;;
        "producao")
            KUBE_CONTEXT="production-cluster"
            ;;
        *)
            error "Ambiente inválido: $ENVIRONMENT"
            ;;
    esac
    
    kubectl config use-context $KUBE_CONTEXT || error "Falha ao usar contexto $KUBE_CONTEXT"
    
    log "✓ Ambiente configurado"
}

# Build das imagens Docker
build_images() {
    log "Construindo imagens Docker..."
    
    # Backend
    docker build -t $DOCKER_REGISTRY/cardiosafe-backend:$VERSION -f infraestrutura/docker/Dockerfile .
    
    # Frontend
    docker build -t $DOCKER_REGISTRY/cardiosafe-frontend:$VERSION -f frontend-web/Dockerfile frontend-web/
    
    log "✓ Imagens construídas"
}

# Push das imagens
push_images() {
    log "Enviando imagens para registry..."
    
    docker push $DOCKER_REGISTRY/cardiosafe-backend:$VERSION
    docker push $DOCKER_REGISTRY/cardiosafe-frontend:$VERSION
    
    log "✓ Imagens enviadas"
}

# Atualizar secrets
update_secrets() {
    log "Atualizando secrets..."
    
    # Carregar variáveis de ambiente
    if [ -f ".env.$ENVIRONMENT" ]; then
        source ".env.$ENVIRONMENT"
    fi
    
    # Criar/atualizar secrets
    kubectl create secret generic cardiosafe-secrets \
        --from-literal=database-url="$DATABASE_URL" \
        --from-literal=jwt-secret="$JWT_SECRET" \
        --from-literal=smtp-password="$SMTP_PASSWORD" \
        --dry-run=client -o yaml | \
        kubectl apply -f -
    
    log "✓ Secrets atualizadas"
}

# Aplicar configurações Kubernetes
apply_kubernetes() {
    log "Aplicando configurações Kubernetes..."
    
    # Namespace
    kubectl apply -f infraestrutura/kubernetes/namespace.yml
    
    # Configurações
    kubectl apply -f infraestrutura/kubernetes/configmap.yml
    
    # Secrets (já aplicado)
    
    # Deployments
    kubectl apply -f infraestrutura/kubernetes/deployment-backend.yml
    kubectl apply -f infraestrutura/kubernetes/deployment-frontend.yml
    kubectl apply -f infraestrutura/kubernetes/deployment-celery.yml
    
    # Services
    kubectl apply -f infraestrutura/kubernetes/service-backend.yml
    kubectl apply -f infraestrutura/kubernetes/service-frontend.yml
    
    # Ingress
    kubectl apply -f infraestrutura/kubernetes/ingress.yml
    
    # HPA
    kubectl apply -f infraestrutura/kubernetes/hpa.yml
    
    log "✓ Configurações Kubernetes aplicadas"
}

# Verificar status do deploy
check_deploy_status() {
    log "Verificando status do deploy..."
    
    local attempts=0
    local max_attempts=30
    
    while [ $attempts -lt $max_attempts ]; do
        local ready=$(kubectl get pods -n $NAMESPACE -l app=cardiosafe-backend -o jsonpath='{.items[*].status.conditions[?(@.type=="Ready")].status}')
        
        if [[ $ready == "True" ]]; then
            log "✓ Deploy concluído com sucesso"
            return 0
        fi
        
        attempts=$((attempts + 1))
        log "Aguardando pods ficarem prontos... ($attempts/$max_attempts)"
        sleep 10
    done
    
    error "Timeout aguardando deploy"
}

# Executar migrações do banco
run_migrations() {
    log "Executando migrações do banco de dados..."
    
    # Obter pod do backend
    local pod_name=$(kubectl get pods -n $NAMESPACE -l app=cardiosafe-backend -o jsonpath='{.items[0].metadata.name}')
    
    # Executar migrações
    kubectl exec -n $NAMESPACE $pod_name -- python -m alembic upgrade head
    
    log "✓ Migrações executadas"
}

# Executar testes
run_tests() {
    log "Executando testes pós-deploy..."
    
    # Teste de saúde
    local backend_url=$(kubectl get svc -n $NAMESPACE cardiosafe-backend -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
    
    if curl -f "http://$backend_url:8000/health" > /dev/null 2>&1; then
        log "✓ Teste de saúde passou"
    else
        warn "Teste de saúde falhou"
    fi
    
    log "✓ Testes concluídos"
}

# Rollback em caso de erro
rollback() {
    error "Erro durante deploy. Executando rollback..."
    
    # Reverter para versão anterior
    kubectl rollout undo deployment/cardiosafe-backend -n $NAMESPACE
    kubectl rollout undo deployment/cardiosafe-frontend -n $NAMESPACE
    
    log "Rollback concluído"
}

# Fluxo principal
main() {
    trap rollback ERR
    
    check_dependencies
    check_environment
    build_images
    push_images
    update_secrets
    apply_kubernetes
    check_deploy_status
    run_migrations
    run_tests
    
    log "🎉 Deploy do CardioSafe $VERSION concluído com sucesso!"
    log "🌐 URLs:"
    log "  - Frontend: https://app.cardiosafe.com"
    log "  - Backend API: https://api.cardiosafe.com"
    log "  - Monitoramento: https://grafana.cardiosafe.com"
}

# Executar
main "$@"