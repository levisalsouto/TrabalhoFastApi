"""Modelos Pydantic: validam os corpos de login, tutores e pets."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

# Espécies aceitas. Também é usada no filtro  GET /pets?especie=
Especie = Literal["cachorro", "gato", "ave", "roedor", "outro"]


class Login(BaseModel):
    # Aqui o e-mail é um texto simples (não EmailStr) de propósito: quem
    # decide se o login vale é o banco, e a resposta para e-mail ou senha
    # errados precisa ser sempre a mesma (401).
    email: str = Field(min_length=1, max_length=150)
    senha: str = Field(min_length=1, max_length=128)


class NovoTutor(BaseModel):
    # remove espaços nas pontas, então "   " não passa como nome
    model_config = ConfigDict(str_strip_whitespace=True)

    nome: str = Field(min_length=2, max_length=100)
    telefone: str = Field(min_length=1, max_length=20)
    email: EmailStr = Field(max_length=150)


class NovoPet(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    nome: str = Field(min_length=2, max_length=60)
    especie: Especie
    raca: str | None = Field(default=None, max_length=60)  # pode ser nula
    data_nascimento: date
    peso_kg: float = Field(gt=0, le=200)
    tutor_id: int = Field(gt=0)

    @field_validator("raca")
    @classmethod
    def raca_vazia_vira_nula(cls, valor: str | None) -> str | None:
        return valor or None  # "" -> None

    @field_validator("data_nascimento")
    @classmethod
    def data_valida(cls, valor: date) -> date:
        if valor > date.today():
            raise ValueError("data_nascimento não pode ser uma data futura")
        if valor.year < 1900:  # evita datas absurdas que o MySQL recusaria
            raise ValueError("data_nascimento não pode ser anterior a 1900")
        return valor
