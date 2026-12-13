#!/bin/sh
# OCR dos PDFs digitalizados (sem camada de texto), num contêiner descartável.
# Uso: chatbot/ocr.sh res-cepex-665-2024 res-cepex-898-2025
# Grava chatbot/docs/ocr/<id>.txt, com \f separando as páginas.
set -e
cd "$(dirname "$0")/docs"
docker run --rm -v "$PWD:/docs" debian:bookworm-slim sh -c '
  apt-get update -qq && apt-get install -y -qq tesseract-ocr tesseract-ocr-por poppler-utils >/dev/null
  for id in "$@"; do
    d=$(mktemp -d)
    pdftoppm -r 300 -png "/docs/pdf/$id.pdf" "$d/p"
    : > "/docs/ocr/$id.txt"
    for img in "$d"/p-*.png; do
      tesseract "$img" - -l por --psm 6 2>/dev/null >> "/docs/ocr/$id.txt"
      printf "\f" >> "/docs/ocr/$id.txt"
    done
    chown '"$(id -u):$(id -g)"' "/docs/ocr/$id.txt"
    echo "ok $id"
  done' sh "$@"
