FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 BIRI_DB_PATH=/data/biri.db
WORKDIR /app
COPY requirements.txt requirements-production.txt ./
RUN pip install --no-cache-dir -r requirements-production.txt && groupadd -g 10001 biri && useradd -u 10001 -g biri -M biri && mkdir /data /backups && chown biri:biri /data /backups
COPY --chown=biri:biri . .
USER biri
EXPOSE 8000
CMD ["gunicorn","--workers","1","--threads","4","--bind","0.0.0.0:8000","--access-logfile","-","--error-logfile","-","server:app"]
