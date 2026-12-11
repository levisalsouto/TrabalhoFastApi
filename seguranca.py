"""Autenticação por token: senha com bcrypt e a dependência `exigir_token`."""

import bcrypt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pymysql.connections import Connection

from banco import get_conexao

# auto_error=False: quando falta o cabeçalho, quem responde 401 (com a
# mensagem do trabalho) é a nossa função, não o FastAPI.
bearer = HTTPBearer(auto_error=False)

# Hash de uma senha qualquer, usado só quando o e-mail não existe, para que
# o login demore o mesmo tempo com e-mail certo ou errado (não deixa
# "adivinhar" quais e-mails são cadastrados pelo tempo de resposta).
HASH_FALSO = "$2b$12$ujulqmg.1hnraaKd0mXzFuGM6UuRv2tB/pWNNhB60QxxQmjHWgSX2"


def senha_confere(senha: str, senha_hash: str) -> bool:
    """Compara a senha digitada com o hash guardado (aceita $2y$ do PHP)."""
    try:
        return bcrypt.checkpw(senha.encode("utf-8"), senha_hash.encode("utf-8"))
    except ValueError:  # senha com mais de 72 bytes ou hash malformado
        return False


def exigir_token(
    credenciais: HTTPAuthorizationCredentials | None = Depends(bearer),
    conexao: Connection = Depends(get_conexao),
) -> str:
    """Dependência das rotas protegidas. Devolve o token se ele for válido;
    senão interrompe a requisição com 401."""
    if credenciais is None:
        raise HTTPException(status_code=401, detail="Token não informado")

    token = credenciais.credentials
    with conexao.cursor() as cursor:
        cursor.execute(
            "SELECT id FROM tokens WHERE token = %s AND expira_em > NOW()",
            (token,),
        )
        encontrado = cursor.fetchone()

    if encontrado is None:
        raise HTTPException(status_code=401, detail="Token inválido ou expirado")
    return token
