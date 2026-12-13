"""Camada de modelo trocável (CHT-05)."""
import os
from dataclasses import dataclass
from typing import Protocol

import httpx


@dataclass
class Geracao:
    texto: str
    tokens_entrada: int = 0
    tokens_saida: int = 0


class GeradorResposta(Protocol):
    def gerar(self, instrucoes: str, mensagem: str) -> Geracao: ...


class GeradorOllama:
    """Modelo aberto local: custo zero, para desenvolver e comparar."""

    def __init__(self, modelo: str | None = None, url: str | None = None):
        self.modelo = modelo or os.getenv("CHAT_MODELO", "qwen3.5:9b")
        self.url = url or os.getenv("OLLAMA_URL", "http://localhost:11434")

    @staticmethod
    def _opcoes() -> dict:
        opcoes = {"temperature": 0, "num_ctx": 4096}
        # Limites opcionais para máquinas que não aguentam o modelo a plena carga.
        for nome in ("num_gpu", "num_thread"):
            if valor := os.getenv(f"CHAT_{nome.upper()}"):
                opcoes[nome] = int(valor)
        return opcoes

    def gerar(self, instrucoes: str, mensagem: str) -> Geracao:
        resposta = httpx.post(
            f"{self.url}/api/chat",
            json={
                "model": self.modelo,
                "stream": False,
                "think": False,
                "options": self._opcoes(),
                "keep_alive": "2m",
                "messages": [
                    {"role": "system", "content": instrucoes},
                    {"role": "user", "content": mensagem},
                ],
            },
            timeout=300,
        )
        resposta.raise_for_status()
        dados = resposta.json()
        return Geracao(
            dados["message"]["content"].strip(),
            dados.get("prompt_eval_count", 0),
            dados.get("eval_count", 0),
        )
