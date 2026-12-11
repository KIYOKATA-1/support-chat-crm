# Miracle - запуск на другом ноутбуке

Инструкция для локальной демонстрации на чистом компьютере. Команды сверены с коммитом `0af02e8` проекта `KIYOKATA-1/support-chat-crm`.

## 1. Подготовка

Установите Git, Python 3.12, Node.js 22.13 или новее, pnpm 10.28.0 и Docker с Compose. Запустите Docker перед выполнением команд. Для первого запуска нужен интернет, чтобы скачать зависимости и образ PostgreSQL.

Заранее скопируйте с рабочего компьютера **всю папку `ml/artifacts/rubert-intent/`**. В ней лежат обученная модель и токенизатор. Эта папка исключена из Git. После клонирования скопируйте её по тому же пути в новом проекте.

```bash
git clone https://github.com/KIYOKATA-1/support-chat-crm.git
cd support-chat-crm
```

## 2. PostgreSQL

В корне `support-chat-crm` создайте файл `.env` с локальным паролем. Замените пример своим значением.

```dotenv
POSTGRES_PASSWORD=miracle_demo_local
```

Из корня проекта запустите базу и проверьте готовность.

```bash
docker compose up -d db
docker compose exec db pg_isready -U support_chat -d support_chat
```

Когда проверка выведет `accepting connections`, можно применять миграции. PostgreSQL доступен на `127.0.0.1:5433`.

## 3. Установка бэкенда

Команды выполняются из корня проекта. `pwdlib[argon2]` нужен для создания менеджера и проверки паролей. В проверенном `requirements.txt` он отсутствует, поэтому устанавливается отдельно.

**macOS / Linux**

```bash
python3.12 -m venv backend/.venv
source backend/.venv/bin/activate
python -m pip install -r backend/requirements.txt "pwdlib[argon2]"
```

**Windows / PowerShell**

В Windows запускайте Python напрямую из виртуального окружения. `uvloop` из списка зависимостей предназначен для других платформ. Команды ниже создают временную копию требований без него.

```powershell
py -3.12 -m venv backend/.venv
$requirements = Join-Path ([System.IO.Path]::GetTempPath()) "miracle-requirements-windows.txt"
Get-Content backend/requirements.txt | Where-Object { $_ -notmatch '^uvloop==' } | Set-Content -Encoding ascii $requirements
.\backend\.venv\Scripts\python.exe -m pip install -r $requirements "pwdlib[argon2]"
```

## 4. Миграции, менеджер и запуск API

Оставайтесь в корне проекта. Скрипт создания менеджера запускается один раз для новой базы. Он попросит логин и пароль. Длина пароля - от 5 до 15 символов.

**macOS / Linux**, с активированным окружением:

```bash
python -m alembic -c backend/alembic.ini upgrade head
python -m backend.create_manager
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

**Windows / PowerShell**

```powershell
.\backend\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\backend\.venv\Scripts\python.exe -m backend.create_manager
.\backend\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Откройте [проверку API и PostgreSQL](http://127.0.0.1:8000/health/db). Ожидаемый ответ - `{"status":"ok","database":"ok"}`. Эта проверка подтверждает доступность базы. Модель проверяется первым сообщением в чате.

## 5. Фронтенд

Откройте второй терминал в корне проекта. Если `pnpm` не установлен, выполните `npm install --global pnpm@10.28.0`.

```bash
pnpm --dir frontend install --frozen-lockfile
pnpm --dir frontend dev
```

Откройте [Miracle](http://localhost:3000/login). Войдите менеджером, перейдите в раздел [«Клиенты»](http://localhost:3000/manager/users) и создайте тестовый аккаунт. Для одновременного показа двух ролей войдите клиентом в отдельном профиле или окне инкогнито.

## 6. Данные каталога для демонстрации

Если хотите показать мотоциклы в каталоге, загрузите `backend/data/products.csv` после миграций. Команды рассчитаны на пустую таблицу `products`. Выполните их один раз из корня проекта.

```bash
docker compose cp backend/data/products.csv db:/tmp/miracle-products.csv
docker compose exec -T db psql -U support_chat -d support_chat -v ON_ERROR_STOP=1 -c "\copy products (sku, name, category, model_year, engine_cc, price_kzt, stock_quantity, description) FROM '/tmp/miracle-products.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')"
```

## 7. Проверка перед показом

1. Войдите как клиент и отправьте «Позовите менеджера, пожалуйста». Первое сообщение может обрабатываться дольше, пока загружается RuBERT.
2. Убедитесь, что чат показал номер заявки. Откройте [кабинет менеджера](http://localhost:3000/manager), ответьте на заявку и проверьте, что ответ появился в истории клиента.
3. Если чат сообщает о недоступности бота, проверьте наличие файлов в `ml/artifacts/rubert-intent/` и прочитайте причину в терминале API. Если сохранённой модели нет, откройте `ml/train_intent.ipynb` в Jupyter и выполните **Run All** с доступом к интернету. Ячейка 19 сохраняет веса и токенизатор, ячейка 20 проверяет их локальную загрузку.
