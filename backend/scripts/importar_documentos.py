"""Registra na biblioteca os PDFs que já estão no armazenamento.

Os metadados vêm de chatbot/docs/fontes.yaml, casando o conteúdo do arquivo com o
PDF baixado do site (scripts/baixar_docs.py). Pode rodar várias vezes.
"""
import sys
from datetime import date
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import models  # noqa: E402
from app.chatbot import biblioteca  # noqa: E402
from app.chatbot.armazenamento import get_armazenamento  # noqa: E402
from app.database import SessionLocal  # noqa: E402

DOCS = Path(__file__).resolve().parents[2] / "chatbot" / "docs"


def conhecidos() -> dict:
    """sha256 do PDF oficial -> metadados."""
    fontes = yaml.safe_load((DOCS / "fontes.yaml").read_text(encoding="utf-8"))
    saida = {}
    for doc in fontes["documentos"]:
        pdf, ocr = DOCS / "pdf" / f"{doc['id']}.pdf", DOCS / "ocr" / f"{doc['id']}.txt"
        if pdf.exists():
            programa = next((p for p in ("pibic-em", "pibiti", "pibic") if f"-{p}-" in doc["id"]), None)
            data = doc["data"]
            saida[biblioteca.descrever_arquivo(pdf.read_bytes())["sha256"]] = {
                "titulo": doc["titulo"], "tipo": doc["tipo"], "programa": programa,
                "data_publicacao": date.fromisoformat(data) if isinstance(data, str) else data,
                "url_oficial": doc["url"],
                "texto_revisado": ocr.read_text(encoding="utf-8") if ocr.exists() else None,
            }
    return saida


def main():
    armazenamento, metadados = get_armazenamento(), conhecidos()
    with SessionLocal() as db, db.begin():
        for pdf in sorted(armazenamento.raiz.glob("*.pdf")):
            dados = pdf.read_bytes()
            info = biblioteca.descrever_arquivo(dados)
            if db.query(models.ChatDocumento).filter_by(sha256=info["sha256"]).first():
                continue
            biblioteca.conferir_pdf(dados)
            meta = metadados.get(info["sha256"], {"titulo": pdf.stem[:300], "tipo": "outro"})
            doc = models.ChatDocumento(chave=pdf.name, atualizado_por="carga inicial", **info, **meta)
            db.add(doc)
            db.flush()
            trechos = biblioteca.indexar(db, doc, armazenamento)
            print(f"{doc.estado:10} {trechos:4} trechos  {doc.titulo}")


if __name__ == "__main__":
    main()
