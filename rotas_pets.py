"""Rotas de pets: CRUD completo, filtro por espécie e JOIN com o tutor."""

import pymysql
from fastapi import APIRouter, Depends, HTTPException, Response
from pymysql.connections import Connection

from banco import get_conexao, traduzir_erro_mysql
from modelos import Especie, NovoPet
from seguranca import exigir_token

router = APIRouter(prefix="/pets", tags=["Pets"])


def formatar_pet(pet: dict) -> dict:
    """O MySQL devolve DECIMAL como Decimal; na resposta JSON vira número."""
    pet["peso_kg"] = float(pet["peso_kg"])
    return pet


def buscar_pet(cursor, pet_id: int) -> dict:
    """Devolve o pet ou interrompe a requisição com 404."""
    cursor.execute(
        "SELECT id, nome, especie, raca, data_nascimento, peso_kg, tutor_id "
        "FROM pets WHERE id = %s",
        (pet_id,),
    )
    pet = cursor.fetchone()
    if pet is None:
        raise HTTPException(status_code=404, detail="Pet não encontrado")
    return formatar_pet(pet)


@router.get("")
def listar_pets(
    especie: Especie | None = None,  # espécie fora da lista -> 422 automático
    conexao: Connection = Depends(get_conexao),
):
    with conexao.cursor() as cursor:
        if especie is None:
            cursor.execute(
                "SELECT id, nome, especie, raca, data_nascimento, peso_kg, tutor_id "
                "FROM pets ORDER BY id"
            )
        else:
            cursor.execute(
                "SELECT id, nome, especie, raca, data_nascimento, peso_kg, tutor_id "
                "FROM pets WHERE especie = %s ORDER BY id",
                (especie,),
            )
        pets = [formatar_pet(p) for p in cursor.fetchall()]
    return {"total": len(pets), "pets": pets}


@router.get("/{pet_id}")
def obter_pet(pet_id: int, conexao: Connection = Depends(get_conexao)):
    # JOIN com tutores para trazer o nome do tutor junto com o pet
    with conexao.cursor() as cursor:
        cursor.execute(
            "SELECT p.id, p.nome, p.especie, p.raca, p.data_nascimento, "
            "p.peso_kg, p.tutor_id, t.nome AS tutor_nome "
            "FROM pets p JOIN tutores t ON t.id = p.tutor_id "
            "WHERE p.id = %s",
            (pet_id,),
        )
        pet = cursor.fetchone()
    if pet is None:
        raise HTTPException(status_code=404, detail="Pet não encontrado")
    return formatar_pet(pet)


@router.post("", status_code=201)
def cadastrar_pet(
    dados: NovoPet,
    token: str = Depends(exigir_token),
    conexao: Connection = Depends(get_conexao),
):
    with conexao.cursor() as cursor:
        try:
            cursor.execute(
                "INSERT INTO pets (nome, especie, raca, data_nascimento, peso_kg, tutor_id) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (
                    dados.nome,
                    dados.especie,
                    dados.raca,
                    dados.data_nascimento,
                    dados.peso_kg,
                    dados.tutor_id,
                ),
            )
            conexao.commit()
        except pymysql.err.IntegrityError as erro:
            raise traduzir_erro_mysql(erro)  # 1452 -> 422 (tutor inexistente)
        return buscar_pet(cursor, cursor.lastrowid)


@router.put("/{pet_id}")
def alterar_pet(
    pet_id: int,
    dados: NovoPet,
    token: str = Depends(exigir_token),
    conexao: Connection = Depends(get_conexao),
):
    with conexao.cursor() as cursor:
        buscar_pet(cursor, pet_id)  # 404 se não existe
        try:
            cursor.execute(
                "UPDATE pets SET nome = %s, especie = %s, raca = %s, "
                "data_nascimento = %s, peso_kg = %s, tutor_id = %s WHERE id = %s",
                (
                    dados.nome,
                    dados.especie,
                    dados.raca,
                    dados.data_nascimento,
                    dados.peso_kg,
                    dados.tutor_id,
                    pet_id,
                ),
            )
            conexao.commit()
        except pymysql.err.IntegrityError as erro:
            raise traduzir_erro_mysql(erro)  # 1452 -> 422 (tutor inexistente)
        return buscar_pet(cursor, pet_id)


@router.delete("/{pet_id}", status_code=204)
def excluir_pet(
    pet_id: int,
    token: str = Depends(exigir_token),
    conexao: Connection = Depends(get_conexao),
):
    with conexao.cursor() as cursor:
        buscar_pet(cursor, pet_id)  # 404 se não existe
        cursor.execute("DELETE FROM pets WHERE id = %s", (pet_id,))
        conexao.commit()
    return Response(status_code=204)
