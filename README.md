# Mosstat — статистика Москвы

FastAPI + SQLAlchemy + Alembic + PostgreSQL, Vue 3, импорт CSV/XLS/XLSX, графики и выгрузка CSV. Интерфейс и API обслуживаются одним приложением. Данные не подменяются демонстрационными значениями.

## Запуск через Docker Compose

Все следующие команды выполняются из `src/mosstat_api`. Нужны Docker Engine и Docker Compose, доступ к реестрам образов, PyPI и npm.

```powershell
Copy-Item .env.example .env
# Укажите свой POSTGRES_PASSWORD в .env (для URL используйте буквы и цифры).
docker compose up --build -d
docker compose ps
curl.exe --fail http://localhost:8000/health
curl.exe --fail http://localhost:8000/ready
```

Приложение: http://localhost:8000 · Swagger: http://localhost:8000/docs.
Миграция выполняется перед запуском API; PostgreSQL хранится в именованном томе. Первоначально БД пуста. `docker compose down` останавливает сервисы, сохраняя данные. Не используйте `down -v`, если хотите сохранить БД.

## Импорт

Коды пяти наборов: `consumer_price_index`, `population_income`, `poverty_rate`, `disease_incidence`, `medical_staff`.

Найти ссылки на официальные файлы:

```powershell
docker compose exec api python -m mosstat_api.cli.discover_sources
```

Импорт с сайта (без `--url` применяется поиск; неоднозначный результат требует явной ссылки):

```powershell
docker compose exec api python -m mosstat_api.cli.manage population_income --unit "руб."
docker compose exec api python -m mosstat_api.cli.manage consumer_price_index --unit "%" --category "К предыдущему месяцу"
```

Для выбора файла добавьте `--url "ТОЧНАЯ_HTTPS_ССЫЛКА_НА_ФАЙЛ"`. Разрешён домен `77.rosstat.gov.ru`; проверка сертификатов включена. Ссылка должна вести непосредственно на файл, перенаправления не выполняются. Единицу и базу сравнения указывайте точно по заголовку источника: рубли и тысячи рублей, случаи и случаи на 100 тысяч — разные показатели.

Импорт локального файла: поместите его в `data/raw` и выполните:

```powershell
docker compose exec api python -m mosstat_api.cli.manage medical_staff --file data/raw/staff.xlsx --unit "человек"
docker compose exec api python -m mosstat_api.cli.manage poverty_rate --file data/raw/poverty.csv
```

CSV: UTF-8, запятая как разделитель; обязательные колонки `period,category,unit,value`. Пример формата (условные значения для проверки, не статистика Мосстата):

```csv
period,category,unit,value
2023,Тестовая категория,%,10
2024,Тестовая категория,%,12.5
```

Excel: поддержаны таблицы с годами/ISO-месяцами в колонках и категориями слева, а также таблицы с годами в строках и русскими названиями месяцев в колонках. Для месячной таблицы обязательна `--category`. Пропуски не заменяются нулями. Дубликаты, некорректные периоды, бесконечности и проценты бедности вне 0–100 отклоняются. Импорт атомарен; повторный импорт обновляет существующий естественный ключ. Исчезнувшие из нового файла наблюдения автоматически не удаляются.

Многоуровневые объединённые заголовки, несколько разных единиц на одном листе, кварталы и нестандартные сноски требуют отдельной адаптации файла или преобразования в канонический CSV. Текущие адаптеры ещё не сверены с реальными ячейками всех пяти файлов. При несовместимой разметке импорт завершается ошибкой; это не подтверждение покрытия всех официальных файлов.

## Локальная разработка без Docker

