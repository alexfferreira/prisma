"""Comandos de manutenção:  python -m prisma_api.cli migrar | criar-admin | redefinir-senha"""
import argparse

from psycopg.errors import UniqueViolation

from . import auditoria
from .banco import conexao, fechar_pools
from .migrar import migrar
from .seguranca import gerar_hash, senha_provisoria


def criar_admin(nome: str, email: str) -> None:
    senha = senha_provisoria()
    try:
        with conexao() as con:
            con.execute("INSERT INTO app.usuario (nome, email, senha_hash, perfil) VALUES (%s, %s, %s, 'admin')",
                        (nome, email.lower(), gerar_hash(senha)))
    except UniqueViolation:
        raise SystemExit(f"Já existe um usuário com o e-mail {email}.") from None
    finally:
        fechar_pools()
    print(f"Administrador criado: {email}")
    print(f"Senha provisória (troca obrigatória no primeiro acesso): {senha}")


def redefinir_senha(email: str) -> None:
    """Recupera o acesso de um usuário sem passar pela tela: gera nova senha provisória e libera o bloqueio."""
    senha = senha_provisoria()
    try:
        with conexao() as con:
            usuario = con.execute(
                """UPDATE app.usuario SET senha_hash = %s, deve_trocar_senha = true, tentativas_falhas = 0, bloqueado_ate = NULL
                    WHERE lower(email) = lower(%s) RETURNING id""",
                (gerar_hash(senha), email),
            ).fetchone()
            if usuario is None:
                raise SystemExit(f"Não existe usuário com o e-mail {email}.")
            con.execute("DELETE FROM app.sessao WHERE usuario_id = %s", (usuario["id"],))
            auditoria.registrar(con, "senha_redefinida", objeto_tipo="usuario", objeto_id=usuario["id"],
                                detalhe={"origem": "terminal"})
    finally:
        fechar_pools()
    print(f"Senha redefinida para {email}")
    print(f"Senha provisória (troca obrigatória no próximo acesso): {senha}")


def principal() -> None:
    parser = argparse.ArgumentParser(prog="prisma_api.cli")
    comandos = parser.add_subparsers(dest="comando", required=True)
    comandos.add_parser("migrar", help="Aplica as migrações pendentes")
    admin = comandos.add_parser("criar-admin", help="Cria o primeiro administrador")
    admin.add_argument("--nome", required=True)
    admin.add_argument("--email", required=True)
    senha = comandos.add_parser("redefinir-senha", help="Gera uma senha provisória para um usuário")
    senha.add_argument("--email", required=True)
    args = parser.parse_args()
    if args.comando == "migrar":
        feitas = migrar()
        print("Migrações aplicadas: " + (", ".join(feitas) if feitas else "nenhuma pendente"))
    elif args.comando == "criar-admin":
        criar_admin(args.nome, args.email)
    else:
        redefinir_senha(args.email)


if __name__ == "__main__":
    principal()
