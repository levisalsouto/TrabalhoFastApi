"""Conexão com o MySQL (PyMySQL, sem ORM) e tradução de erros do banco."""

import os

import pymysql
from fastapi import HTTPException
from pymysql.connections import Connection
from pymysql.cursors import DictCursor
from dotenv import load_dotenv

load_dotenv()

# Dados de conexão. Os valores abaixo são o padrão do MySQL instalado
# "do jeito que vem" (usuário root, sem senha). Se o seu MySQL tem senha,
# defina a variável de ambiente DB_PASSWORD (veja o README) ou troque aqui.
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "ceub123456")
DB_NAME = os.getenv("DB_NAME", "petcare")


def conectar() -> Connection:
    """Abre uma conexão nova com o banco `petcare`."""
    return pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        charset="utf8mb4",
        cursorclass=DictCursor,  # cada linha vem como dicionário
        connect_timeout=5,
    )


def get_conexao():
    """Dependência do FastAPI: abre a conexão no início da requisição e
    fecha no fim. Dentro de uma mesma requisição, todas as dependências e a
    própria rota recebem a MESMA conexão."""
    conexao = conectar()
    try:
        yield conexao
    finally:
        conexao.close()  # o que não foi com commit() é descartado


def traduzir_erro_mysql(erro: pymysql.err.IntegrityError) -> HTTPException:
    """Converte um erro de integridade do MySQL no erro HTTP correspondente.

    1062 = valor duplicado em coluna UNIQUE (e-mail repetido)      -> 409
    1452 = chave estrangeira inexistente (tutor_id não existe)     -> 422
    1451 = linha referenciada por outra (tutor ainda tem pets)     -> 409
    """
    codigo = erro.args[0]
    if codigo == 1062:
        return HTTPException(status_code=409, detail="E-mail já cadastrado")
    if codigo == 1452:
        return HTTPException(
            status_code=422, detail="Tutor inexistente: tutor_id não encontrado"
        )
    if codigo == 1451:
        return HTTPException(
            status_code=409,
            detail="Não é possível excluir: o tutor ainda possui pets cadastrados",
        )
    raise erro  # qualquer outro erro é um problema de verdade (vira 500)
