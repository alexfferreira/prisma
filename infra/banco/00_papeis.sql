-- Executar UMA vez, como superusuário, no servidor Postgres (homologação e produção).
--   psql -U postgres -v senha_dono="'...'" -v senha_rw="'...'" -v senha_consulta="'...'" -f 00_papeis.sql
-- Cria os três papéis e o banco "prisma". As tabelas vêm depois, pelas migrações.

CREATE ROLE app_dono    LOGIN PASSWORD :senha_dono;
CREATE ROLE app_rw      LOGIN PASSWORD :senha_rw;
CREATE ROLE consulta_ro LOGIN PASSWORD :senha_consulta;

-- app_dono precisa ser membro de app_rw para definir privilégios padrão dos objetos que app_rw criar.
GRANT app_rw TO app_dono;

CREATE DATABASE prisma OWNER app_dono ENCODING 'UTF8';

\connect prisma

-- Ninguém cria objetos no esquema public.
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON DATABASE prisma FROM PUBLIC;
GRANT CONNECT ON DATABASE prisma TO app_rw, consulta_ro;

-- O papel de consulta é somente leitura e tem limite de tempo por comando.
ALTER ROLE consulta_ro IN DATABASE prisma SET default_transaction_read_only = on;
ALTER ROLE consulta_ro IN DATABASE prisma SET statement_timeout = '30s';
ALTER ROLE consulta_ro IN DATABASE prisma SET search_path = fonte;
ALTER ROLE app_rw      IN DATABASE prisma SET search_path = app;
ALTER ROLE app_dono    IN DATABASE prisma SET search_path = app;
