-- Marco 1: esquemas, privilégios e tabelas de usuário, grupo, sessão e auditoria.
-- Executada pelo papel app_dono.

CREATE SCHEMA app;
CREATE SCHEMA dados;
CREATE SCHEMA fonte;

-- app: dados do sistema. A API lê e grava; o papel de consulta não entra.
GRANT USAGE ON SCHEMA app TO app_rw;
ALTER DEFAULT PRIVILEGES IN SCHEMA app GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO app_rw;
ALTER DEFAULT PRIVILEGES IN SCHEMA app GRANT USAGE, SELECT ON SEQUENCES TO app_rw;

-- dados: tabelas importadas. Só a API e o trabalhador criam e leem.
GRANT USAGE, CREATE ON SCHEMA dados TO app_rw;

-- fonte: visões com a regra de linha. É o único lugar que o papel de consulta enxerga.
GRANT USAGE, CREATE ON SCHEMA fonte TO app_rw;
GRANT USAGE ON SCHEMA fonte TO consulta_ro;
ALTER DEFAULT PRIVILEGES FOR ROLE app_rw IN SCHEMA fonte GRANT SELECT ON TABLES TO consulta_ro;

CREATE TABLE app.migracao (
    versao      text PRIMARY KEY,
    aplicada_em timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE app.usuario (
    id                bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nome              text NOT NULL,
    email             text NOT NULL,
    senha_hash        text NOT NULL,
    perfil            text NOT NULL DEFAULT 'usuario' CHECK (perfil IN ('admin', 'usuario')),
    ativo             boolean NOT NULL DEFAULT true,
    atributos         jsonb NOT NULL DEFAULT '{}'::jsonb,
    deve_trocar_senha boolean NOT NULL DEFAULT true,
    tentativas_falhas integer NOT NULL DEFAULT 0,
    bloqueado_ate     timestamptz,
    criado_em         timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX usuario_email_uk ON app.usuario (lower(email));

CREATE TABLE app.grupo (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nome         text NOT NULL,
    acesso_total boolean NOT NULL DEFAULT false,
    criado_em    timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX grupo_nome_uk ON app.grupo (lower(nome));

CREATE TABLE app.usuario_grupo (
    usuario_id bigint NOT NULL REFERENCES app.usuario (id) ON DELETE CASCADE,
    grupo_id   bigint NOT NULL REFERENCES app.grupo (id) ON DELETE CASCADE,
    PRIMARY KEY (usuario_id, grupo_id)
);

CREATE TABLE app.sessao (
    token_hash text PRIMARY KEY,
    usuario_id bigint NOT NULL REFERENCES app.usuario (id) ON DELETE CASCADE,
    criada_em  timestamptz NOT NULL DEFAULT now(),
    ultimo_uso timestamptz NOT NULL DEFAULT now(),
    expira_em  timestamptz NOT NULL
);
CREATE INDEX sessao_usuario_ix ON app.sessao (usuario_id);

CREATE TABLE app.auditoria (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    em          timestamptz NOT NULL DEFAULT now(),
    usuario_id  bigint REFERENCES app.usuario (id) ON DELETE SET NULL,
    acao        text NOT NULL,
    objeto_tipo text,
    objeto_id   text,
    detalhe     jsonb NOT NULL DEFAULT '{}'::jsonb,
    ip          text
);
CREATE INDEX auditoria_em_ix ON app.auditoria (em DESC);

-- A trilha de auditoria só recebe inclusões.
REVOKE UPDATE, DELETE ON app.auditoria FROM app_rw;
