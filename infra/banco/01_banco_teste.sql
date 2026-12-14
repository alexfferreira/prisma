-- Só para desenvolvimento: cria o banco "prisma_teste", usado exclusivamente pelo pytest.
-- Executar como superusuário, depois de 00_papeis.sql. Nunca rodar em homologação ou produção.
--   docker compose exec -T banco psql -U postgres < infra/banco/01_banco_teste.sql

CREATE DATABASE prisma_teste OWNER app_dono ENCODING 'UTF8';

\connect prisma_teste

REVOKE CREATE ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON DATABASE prisma_teste FROM PUBLIC;
GRANT CONNECT ON DATABASE prisma_teste TO app_rw, consulta_ro;

ALTER ROLE consulta_ro IN DATABASE prisma_teste SET default_transaction_read_only = on;
ALTER ROLE consulta_ro IN DATABASE prisma_teste SET statement_timeout = '30s';
ALTER ROLE consulta_ro IN DATABASE prisma_teste SET search_path = fonte;
ALTER ROLE app_rw      IN DATABASE prisma_teste SET search_path = app;
ALTER ROLE app_dono    IN DATABASE prisma_teste SET search_path = app;
