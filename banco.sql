-- ============================================================
-- PetCare - banco de dados (Trabalho 2 - FastAPI)
-- Cria o banco do zero e insere os dados de exemplo.
-- Pode ser executado quantas vezes quiser: ele recria as tabelas.
--
--   mysql -u root -p < banco.sql
-- ============================================================

CREATE DATABASE IF NOT EXISTS petcare
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE petcare;

-- Apaga na ordem inversa das dependências (filhas antes das pais)
DROP TABLE IF EXISTS tokens;
DROP TABLE IF EXISTS pets;
DROP TABLE IF EXISTS usuarios;
DROP TABLE IF EXISTS tutores;

-- ------------------------------------------------------------
-- tutores: e-mail único; nome e telefone obrigatórios
-- ------------------------------------------------------------
CREATE TABLE tutores (
    id       INT UNSIGNED NOT NULL AUTO_INCREMENT,
    nome     VARCHAR(100) NOT NULL,
    telefone VARCHAR(20)  NOT NULL,
    email    VARCHAR(150) NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_tutores_email (email)
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- pets: tutor_id é chave estrangeira para tutores; raca pode ser nula.
-- ON DELETE RESTRICT: um tutor que ainda tem pets NÃO pode ser
-- excluído (o MySQL devolve o erro 1451, que a API traduz para 409).
-- ------------------------------------------------------------
CREATE TABLE pets (
    id              INT UNSIGNED NOT NULL AUTO_INCREMENT,
    nome            VARCHAR(60)  NOT NULL,
    especie         ENUM('cachorro', 'gato', 'ave', 'roedor', 'outro') NOT NULL,
    raca            VARCHAR(60)  NULL,
    data_nascimento DATE         NOT NULL,
    peso_kg         DECIMAL(5,2) NOT NULL,
    tutor_id        INT UNSIGNED NOT NULL,
    PRIMARY KEY (id),
    KEY idx_pets_tutor (tutor_id),
    KEY idx_pets_especie (especie),
    CONSTRAINT fk_pets_tutor FOREIGN KEY (tutor_id)
        REFERENCES tutores (id)
        ON DELETE RESTRICT
        ON UPDATE CASCADE,
    CONSTRAINT ck_pets_peso CHECK (peso_kg > 0 AND peso_kg <= 200)
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- usuarios (funcionários): e-mail único; só guarda o HASH da senha
-- ------------------------------------------------------------
CREATE TABLE usuarios (
    id         INT UNSIGNED NOT NULL AUTO_INCREMENT,
    nome       VARCHAR(100) NOT NULL,
    email      VARCHAR(150) NOT NULL,
    senha_hash VARCHAR(255) NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_usuarios_email (email)
) ENGINE=InnoDB;

-- ------------------------------------------------------------
-- tokens: token único; usuario_id é chave estrangeira para usuarios.
-- Se o usuário for apagado, os tokens dele vão junto (CASCADE).
-- ------------------------------------------------------------
CREATE TABLE tokens (
    id         INT UNSIGNED NOT NULL AUTO_INCREMENT,
    usuario_id INT UNSIGNED NOT NULL,
    token      CHAR(64)     NOT NULL,
    expira_em  DATETIME     NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_tokens_token (token),
    CONSTRAINT fk_tokens_usuario FOREIGN KEY (usuario_id)
        REFERENCES usuarios (id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

-- ============================================================
-- Dados de exemplo
-- ============================================================

INSERT INTO tutores (nome, telefone, email) VALUES
    ('Ana Beatriz Souza',  '(11) 98888-1111', 'ana.souza@email.com'),
    ('Carlos Eduardo Lima', '(11) 97777-2222', 'carlos.lima@email.com'),
    ('Mariana Oliveira',   '(21) 96666-3333', 'mariana.oliveira@email.com'),
    ('João Pedro Santos',  '(31) 95555-4444', 'joao.santos@email.com'),
    ('Fernanda Costa',     '(41) 94444-5555', 'fernanda.costa@email.com'),
    ('Ricardo Almeida',    '(51) 93333-6666', 'ricardo.almeida@email.com');

-- O tutor 6 (Ricardo) fica sem pets de propósito: serve para testar
-- a exclusão de tutor que PODE ser excluído (204).
INSERT INTO pets (nome, especie, raca, data_nascimento, peso_kg, tutor_id) VALUES
    ('Thor',     'cachorro', 'Golden Retriever', '2019-03-15', 32.50, 1),
    ('Mel',      'gato',     'Siamês',           '2021-07-02',  4.20, 1),
    ('Bidu',     'cachorro', 'Poodle',           '2018-11-20',  7.80, 2),
    ('Luna',     'gato',     NULL,               '2022-01-10',  3.90, 3),
    ('Pipoca',   'roedor',   'Hamster Sírio',    '2023-05-25',  0.15, 3),
    ('Rex',      'cachorro', 'Pastor Alemão',    '2017-09-05', 38.00, 4),
    ('Nina',     'gato',     'Persa',            '2020-12-12',  5.10, 4),
    ('Kiwi',     'ave',      'Calopsita',        '2022-08-30',  0.09, 5),
    ('Fred',     'outro',    'Coelho Mini Lop',  '2021-04-18',  1.60, 5),
    ('Madalena', 'cachorro', 'Shih Tzu',         '2020-06-01',  6.40, 2),
    ('Tom',      'gato',     'Vira-lata',        '2023-02-14',  4.70, 1),
    ('Zeca',     'ave',      NULL,               '2019-10-09',  0.35, 5);

-- Usuário de teste:  admin@petcare.com  /  petcare123
-- (o hash abaixo é bcrypt; a senha em texto puro NUNCA é gravada)
INSERT INTO usuarios (nome, email, senha_hash) VALUES
    ('Funcionário de Teste', 'admin@petcare.com',
     '$2b$12$ujulqmg.1hnraaKd0mXzFuGM6UuRv2tB/pWNNhB60QxxQmjHWgSX2');
