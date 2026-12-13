"""Camada de modelo trocável (CHT-05)."""
import json
import os
from dataclasses import dataclass
from typing import AsyncIterator, Protocol

import httpx


@dataclass
class Geracao:
    texto: str
    tokens_entrada: int = 0
    tokens_saida: int = 0


class GeradorResposta(Protocol):
    def gerar(self, instrucoes: str, mensagem: str) -> Geracao: ...

    def transmitir(self, instrucoes: str, mensagem: str) -> AsyncIterator[str | Geracao]:
        """Pedaços do texto à medida que saem; por último, uma Geracao com as contagens."""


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

    def _pedido(self, instrucoes: str, mensagem: str, stream: bool) -> dict:
        return {
            "model": self.modelo,
            "stream": stream,
            "think": False,
            "options": self._opcoes(),
            "keep_alive": "2m",
            "messages": [
                {"role": "system", "content": instrucoes},
                {"role": "user", "content": mensagem},
            ],
        }

    async def transmitir(self, instrucoes: str, mensagem: str):
        # Cancelar a tarefa fecha a conexão, e o Ollama interrompe a geração.
        async with httpx.AsyncClient(timeout=300) as cliente:
            pedido = self._pedido(instrucoes, mensagem, stream=True)
            async with cliente.stream("POST", f"{self.url}/api/chat", json=pedido) as resposta:
                resposta.raise_for_status()
                async for linha in resposta.aiter_lines():
                    if not linha:
                        continue
                    dados = json.loads(linha)
                    if pedaco := dados.get("message", {}).get("content"):
                        yield pedaco
                    if dados.get("done"):
                        yield Geracao("", dados.get("prompt_eval_count", 0), dados.get("eval_count", 0))

    def gerar(self, instrucoes: str, mensagem: str) -> Geracao:
        resposta = httpx.post(
            f"{self.url}/api/chat",
            json=self._pedido(instrucoes, mensagem, stream=False),
            timeout=300,
        )
        resposta.raise_for_status()
        dados = resposta.json()
        return Geracao(
            dados["message"]["content"].strip(),
            dados.get("prompt_eval_count", 0),
            dados.get("eval_count", 0),
        )
