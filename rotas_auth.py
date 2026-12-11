"""Rotas de autenticação: POST /login e POST /logout."""

import secrets

from fastapi import APIRouter, Depends, HTTPException, Response
from pymysql.connections import Connection

from banco import get_conexao
from modelos import Login
from seguranca import HASH_FALSO, exigir_token, senha_confere

router = APIRouter(tags=["Autenticação"])


@router.post("/login")
def login(dados: Login, conexao: Connection = Depends(get_conexao)):
    with conexao.cursor() as cursor:
        cursor.execute(
            "SELECT id, senha_hash FROM usuarios WHERE email = %s",
            (dados.email,),
        )
        usuario = cursor.fetchone()

        # Sempre confere um hash (o falso, se o e-mail não existe) e dá a
        # mesma resposta nos dois casos: não revela se foi e-mail ou senha.
        senha_hash = usuario["senha_hash"] if usuario else HASH_FALSO
        senha_ok = senha_confere(dados.senha, senha_hash)
        if usuario is None or not senha_ok:
            raise HTTPException(status_code=401, detail="Credenciais inválidas")

        # limpeza: apaga tokens já vencidos
        cursor.execute("DELETE FROM tokens WHERE expira_em <= NOW()")

        # token aleatório de 64 caracteres, válido por 2 horas
        token = secrets.token_hex(32)
        cursor.execute(
            "INSERT INTO tokens (usuario_id, token, expira_em) "
            "VALUES (%s, %s, DATE_ADD(NOW(), INTERVAL 2 HOUR))",
            (usuario["id"], token),
        )
        conexao.commit()

        cursor.execute("SELECT expira_em FROM tokens WHERE token = %s", (token,))
        expira_em = cursor.fetchone()["expira_em"]

    return {"token": token, "tipo": "Bearer", "expira_em": expira_em.isoformat(sep=" ")}


@router.post("/logout", status_code=204)
def logout(
    token: str = Depends(exigir_token),
    conexao: Connection = Depends(get_conexao),
):
    with conexao.cursor() as cursor:
        cursor.execute("DELETE FROM tokens WHERE token = %s", (token,))
        conexao.commit()
    return Response(status_code=204)
