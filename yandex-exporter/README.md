# Yandex Cloud Prometheus Exporter

Экспортер метрик Yandex Cloud (Managed PostgreSQL и др.) в формате Prometheus. Отдаёт метрики на порту **9000**, путь для PostgreSQL: `/metrics/managed-postgresql`.

## Деплой через CI/CD

При пуше в `main` пайплайн копирует файлы этого каталога на сервер и перезапускает контейнер. Секреты (`.env`, `yc-sa-key.json`) на сервер не копируются — они должны быть настроены один раз вручную.

## Первый запуск на сервере (один раз)

1. **Секреты на сервере** (в `~/yandex-exporter` после первого деплоя или вручную):
   - Файл `.env` с переменными:
     ```bash
     YC_FOLDER_ID=b1gk2vjurfataidm7o29
     YC_TOKEN=t1.9eu...
     ```
   - Для автоматического обновления токена: положить `yc-sa-key.json` (авторизованный ключ сервисного аккаунта), установить зависимости и настроить cron — см. раздел «Автообновление токена» ниже.

2. **Переменные GitLab CI** (Settings → CI/CD → Variables):
   - `YANDEX_EXPORTER_SSH_KEY` — приватный SSH-ключ для входа на сервер деплоя (тип: File или Variable, защищённая).
   - При необходимости: `YANDEX_EXPORTER_HOST` (по умолчанию в job: `90.156.204.132`), `YANDEX_EXPORTER_USER` (по умолчанию: `app_user`).

3. После первого деплоя по CI на сервере выполнить (если ещё не сделано):
   ```bash
   ssh app_user@90.156.204.132
   cd ~/yandex-exporter
   # создать .env с YC_FOLDER_ID и YC_TOKEN
   docker compose up -d
   curl -s http://localhost:9000/metrics/managed-postgresql | head -20
   ```

## Автообновление IAM-токена

Токен живёт ~12 часов. Чтобы не обновлять вручную:

1. В Yandex Cloud: создать авторизованный ключ для сервисного аккаунта (например, `postgre-grafana`), скачать JSON.
2. Положить на сервер в `~/yandex-exporter/yc-sa-key.json`, права: `chmod 600`.
3. На сервере: `pip3 install --user -r ~/yandex-exporter/scripts/requirements-token.txt`
4. Запуск вручную: `~/yandex-exporter/scripts/refresh-token.sh` (получит токен по ключу и перезапустит контейнер).
5. Cron (раз в 6 часов):
   ```cron
   0 */6 * * * /home/app_user/yandex-exporter/scripts/refresh-token.sh >> /home/app_user/yandex-exporter/refresh-token.log 2>&1
   ```

## Проверка

- Метрики: `curl -s http://localhost:9000/metrics/managed-postgresql`
- Prometheus скрейпит target `90.156.204.132:9000`, path `/metrics/managed-postgresql`.
