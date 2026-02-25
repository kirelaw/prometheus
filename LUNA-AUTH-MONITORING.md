# Мониторинг Auth API (d1-luna) — пошаговая инструкция

Endpoint метрик: **https://d1-luna.nebusfinance.ru/auth/metrics**  
Метрика: гистограмма `http_request_duration_highr_seconds` (latency и количество запросов).

Цепочка: **приложение → Prometheus (скрейп) → Grafana (графики и алерты)**.

---

## Часть 1. Добавить target в Prometheus

### Шаг 1.1. Открыть конфиг Prometheus в репозитории

На своём компьютере (Mac):

```bash
cd ~/Projects/prometheus
```

Открой файл **`configs/prometheus.yml`** в редакторе.

### Шаг 1.2. Добавить новый job в конец `scrape_configs`

В самый конец списка `scrape_configs` (после блока `yandex-managed-postgresql`), с теми же отступами, добавь:

```yaml
  - job_name: 'luna-auth'
    scheme: https
    metrics_path: /auth/metrics
    static_configs:
      - targets: ['d1-luna.nebusfinance.ru']
```

Сохрани файл.

### Шаг 1.3. Закоммитить и запушить в main

```bash
cd ~/Projects/prometheus
git add configs/prometheus.yml
git status
git commit -m "Add scrape job for Luna Auth metrics (/auth/metrics)"
git pull origin main --rebase
git push origin main
```

Если пуш в `main` запрещён — создай ветку и Merge Request:

```bash
git checkout -b add-luna-auth-metrics
git add configs/prometheus.yml
git commit -m "Add scrape job for Luna Auth metrics (/auth/metrics)"
git push origin add-luna-auth-metrics
```

Дальше в GitLab: **Merge requests** → **New merge request** (source: `add-luna-auth-metrics`, target: `main`) → **Merge**.

### Шаг 1.4. Дождаться деплоя Prometheus

После пуша в `main` ваш CI/CD задеплоит новый конфиг (как у вас настроено). Дождись успешного пайплайна.

### Шаг 1.5. Проверить, что target в состоянии UP

1. Открой в браузере: **http://90.156.204.132:9090** (или ваш URL Prometheus).
2. Меню **Status** → **Targets**.
3. Найди в списке **`luna-auth`**.
4. Убедись, что **State** = **UP**, и нет ошибки в **Last Scrape**.

Если **DOWN** — проверь, что с сервера Prometheus есть доступ по HTTPS до `d1-luna.nebusfinance.ru` (сеть, firewall, SSL).

---

## Часть 2. Графики в Grafana

### Шаг 2.1. Открыть Grafana

В браузере открой ваш Grafana, например: **http://90.156.204.132:8003** (или ваш URL).  
Войди под своим пользователем.

### Шаг 2.2. Создать новый дашборд

1. Слева меню **☰** → **Dashboards**.
2. Нажми **New** → **New dashboard**.
3. Нажми **Add visualization** (или **Add** → **Visualization**).

### Шаг 2.3. Выбрать источник данных

В правой панели (или вверху) в поле **Data source** выбери **Prometheus** (тот, что скрейпит ваш сервер, где уже есть `luna-auth`).

### Шаг 2.4. Панель 1 — «Auth: время ответа (p95, p99)»

1. В поле запроса (**Query**) удали дефолтный запрос и вставь **первый** запрос:

```promql
histogram_quantile(0.95, sum(rate(http_request_duration_highr_seconds_bucket{job="luna-auth"}[5m])) by (le))
```

2. Нажми **+ Query** (добавить второй запрос) и вставь:

```promql
histogram_quantile(0.99, sum(rate(http_request_duration_highr_seconds_bucket{job="luna-auth"}[5m])) by (le))
```

3. В **Legend** для первого запроса задай: `p95`, для второго: `p99`.
4. Справа в **Standard options** → **Unit** выбери **seconds (s)**.
5. Вверху панели в **Title** введи: **Auth: время ответа (p95, p99)**.
6. Нажми **Apply** (или **Save**).

### Шаг 2.5. Панель 2 — «Auth: запросы в секунду (RPS)»

1. На дашборде нажми **Add** → **Visualization**.
2. Data source: **Prometheus**.
3. В поле запроса вставь:

```promql
rate(http_request_duration_highr_seconds_count{job="luna-auth"}[5m])
```

4. **Unit**: **requests per second (req/s)** или **ops**.
5. **Title**: **Auth: запросы в секунду (RPS)**.
6. **Apply**.

