"""Baixa os PDFs listados em chatbot/docs/fontes.yaml para chatbot/docs/pdf/.

O ufpi.br não envia o certificado intermediário; se o download falhar na
validação TLS, aponte SSL_CERT_FILE para um pacote que o inclua.
"""
import ssl
import sys
import urllib.request
from pathlib import Path

import yaml

DOCS = Path(__file__).resolve().parents[2] / "chatbot" / "docs"


def main():
    fontes = yaml.safe_load((DOCS / "fontes.yaml").read_text(encoding="utf-8"))
    (DOCS / "pdf").mkdir(exist_ok=True)
    contexto = ssl.create_default_context()
    falhas = 0
    for doc in fontes["documentos"]:
        destino = DOCS / "pdf" / f"{doc['id']}.pdf"
        if destino.exists():
            continue
        try:
            with urllib.request.urlopen(doc["url"], context=contexto, timeout=90) as r:
                dados = r.read()
            if not dados.startswith(b"%PDF"):
                raise ValueError("a resposta não é um PDF")
            destino.write_bytes(dados)
            print(f"ok     {doc['id']} ({len(dados) // 1024} KB)")
        except Exception as erro:
            falhas += 1
            print(f"FALHA  {doc['id']}: {erro}")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
