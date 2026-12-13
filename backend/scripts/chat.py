"""Chatbot no terminal.

  python scripts/chat.py                       conversa
  python scripts/chat.py "qual o prazo?"       uma pergunta
Opções: --trechos (mostra o que a busca achou), --so-busca (não chama o modelo).
"""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.chatbot import orientacoes  # noqa: E402
from app.chatbot.busca import buscar  # noqa: E402
from app.chatbot.gerador import GeradorOllama  # noqa: E402
from app.chatbot.responder import LIMIAR, responder  # noqa: E402
from app.database import SessionLocal  # noqa: E402


def atender(pergunta, args, gerador):
    inicio = time.time()
    with SessionLocal() as db:
        achados = buscar(db, pergunta, args.k)
        vigente = orientacoes.atual(db)
    if args.trechos or args.so_busca:
        for i, t in enumerate(achados, start=1):
            marca = " " if t.cobertura >= args.limiar else "x"
            print(f"  {marca} {i}. cob={t.cobertura:.2f} nota={t.nota:.3f} {t.documento}, p. {t.pagina}")
            print(f"       {' '.join(t.texto.split())[:150]}")
    if args.so_busca:
        return
    r = responder(pergunta, achados, gerador, args.limiar, vigente.instrucoes if vigente else "")
    print(f"\n{r.texto}\n")
    if not r.encaminhada:
        for i, t in enumerate(r.fontes, start=1):
            if f"[{i}]" in r.texto:
                print(f"  [{i}] {t.documento}, p. {t.pagina}\n      {t.url}")
    medidas = f"{time.time() - inicio:.1f}s"
    if r.geracao:
        medidas += f" · {r.geracao.tokens_entrada} tokens de entrada, {r.geracao.tokens_saida} de saída"
    print(f"  ({medidas})")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("pergunta", nargs="*")
    p.add_argument("--trechos", action="store_true")
    p.add_argument("--so-busca", action="store_true")
    p.add_argument("-k", type=int, default=6)
    p.add_argument("--limiar", type=float, default=LIMIAR)
    p.add_argument("--modelo")
    args = p.parse_args()
    gerador = GeradorOllama(args.modelo)
    if args.pergunta:
        return atender(" ".join(args.pergunta), args, gerador)
    print(f"Assistente PROPESQI ({gerador.modelo}). Cada pergunta é independente. Ctrl+D para sair.")
    while True:
        try:
            pergunta = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            return print()
        if pergunta:
            atender(pergunta, args, gerador)


if __name__ == "__main__":
    main()
