"""Onde ficam os PDFs. Hoje uma pasta local no lugar de um bucket S3."""
import os
from pathlib import Path

_PADRAO = Path(__file__).resolve().parents[3] / "chatbot" / "armazenamento"


class ArmazenamentoLocal:
    """Mesma ideia de um bucket: gravar, ler e apagar por chave (sem subpastas).

    Para produção, uma classe S3 com os mesmos métodos entra no lugar.
    """

    def __init__(self, raiz: Path | str | None = None):
        self.raiz = Path(raiz or os.getenv("CHAT_ARMAZENAMENTO") or _PADRAO)

    def caminho(self, chave: str) -> Path:
        if not chave or chave != Path(chave).name or chave.startswith("."):
            raise ValueError(f"chave inválida: {chave!r}")
        return self.raiz / chave

    def existe(self, chave: str) -> bool:
        return self.caminho(chave).is_file()

    def ler(self, chave: str) -> bytes:
        return self.caminho(chave).read_bytes()

    def gravar(self, chave: str, dados: bytes) -> None:
        self.raiz.mkdir(parents=True, exist_ok=True)
        self.caminho(chave).write_bytes(dados)

    def apagar(self, chave: str) -> None:
        self.caminho(chave).unlink(missing_ok=True)


def get_armazenamento() -> ArmazenamentoLocal:
    return ArmazenamentoLocal()
