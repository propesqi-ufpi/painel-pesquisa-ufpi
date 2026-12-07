"""Gerencia as contas do painel direto no banco apontado por DATABASE_URL.

Uso (de dentro de backend/):
    python scripts/usuarios.py listar
    python scripts/usuarios.py criar <usuario>      # pede a senha duas vezes
    python scripts/usuarios.py remover <usuario>

Serve para criar a primeira conta sem depender do admin da variável de
ambiente e para apagar contas abertas enquanto o autocadastro existia.
"""
import getpass
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.auth import gerar_hash  # noqa: E402
from app.database import SessionLocal  # noqa: E402
from app.models import Usuario  # noqa: E402


def listar(db):
    usuarios = db.query(Usuario).order_by(Usuario.username).all()
    for u in usuarios:
        print(u.username)
    print(f"{len(usuarios)} conta(s)")


def criar(db, username):
    username = username.strip()
    if len(username) < 3:
        sys.exit("Usuário deve ter pelo menos 3 caracteres")
    if db.query(Usuario).filter(Usuario.username == username).first():
        sys.exit(f"{username} já existe")
    senha = getpass.getpass("Senha: ")
    if len(senha) < 6:
        sys.exit("Senha deve ter pelo menos 6 caracteres")
    if getpass.getpass("Repita a senha: ") != senha:
        sys.exit("As senhas não coincidem")
    db.add(Usuario(username=username, senha_hash=gerar_hash(senha)))
    db.commit()
    print(f"{username} criado")


def remover(db, username):
    usuario = db.query(Usuario).filter(Usuario.username == username).first()
    if not usuario:
        sys.exit(f"{username} não existe")
    db.delete(usuario)
    db.commit()
    print(f"{username} removido")


def main(argv):
    comandos = {"listar": (listar, 0), "criar": (criar, 1), "remover": (remover, 1)}
    if not argv or argv[0] not in comandos or len(argv) - 1 != comandos[argv[0]][1]:
        sys.exit(__doc__)
    funcao, _ = comandos[argv[0]]
    db = SessionLocal()
    try:
        funcao(db, *argv[1:])
    finally:
        db.close()


if __name__ == "__main__":
    main(sys.argv[1:])
