# miracle_demo_local 

## 1. Подготовка


```bash
git clone https://github.com/KIYOKATA-1/support-chat-crm.git
cd support-chat-crm
```

## 2. PostgreSQL

.env


```bash
docker compose up -d db
docker compose exec db pg_isready -U support_chat -d support_chat
```

```powershell
py -3.12 -m venv backend/.venv
$requirements = Join-Path ([System.IO.Path]::GetTempPath()) "miracle-requirements-windows.txt"
Get-Content backend/requirements.txt | Where-Object { $_ -notmatch '^uvloop==' } | Set-Content -Encoding ascii $requirements
.\backend\.venv\Scripts\python.exe -m pip install -r $requirements "pwdlib[argon2]"
```

## 4.запуск API

```powershell
.\backend\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\backend\.venv\Scripts\python.exe -m backend.create_manager
.\backend\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

 [проверку API и PostgreSQL](http://127.0.0.1:8000/health/db). 
## 5. Фронтенд

```bash
pnpm --dir frontend install --frozen-lockfile
pnpm --dir frontend dev
```

## 6. Данные каталога для демонстрации

```bash
docker compose cp backend/data/products.csv db:/tmp/miracle-products.csv
docker compose exec -T db psql -U support_chat -d support_chat -v ON_ERROR_STOP=1 -c "\copy products (sku, name, category, model_year, engine_cc, price_kzt, stock_quantity, description) FROM '/tmp/miracle-products.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')"
```
