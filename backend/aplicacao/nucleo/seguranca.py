"""
Sistema de segurança completo
Autenticação, autorização, criptografia
"""

import bcrypt
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, Union
from jose import JWTError, jwt
from passlib.context import CryptContext
import secrets
import string

from .configuracoes import configuracoes


class GerenciadorSenhas:
    """Gerencia hashing e verificação de senhas"""
    
    def __init__(self):
        self.contexto = CryptContext(
            schemes=["bcrypt"],
            deprecated="auto",
            bcrypt__rounds=12
        )
    
    def criar_hash_senha(self, senha: str) -> str:
        """Cria hash seguro da senha"""
        return self.contexto.hash(senha)
    
    def verificar_senha(self, senha: str, hash_senha: str) -> bool:
        """Verifica se a senha corresponde ao hash"""
        return self.contexto.verify(senha, hash_senha)
    
    def gerar_senha_forte(self, comprimento: int = 12) -> str:
        """Gera senha forte aleatória"""
        caracteres = string.ascii_letters + string.digits + string.punctuation
        return ''.join(secrets.choice(caracteres) for _ in range(comprimento))


class GerenciadorTokens:
    """Gerencia criação e validação de tokens JWT"""
    
    def __init__(self):
        self.chave_secreta = configuracoes.chave_secreta
        self.algoritmo = configuracoes.algoritmo_jwt
    
    def criar_token_acesso(self, dados: Dict[str, Any]) -> str:
        """Cria token de acesso JWT"""
        expirar = datetime.utcnow() + configuracoes.tempo_expiracao_token_acesso
        dados_codificar = dados.copy()
        dados_codificar.update({
            "exp": expirar,
            "tipo": "acesso"
        })
        return jwt.encode(dados_codificar, self.chave_secreta, algorithm=self.algoritmo)
    
    def criar_token_atualizacao(self, dados: Dict[str, Any]) -> str:
        """Cria token de atualização JWT"""
        expirar = datetime.utcnow() + configuracoes.tempo_expiracao_token_atualizacao
        dados_codificar = dados.copy()
        dados_codificar.update({
            "exp": expirar,
            "tipo": "atualizacao"
        })
        return jwt.encode(dados_codificar, self.chave_secreta, algorithm=self.algoritmo)
    
    def decodificar_token(self, token: str) -> Dict[str, Any]:
        """Decodifica e valida token JWT"""
        try:
            payload = jwt.decode(
                token,
                self.chave_secreta,
                algorithms=[self.algoritmo]
            )
            return payload
        except JWTError as erro:
            raise ValueError(f"Token inválido: {erro}")
    
    def extrair_usuario_token(self, token: str) -> Dict[str, Any]:
        """Extrai informações do usuário do token"""
        payload = self.decodificar_token(token)
        
        if payload.get("tipo") != "acesso":
            raise ValueError("Tipo de token inválido")
        
        return {
            "id_usuario": payload.get("sub"),
            "email": payload.get("email"),
            "tipo_conta": payload.get("tipo_conta"),
            "permissoes": payload.get("permissoes", [])
        }


class ValidadorDadosEntrada:
    """Valida dados de entrada do sistema"""
    
    @staticmethod
    def validar_email(email: str) -> bool:
        """Valida formato de email"""
        import re
        padrao = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(padrao, email) is not None
    
    @staticmethod
    def validar_telefone(telefone: str) -> bool:
        """Valida formato de telefone brasileiro"""
        import re
        padrao = r'^\(?\d{2}\)?[\s-]?\d{4,5}[\s-]?\d{4}$'
        return re.match(padrao, telefone) is not None
    
    @staticmethod
    def validar_cpf(cpf: str) -> bool:
        """Valida CPF brasileiro"""
        import re
        
        # Remove caracteres não numéricos
        cpf = re.sub(r'[^0-9]', '', cpf)
        
        if len(cpf) != 11:
            return False
        
        # Verifica se todos os dígitos são iguais
        if cpf == cpf[0] * 11:
            return False
        
        # Valida primeiro dígito verificador
        soma = 0
        peso = 10
        for i in range(9):
            soma += int(cpf[i]) * peso
            peso -= 1
        
        resto = soma % 11
        digito1 = 0 if resto < 2 else 11 - resto
        
        if digito1 != int(cpf[9]):
            return False
        
        # Valida segundo dígito verificador
        soma = 0
        peso = 11
        for i in range(10):
            soma += int(cpf[i]) * peso
            peso -= 1
        
        resto = soma % 11
        digito2 = 0 if resto < 2 else 11 - resto
        
        return digito2 == int(cpf[10])
    
    @staticmethod
    def validar_data_nascimento(data: str) -> bool:
        """Valida data de nascimento"""
        from datetime import datetime
        
        try:
            data_nasc = datetime.strptime(data, "%Y-%m-%d")
            hoje = datetime.now()
            
            # Não pode ser data futura
            if data_nasc > hoje:
                return False
            
            # Idade mínima (0 anos) e máxima (150 anos)
            idade = hoje.year - data_nasc.year
            if idade < 0 or idade > 150:
                return False
            
            return True
        except ValueError:
            return False
    
    @staticmethod
    def validar_pressao_arterial(sistolica: int, diastolica: int) -> bool:
        """Valida valores de pressão arterial"""
        return (50 <= sistolica <= 300 and 
                30 <= diastolica <= 200 and 
                sistolica > diastolica)
    
    @staticmethod
    def validar_glicemia(valor: int) -> bool:
        """Valida valor de glicemia"""
        return 20 <= valor <= 500
    
    @staticmethod
    def validar_frequencia_cardiaca(valor: int) -> bool:
        """Valida frequência cardíaca"""
        return 30 <= valor <= 250


class CriptografiaDadosSensiveis:
    """Criptografa dados sensíveis para armazenamento"""
    
    def __init__(self):
        from cryptography.fernet import Fernet
        import base64
        import os
        
        # Gerar/recuperar chave de criptografia
        chave_ambiente = os.getenv("CHAVE_CRIPTOGRAFIA")
        if chave_ambiente:
            self.chave = base64.urlsafe_b64decode(chave_ambiente)
        else:
            self.chave = Fernet.generate_key()
        
        self.cifra = Fernet(self.chave)
    
    def criptografar(self, texto: str) -> str:
        """Criptografa texto sensível"""
        texto_bytes = texto.encode('utf-8')
        criptografado = self.cifra.encrypt(texto_bytes)
        return criptografado.decode('utf-8')
    
    def descriptografar(self, texto_criptografado: str) -> str:
        """Descriptografa texto criptografado"""
        texto_bytes = texto_criptografado.encode('utf-8')
        descriptografado = self.cifra.decrypt(texto_bytes)
        return descriptografado.decode('utf-8')


# Instâncias globais
gerenciador_senhas = GerenciadorSenhas()
gerenciador_tokens = GerenciadorTokens()
validador_dados = ValidadorDadosEntrada()
criptografia = CriptografiaDadosSensiveis()