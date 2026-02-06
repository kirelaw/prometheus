#!/bin/bash
# Обновить IAM-токен по ключу SA и перезапустить контейнер экспортера.
# На сервере: положить yc-sa-key.json в каталог экспортера (не в git), настроить cron.
set -e
DIR="${YANDEX_EXPORTER_DIR:-$(dirname "$0")/..}"
DIR="$(cd "$DIR" && pwd)"
KEY_FILE="${KEY_FILE:-$DIR/yc-sa-key.json}"
cd "$DIR"

export YC_FOLDER_ID="${YC_FOLDER_ID:-b1gk2vjurfataidm7o29}"
export YC_TOKEN=$(python3 "$DIR/scripts/get_iam_token.py" "$KEY_FILE")

docker compose up -d --force-recreate
