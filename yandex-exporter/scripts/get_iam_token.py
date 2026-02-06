#!/usr/bin/env python3
"""
Получить IAM-токен по авторизованному ключу сервисного аккаунта Yandex Cloud.
Формат JWT и алгоритм — как в официальном yandex-cloud Python SDK (PS256, iat/exp как datetime).
Использование: get_iam_token.py <путь к JSON-ключу>
Выход: одна строка — IAM-токен (для подстановки в YC_TOKEN).
Требует: pip install pyjwt cryptography requests
"""
import json
import sys
import time
from datetime import datetime

import jwt
import requests

IAM_TOKEN_URL = "https://iam.api.cloud.yandex.net/iam/v1/tokens"
JWT_ALGORITHM = "PS256"  # Yandex Cloud для ключей SA требует PS256
JWT_LIFETIME_SEC = 3600


def load_key(path: str) -> dict:
    with open(path, "r") as f:
        return json.load(f)


def create_jwt(key_data: dict) -> str:
    now = time.time()
    now_utc = datetime.utcfromtimestamp(now)
    exp_utc = datetime.utcfromtimestamp(now + JWT_LIFETIME_SEC)
    payload = {
        "iss": key_data["service_account_id"],
        "aud": IAM_TOKEN_URL,
        "iat": now_utc,
        "exp": exp_utc,
    }
    headers = {"typ": "JWT", "alg": JWT_ALGORITHM, "kid": key_data["id"]}
    private_key = key_data["private_key"]
    if isinstance(private_key, str) and "-----BEGIN" not in private_key:
        private_key = private_key.replace("\\n", "\n")
    token = jwt.encode(
        payload,
        private_key,
        algorithm=JWT_ALGORITHM,
        headers=headers,
    )
    return token if isinstance(token, str) else token.decode("utf-8")


def exchange_jwt_for_iam_token(jwt_token: str) -> str:
    r = requests.post(
        IAM_TOKEN_URL,
        json={"jwt": jwt_token},
        headers={"Content-Type": "application/json"},
        timeout=10,
    )
    if not r.ok:
        raise RuntimeError(
            f"IAM API error {r.status_code}: {r.text or r.reason}"
        )
    data = r.json()
    return data["iamToken"]


def main():
    if len(sys.argv) != 2:
        print("Usage: get_iam_token.py <path-to-sa-key.json>", file=sys.stderr)
        sys.exit(1)
    key_path = sys.argv[1]
    key_data = load_key(key_path)
    jwt_token = create_jwt(key_data)
    iam_token = exchange_jwt_for_iam_token(jwt_token)
    print(iam_token)


if __name__ == "__main__":
    main()
