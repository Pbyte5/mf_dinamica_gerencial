# Imagen para correr el simulador: la API HTTP (FastAPI), que también sirve el frontend
# propio (HTML + CSS + JS) desde frontend/.
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000
