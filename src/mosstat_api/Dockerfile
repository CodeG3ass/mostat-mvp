FROM node:22-slim AS frontend
WORKDIR /frontend
COPY frontend/package.json ./
RUN npm install
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . /app/mosstat_api
COPY --from=frontend /static /app/mosstat_api/static
WORKDIR /app/mosstat_api
ENV PYTHONPATH=/app
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn mosstat_api.main:app --host 0.0.0.0 --port 8000"]
