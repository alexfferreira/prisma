#!/bin/sh
# Roda automaticamente na primeira subida do Postgres de desenvolvimento (docker-compose).
set -e
psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" \
  -v senha_dono="'$PRISMA_SENHA_DONO'" \
  -v senha_rw="'$PRISMA_SENHA_RW'" \
  -v senha_consulta="'$PRISMA_SENHA_CONSULTA'" \
  -f /prisma/00_papeis.sql
# Banco separado para os testes automatizados.
psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -f /prisma/01_banco_teste.sql
