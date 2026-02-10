# CardioSafe - Documentação da API

## Visão Geral

A API do CardioSafe fornece endpoints para gerenciamento completo de saúde cardiovascular. A API segue os princípios REST e retorna dados no formato JSON.

## Autenticação

A API usa autenticação baseada em JWT (JSON Web Tokens). Para autenticar:

1. **Login**: `POST /api/auth/login`
2. **Incluir token**: Adicione o header `Authorization: Bearer <token>` nas requisições

### Exemplo de Login

```bash
curl -X POST "https://api.cardiosafe.com/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "usuario@exemplo.com",
    "senha": "senha123"
  }'