Python 3.12–3.14, Node 22. Из этой папки в PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:PYTHONPATH = (Resolve-Path ..).Path
$env:DATABASE_URL = "sqlite:///./mosstat.db"
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn mosstat_api.main:app --reload
```

В другом терминале: `cd frontend`, `npm install`, `npm run dev`. Откройте адрес Vite; `/api` проксируется на порт 8000. `npm run build` собирает интерфейс в `static`, который FastAPI обслуживает на `/`.
SQLite предусмотрена для локальной разработки; Compose использует PostgreSQL.

## Миграции, тесты, анализ

```powershell
docker compose exec api alembic upgrade head
docker compose exec api python -m pytest tests -v
docker compose exec -e TEST_DATABASE_URL="postgresql+psycopg://mosstat:ВАШ_ПАРОЛЬ@db:5432/mosstat" api python -m pytest tests/test_postgres.py -v
docker compose exec api python -m mosstat_api.analysis --output reports
```

Отчёт `reports/report.md` и PNG создаются только из импортированных данных; сравнения разделяются по единицам. Тест PostgreSQL создаёт и удаляет собственную временную схему. Обычные API-тесты работают на отдельной SQLite в памяти.

Для проверки без сторонних библиотек из локального окружения с установленным `PYTHONPATH`: `python -m unittest discover -s tests -p test_parsers.py -v`.

## API

```text
GET /health
200 {"status":"ok"}

GET /ready
200 {"status":"ok"} либо 503 при недоступности БД/таблицы

GET /api/datasets
GET /api/datasets/medical_staff/filters
GET /api/observations?dataset=medical_staff&year=2024&limit=100&offset=0
GET /api/export.csv?dataset=medical_staff&year=2024
```

Список наблюдений: `{"items":[],"total":0,"limit":100,"offset":0}` при пустой выборке. Элемент содержит `id,dataset,period,year,category,unit,value,source_url,source_sha256,source_cell`. Фильтры: `year`, `period`, точное `category`, точное `unit`; `limit` 1–1000 и неотрицательный `offset`. Неизвестный набор — 404, некорректные параметры — 422. Отсутствие наблюдений — пустой успешный ответ.

## Data dictionary

| Поле | Смысл |
| --- | --- |
| dataset | Код одного из пяти наборов |
| period | Год `YYYY` или месяц `YYYY-MM` |
| year | Год, выделенный из периода |
| category | Категория и при необходимости база сравнения индекса |
| unit | Единица измерения из источника |
| value | Конечное неотрицательное число |
| source_url | Официальная ссылка или маркер локального файла |
| source_sha256 | SHA-256 исходных байтов |
| source_cell | Лист, строка и колонка Excel либо строка CSV |

Естественный ключ: `(dataset,period,category,unit)`. `import_runs` хранит журнал успешных импортов. Пропущенные ячейки не создают наблюдений. Инфляционные индексы с разной базой, разные методики определения бедности, абсолютная заболеваемость и показатели на душу населения не сопоставляются напрямую. Категории болезней могут включать общий итог; круговая диаграмма поэтому не применяется.

## Cubisio и сверка

Подключите Cubisio к PostgreSQL в своей среде и выберите view `bi_observations`. Для внешнего подключения потребуется отдельно настроить сетевой доступ к БД; Compose по умолчанию не публикует её порт. Создайте KPI последнего индекса цен, линии доходов и бедности, горизонтальные столбцы болезней с фильтром года и линии категорий медицинских кадров. Фильтруйте одну единицу, для индекса — одну базу сравнения. Cubisio не устанавливается и не настраивается автоматически этим репозиторием.

Для сверки выберите одинаковые набор, категорию, единицу и период в интерфейсе, API и SQL:

```sql
SELECT period, category, unit, value, source_cell
FROM bi_observations
WHERE dataset = 'medical_staff' AND year = 2024
ORDER BY period, category, unit;
```

```powershell
docker compose exec db psql -U mosstat -d mosstat -c "SELECT period,category,unit,value FROM bi_observations WHERE dataset='medical_staff' AND year=2024 ORDER BY period,category,unit;"
```

Ручной smoke: пустая база → понятное сообщение; импорт → обновить → пять графиков; сменить год/категорию/единицу → сверить таблицу и CSV; проверить пагинацию; остановить API → увидеть ошибку и кнопку повтора. Сверить несколько точек по исходным ячейкам, API и SQL. Эти проверки на реальных данных ещё не выполнены в среде разработки.

## Git и публикация

`.env`, SQLite, raw, отчёты, зависимости и сборка исключены из Git. `.env.example` содержит только пример локальной настройки. Перед публикацией проверьте `git status --short`, `git ls-files` и историю на секреты и тяжёлые файлы. История не переписывается автоматически. После проверки можно создать отдельный commit и отправить в свой GitHub remote; автоматической публикации и push эта реализация не выполняет.
