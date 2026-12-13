#!/bin/sh
# API local do chatbot (ligar em /admin/assistente), em http://127.0.0.1:8010 (rode chatbot/subir.sh antes).
raiz=$(cd "$(dirname "$0")/.." && pwd)
cd "$raiz/backend"
export DATABASE_URL=postgresql://postgres:local@127.0.0.1:5439/propesqi
export SECRET_KEY="${SECRET_KEY:-somente-local}"
export CHAT_ARMAZENAMENTO="${CHAT_ARMAZENAMENTO:-$raiz/../refs/documentos}"
# Modelo pequeno, na CPU e com poucas threads, para não sobrecarregar a máquina.
export CHAT_MODELO="${CHAT_MODELO:-qwen3.5:4b}" CHAT_NUM_GPU="${CHAT_NUM_GPU:-0}" CHAT_NUM_THREAD="${CHAT_NUM_THREAD:-4}"
# Administrador só desta máquina: usuário admin, senha admin-local.
export ADMIN_PASSWORD_HASH="${ADMIN_PASSWORD_HASH:-$(.venv/bin/python -c 'from passlib.hash import bcrypt; print(bcrypt.hash("admin-local"))')}"
exec nice .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port "${PORTA:-8010}"
