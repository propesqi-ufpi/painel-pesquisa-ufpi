#!/bin/sh
# Banco local do chatbot (porta 5439), migrações e carga dos documentos.
set -e
raiz=$(cd "$(dirname "$0")/.." && pwd)
docker start propesqi-chat-db >/dev/null 2>&1 || docker run -d --name propesqi-chat-db \
  -e POSTGRES_PASSWORD=local -e POSTGRES_DB=propesqi -p 127.0.0.1:5439:5432 pgvector/pgvector:pg16 >/dev/null
until docker exec propesqi-chat-db pg_isready -h 127.0.0.1 -q; do sleep 1; done
export DATABASE_URL=postgresql://postgres:local@127.0.0.1:5439/propesqi
cd "$raiz/backend"
.venv/bin/python scripts/baixar_docs.py
.venv/bin/alembic upgrade head
# Pasta que faz o papel do bucket S3.
export CHAT_ARMAZENAMENTO="${CHAT_ARMAZENAMENTO:-$raiz/../refs/documentos}"
.venv/bin/python scripts/importar_documentos.py
