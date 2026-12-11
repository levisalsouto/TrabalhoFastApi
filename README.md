# PetCare API (Python / FastAPI) — Trabalho 2

API REST da clínica veterinária **PetCare** (tutores e pets), feita com **FastAPI + PyMySQL** (sem ORM), banco **MySQL** e autenticação por **token Bearer**. Qualquer pessoa consulta; só funcionários autenticados cadastram, alteram e excluem.

## Integrantes

- NOME COMPLETO DO ALUNO 1
- NOME COMPLETO DO ALUNO 2
- NOME COMPLETO DO ALUNO 3

## Como rodar

Pré-requisitos: Python 3.10 ou superior e MySQL (ou MariaDB) em execução.

**1. Criar o banco e os dados de exemplo**

```bash
mysql -u root -p < banco.sql
```

O script cria o banco `petcare` do zero (recria as tabelas se já existirem), com 6 tutores, 12 pets e 1 usuário.

**2. Criar o ambiente virtual e instalar as dependências**

```bash
python -m venv .venv

# Linux / macOS
source .venv/bin/activate
# Windows (PowerShell)
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

**3. Conferir a conexão com o MySQL**

Por padrão a API conecta em `127.0.0.1:3306` com usuário `root` e **sem senha**, banco `petcare`. Se o seu MySQL for diferente, defina as variáveis de ambiente antes de iniciar (ou edite o topo de `banco.py`):

| Variável      | Padrão      |
|---------------|-------------|
| `DB_HOST`     | `127.0.0.1` |
| `DB_PORT`     | `3306`      |
| `DB_USER`     | `root`      |
| `DB_PASSWORD` | *(vazia)*   |
| `DB_NAME`     | `petcare`   |

```bash
# Linux / macOS
export DB_PASSWORD="sua-senha"
# Windows (PowerShell)
$env:DB_PASSWORD = "sua-senha"
```

**4. Iniciar a API**

```bash
fastapi dev main.py
```

A API fica em <http://127.0.0.1:8000> e a documentação interativa em <http://127.0.0.1:8000/docs>. Se o banco estiver inacessível, as rotas respondem `503 Banco de dados indisponível`.

**5. Testar**

- Abra `requisicoes.http` no VS Code com a extensão **REST Client** e execute os blocos de cima para baixo ("Send Request"). O token do login e os ids criados são reaproveitados automaticamente; cada bloco indica o status esperado. Há uma requisição para cada rota, incluindo os casos de erro.
- Ou use `/docs`: faça `POST /login`, copie o token, clique em **Authorize** e cole-o uma vez.

## Usuário de teste

| E-mail              | Senha         |
|---------------------|---------------|
| `admin@petcare.com` | `petcare123`  |

No banco só existe o hash `bcrypt` da senha; ela nunca é gravada em texto puro nem aparece nas respostas.

## Rotas

| Método | Rota                       | Token | Sucesso        | Erros                     |
|--------|----------------------------|:-----:|----------------|---------------------------|
| POST   | `/login`                   | não   | 200 com token  | 401, 422                  |
| POST   | `/logout`                  | sim   | 204            | 401                       |
| GET    | `/tutores`                 | não   | 200 (total + lista) | —                    |
| GET    | `/tutores/{tutor_id}`      | não   | 200            | 404                       |
| GET    | `/tutores/{tutor_id}/pets` | não   | 200            | 404                       |
| POST   | `/tutores`                 | sim   | 201            | 401, 409, 422             |
| PUT    | `/tutores/{tutor_id}`      | sim   | 200            | 401, 404, 409, 422        |
| DELETE | `/tutores/{tutor_id}`      | sim   | 204            | 401, 404, 409             |
| GET    | `/pets` (`?especie=`)      | não   | 200            | 422 espécie inválida      |
| GET    | `/pets/{pet_id}`           | não   | 200 (com `tutor_nome`, via JOIN) | 404     |
| POST   | `/pets`                    | sim   | 201            | 401, 422                  |
| PUT    | `/pets/{pet_id}`           | sim   | 200            | 401, 404, 422             |
| DELETE | `/pets/{pet_id}`           | sim   | 204            | 401, 404                  |

As listas vêm no formato `{"total": N, "tutores": [...]}` e `{"total": N, "pets": [...]}`.

### Segurança com token

- `POST /login` confere a senha com `bcrypt.checkpw`, gera o token com `secrets.token_hex(32)` (64 caracteres), grava em `tokens` com validade de 2 horas e responde `{"token", "tipo": "Bearer", "expira_em"}`.
- As rotas protegidas recebem `Depends(exigir_token)` (em `seguranca.py`): sem cabeçalho `Authorization: Bearer ...` → `401 Token não informado`; token inexistente ou vencido → `401 Token inválido ou expirado`.
- `POST /logout` apaga o token; a partir daí ele dá `401`.
- E-mail inexistente e senha errada recebem exatamente a mesma resposta (`401 Credenciais inválidas`).
- Todo SQL usa `%s` com os valores passados separados em `cursor.execute(sql, valores)`; nenhum valor do cliente é colado no SQL.

### Regra escolhida para excluir tutores

**Um tutor que ainda tem pets não pode ser excluído**: a API responde `409`. Para excluí-lo, é preciso antes excluir ou transferir os pets (`PUT /pets/{id}` com outro `tutor_id`). A regra é garantida pelo próprio banco (chave estrangeira `pets.tutor_id` com `ON DELETE RESTRICT`); a API traduz o erro 1451 do MySQL para `409`. Escolhemos essa regra, em vez de apagar os pets em cascata, para que uma exclusão acidental de tutor nunca apague o histórico dos animais.

## Organização do código

```
main.py            cria o app e registra as rotas
banco.py           conexão PyMySQL e tradução dos erros 1062/1451/1452 do MySQL
modelos.py         modelos Pydantic (Login, NovoTutor, NovoPet)
seguranca.py       bcrypt e a dependência exigir_token
rotas_auth.py      /login e /logout
rotas_tutores.py   rotas de tutores
rotas_pets.py      rotas de pets
banco.sql          criação do banco + dados de exemplo
requisicoes.http   uma requisição por rota, com os casos de erro
```

## PHP × Python: comparação das duas versões

Na versão em PHP (Trabalho 1) tínhamos de escrever o roteador à mão: ler o método e o caminho da requisição, decidir qual função chamar, extrair os ids da URL, decodificar o JSON do corpo, validar cada campo com vários `if`, montar cada resposta com o código de status e responder 404 para rotas inexistentes. Em Python com FastAPI quase tudo isso passou a ser declarado em vez de programado: o decorador `@router.get("/{tutor_id}")` faz o papel do roteador e já converte `tutor_id` para `int`; o modelo Pydantic (`NovoTutor`, `NovoPet`) concentra as regras de validação em poucas linhas e devolve o `422` sozinho, assim como o `404` de rota inexistente e o `422` de corpo que não é JSON; e a verificação do token virou uma única função (`exigir_token`) reaproveitada com `Depends` em todas as rotas protegidas, em vez de uma chamada repetida no início de cada uma. Além disso, o FastAPI gera a documentação em `/docs`, com o botão **Authorize**, o que substituiu boa parte dos testes manuais. O que não mudou foi o trabalho com o banco: o SQL continua escrito por nós, com `%s` e valores separados, `commit()` depois de cada escrita e a tradução dos erros do MySQL (1062 → 409, 1452 → 422, 1451 → 409). O resultado é um código mais curto e mais fácil de ler, em que cada rota mostra só a regra de negócio; em contrapartida, o FastAPI esconde parte do que acontece (por exemplo, quando e por que o `422` é gerado), então foi preciso aprender como ele funciona por baixo para entender e ajustar as respostas de erro.
