"""Rotas de tutores: CRUD completo + lista de pets do tutor."""

import pymysql
from fastapi import APIRouter, Depends, HTTPException, Response
from pymysql.connections import Connection

from banco import get_conexao, traduzir_erro_mysql
from modelos import NovoTutor
from rotas_pets import formatar_pet
from seguranca import exigir_token

router = APIRouter(prefix="/tutores", tags=["Tutores"])


def buscar_tutor(cursor, tutor_id: int) -> dict:
    """Devolve o tutor ou interrompe a requisição com 404."""
    cursor.execute(
        "SELECT id, nome, telefone, email FROM tutores WHERE id = %s", (tutor_id,)
    )
    tutor = cursor.fetchone()
    if tutor is None:
        raise HTTPException(status_code=404, detail="Tutor não encontrado")
    return tutor


@router.get("")
def listar_tutores(conexao: Connection = Depends(get_conexao)):
    with conexao.cursor() as cursor:
        cursor.execute("SELECT id, nome, telefone, email FROM tutores ORDER BY id")
        tutores = cursor.fetchall()
    return {"total": len(tutores), "tutores": tutores}


@router.get("/{tutor_id}")
def obter_tutor(tutor_id: int, conexao: Connection = Depends(get_conexao)):
    with conexao.cursor() as cursor:
        return buscar_tutor(cursor, tutor_id)


@router.get("/{tutor_id}/pets")
def listar_pets_do_tutor(tutor_id: int, conexao: Connection = Depends(get_conexao)):
    with conexao.cursor() as cursor:
        buscar_tutor(cursor, tutor_id)  # 404 se o tutor não existe
        cursor.execute(
            "SELECT id, nome, especie, raca, data_nascimento, peso_kg, tutor_id "
            "FROM pets WHERE tutor_id = %s ORDER BY id",
            (tutor_id,),
        )
        pets = [formatar_pet(p) for p in cursor.fetchall()]
    return {"tutor_id": tutor_id, "total": len(pets), "pets": pets}


@router.post("", status_code=201)
def cadastrar_tutor(
    dados: NovoTutor,
    token: str = Depends(exigir_token),
    conexao: Connection = Depends(get_conexao),
):
    with conexao.cursor() as cursor:
        try:
            cursor.execute(
                "INSERT INTO tutores (nome, telefone, email) VALUES (%s, %s, %s)",
                (dados.nome, dados.telefone, dados.email),
            )
            conexao.commit()
        except pymysql.err.IntegrityError as erro:
            raise traduzir_erro_mysql(erro)  # 1062 -> 409
        return buscar_tutor(cursor, cursor.lastrowid)


@router.put("/{tutor_id}")
def alterar_tutor(
    tutor_id: int,
    dados: NovoTutor,
    token: str = Depends(exigir_token),
    conexao: Connection = Depends(get_conexao),
):
    with conexao.cursor() as cursor:
        buscar_tutor(cursor, tutor_id)  # 404 se não existe
        try:
            cursor.execute(
                "UPDATE tutores SET nome = %s, telefone = %s, email = %s WHERE id = %s",
                (dados.nome, dados.telefone, dados.email, tutor_id),
            )
            conexao.commit()
        except pymysql.err.IntegrityError as erro:
            raise traduzir_erro_mysql(erro)  # 1062 -> 409
        return buscar_tutor(cursor, tutor_id)


@router.delete("/{tutor_id}", status_code=204)
def excluir_tutor(
    tutor_id: int,
    token: str = Depends(exigir_token),
    conexao: Connection = Depends(get_conexao),
):
    # Regra: tutor que ainda tem pets NÃO pode ser excluído (409).
    # Quem garante é a chave estrangeira com ON DELETE RESTRICT no banco.sql.
    with conexao.cursor() as cursor:
        buscar_tutor(cursor, tutor_id)  # 404 se não existe
        try:
            cursor.execute("DELETE FROM tutores WHERE id = %s", (tutor_id,))
            conexao.commit()
        except pymysql.err.IntegrityError as erro:
            raise traduzir_erro_mysql(erro)  # 1451 -> 409
    return Response(status_code=204)
