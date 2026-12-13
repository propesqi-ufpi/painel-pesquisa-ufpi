#!/bin/sh
# Abre o chatbot no terminal (rode chatbot/subir.sh antes).
raiz=$(cd "$(dirname "$0")/.." && pwd)
export DATABASE_URL=postgresql://postgres:local@127.0.0.1:5439/propesqi
# Padrão conservador: modelo menor, na CPU, com 4 threads. O 9B na GPU
# coincidiu com o desligamento da máquina de desenvolvimento.
export CHAT_MODELO="${CHAT_MODELO:-qwen3.5:4b}"
export CHAT_NUM_GPU="${CHAT_NUM_GPU:-0}"
export CHAT_NUM_THREAD="${CHAT_NUM_THREAD:-4}"
exec "$raiz/backend/.venv/bin/python" "$raiz/backend/scripts/chat.py" "$@"