### Шаг 2.6. Панель 3 — «Auth: среднее время ответа»

1. **Add** → **Visualization**.
2. Data source: **Prometheus**.
3. Запрос:

```promql
sum(rate(http_request_duration_highr_seconds_sum{job="luna-auth"}[5m])) / sum(rate(http_request_duration_highr_seconds_count{job="luna-auth"}[5m]))
```

4. **Unit**: **seconds (s)**.
5. **Title**: **Auth: среднее время ответа**.
6. **Apply**.

### Шаг 2.7. Сохранить дашборд

1. Вверху справа нажми **Save dashboard** (иконка дискеты).
2. **Name**: например **Luna Auth API**.
3. Выбери папку или оставь **General**.
4. **Save**.

---

## Часть 3. Алерты в Grafana

### Шаг 3.1. Открыть раздел алертов

Слева меню **☰** → **Alerting** → **Alert rules** (или **Contact points** / **Notification policies** — в зависимости от версии Grafana).  
Убедись, что у вас настроен **Contact point** (куда слать уведомления: почта, Slack и т.д.). Если ещё нет — сначала создай его в **Contact points**.

### Шаг 3.2. Создать правило «Auth p95 latency высокий»

1. Нажми **New alert rule** (или **Create** → **Alert rule**).
2. **Step 1 — Set a name and folder**  
   - **Name**: `Auth p95 latency > 0.5s`  
   - **Folder**: выбери папку (или оставь по умолчанию).

3. **Step 2 — Define query and condition**  
   - **Section A — Query**  
     - Data source: **Prometheus**.  
     - В **Query** вставь:

```promql
histogram_quantile(0.95, sum(rate(http_request_duration_highr_seconds_bucket{job="luna-auth"}[5m])) by (le))
```

   - **Section B — Condition**  
     - Тип условия: **IS ABOVE** (или **Greater than**).  
     - Порог: **0.5** (секунды).  
     - При необходимости задай **Evaluate every** (например 1m) и **For** (например 5m), чтобы алерт срабатывал, если условие выполняется 5 минут подряд.

4. **Step 3 — Add annotations** (опционально)  
   - **Summary**: `Auth API p95 latency выше 0.5s более 5 минут`.

5. **Step 4 — Notifications**  
   - Выбери нужную **Contact point** (куда слать алерт).

6. Сохрани правило: **Save rule and exit** (или **Save**).

### Шаг 3.3. Создать правило «Auth метрики пропали»

1. **New alert rule**.
2. **Name**: `Auth metrics missing`.
3. **Query** (Prometheus):

```promql
absent(http_request_duration_highr_seconds_count{job="luna-auth"})
```

4. **Condition**: **IS ABOVE** **0** (если `absent` возвращает 1 при отсутствии метрик) или **IS NOT EMPTY** / «есть результат» — в зависимости от формулировки в вашей версии Grafana.  
   Идея: алерт должен срабатывать, когда метрики с `job="luna-auth"` исчезают.
5. **For**: например **2m** или **5m**, чтобы не шуметь из-за кратких сбоев.
6. **Summary**: `Метрики Luna Auth (job=luna-auth) не поступают в Prometheus`.
7. Выбери **Contact point**.
8. **Save rule and exit**.

---

## Краткий чеклист

| № | Действие |
|---|----------|
| 1 | В `configs/prometheus.yml` добавить job `luna-auth` с `targets: ['d1-luna.nebusfinance.ru']`, `metrics_path: /auth/metrics`, `scheme: https`. |
| 2 | `git add`, `commit`, `push` в `main` (или MR). |
| 3 | Дождаться деплоя, в Prometheus → Targets проверить `luna-auth` = UP. |
| 4 | В Grafana создать дашборд, добавить 3 панели: p95/p99, RPS, среднее время. |
| 5 | Сохранить дашборд. |
| 6 | Alerting → создать правило «Auth p95 > 0.5s» и «Auth metrics missing». |
| 7 | Проверить, что Contact point настроен для уведомлений. |

---

## Готовый фрагмент для `configs/prometheus.yml`

В конец `scrape_configs` (после `yandex-managed-postgresql`):

```yaml
  - job_name: 'luna-auth'
    scheme: https
    metrics_path: /auth/metrics
    static_configs:
      - targets: ['d1-luna.nebusfinance.ru']
```

После сохранения файла выполни команды из шагов 1.3–1.5, затем шаги частей 2 и 3.
