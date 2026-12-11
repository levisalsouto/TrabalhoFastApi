"""API da clínica veterinária PetCare (Trabalho 2 - FastAPI + PyMySQL).

Rodar com:  fastapi dev main.py
Documentação interativa: http://127.0.0.1:8000/docs
"""

import pymysql
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

import rotas_auth
import rotas_pets
import rotas_tutores

app = FastAPI(
    title="PetCare API",
    description=(
        "API da clínica veterinária PetCare: tutores e pets. "
        "Qualquer pessoa consulta; só funcionários autenticados cadastram, "
        "alteram e excluem. Faça login em **POST /login**, copie o token e "
        "cole no botão **Authorize**."
    ),
    version="2.0.0",
)

app.include_router(rotas_auth.router)
app.include_router(rotas_tutores.router)
app.include_router(rotas_pets.router)


@app.exception_handler(pymysql.err.OperationalError)
def banco_indisponivel(request: Request, erro: pymysql.err.OperationalError):
    """MySQL desligado, senha errada, banco inexistente..."""
    return JSONResponse(
        status_code=503,
        content={"detail": "Banco de dados indisponível. Verifique a conexão."},
    )
