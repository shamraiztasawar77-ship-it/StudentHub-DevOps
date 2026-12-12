FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    STUDENTHUB_DATABASE=/data/students.sqlite3

WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt \
    && groupadd --gid 10001 studenthub \
    && useradd --uid 10001 --gid 10001 --no-create-home studenthub \
    && install -d -o studenthub -g studenthub /data

COPY app.py .
COPY templates/ templates/
COPY static/ static/
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=5 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).close()"]
CMD ["waitress-serve", "--call", "--listen=*:8000", "app:create_app"]
