# Prisma

Relatórios e dashboards self-service, com acesso por linha. Uso interno.

Este repositório está no **marco 1 (Base)**: login, política de senha, usuários, grupos, auditoria,
menu e tema. A especificação completa e as telas ficam nos documentos do projeto.

## Estrutura

| Pasta | Conteúdo |
| --- | --- |
| `api/` | API em Python (FastAPI + psycopg). Migrações em `api/prisma_api/migracoes/`. |
| `web/` | Frontend em SvelteKit, gerado como arquivos estáticos e servido pelo nginx. |
| `infra/banco/` | Script que cria os três papéis de banco e o banco `prisma`. |

## Banco de dados

Três papéis, criados uma única vez por `infra/banco/00_papeis.sql`:

| Papel | Usado por | Pode |
| --- | --- | --- |
| `app_dono` | Migrações | Criar e alterar objetos |
| `app_rw` | API | Ler e gravar o esquema `app`; criar tabelas em `dados` e visões em `fonte` |
| `consulta_ro` | Consultas de dados (a partir do marco 3) | Somente `SELECT` nas visões do esquema `fonte` |

## Desenvolvimento (WSL)

Pré-requisitos: Docker, Python 3.11 ou mais novo e Node 22.

```bash
cp .env.exemplo .env              # ajuste as senhas
docker compose up -d banco        # Postgres 14 em localhost:5433, já com os papéis

cd api
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
python -m prisma_api.cli migrar
python -m prisma_api.cli criar-admin --nome "Seu Nome" --email voce@empresa.com.br
uvicorn prisma_api.main:app --reload --port 8000

# em outro terminal
cd web
npm install
npm run dev                       # http://localhost:5173, com /api encaminhado para a porta 8000
```

O comando `criar-admin` mostra uma senha provisória. No primeiro acesso o sistema pede a troca.

## Testes

Os testes da API usam um banco exclusivo, `prisma_teste`, no mesmo Postgres. Eles leem as conexões
do `.env`, trocam só o nome do banco e se recusam a rodar em um banco que não termine em `_teste`.
O banco de desenvolvimento nunca é tocado.

```bash
cd api && pytest
cd web && npm run check && npm run build
```

O `docker compose` cria o `prisma_teste` na primeira subida do banco. Se o seu volume é anterior a
essa mudança, crie-o uma vez:

```bash
docker compose exec -T banco psql -U postgres < infra/banco/01_banco_teste.sql
```

## Recuperar o acesso de um usuário

```bash
cd api && python -m prisma_api.cli redefinir-senha --email voce@empresa.com.br
```

Gera uma senha provisória, libera o bloqueio por tentativas e encerra as sessões abertas.

## Homologação e produção

1. No servidor Postgres, como superusuário, rode `infra/banco/00_papeis.sql` uma vez (as senhas vão
   por parâmetro; veja o cabeçalho do arquivo).
2. No servidor Docker, crie o `.env` com as três URLs apontando para o servidor Postgres,
   `PRISMA_COOKIE_SEGURO=true` (exige HTTPS) e a porta em `PRISMA_PORTA`.
3. `docker compose up -d --build api web`. A API aplica as migrações pendentes ao subir.
4. `docker compose exec api python -m prisma_api.cli criar-admin --nome "..." --email ...`

## Regras de segurança já aplicadas

- Senha com Argon2, mínimo de 8 caracteres, troca obrigatória no primeiro acesso.
- Bloqueio de 15 minutos após 5 tentativas erradas.
- Sessão em cookie `httpOnly`, com expiração por inatividade (8 horas por padrão).
- A auditoria só aceita inclusões: o papel da API não altera nem apaga registros.
- O papel `consulta_ro` não lê o esquema `app` nem as tabelas de `dados`.
