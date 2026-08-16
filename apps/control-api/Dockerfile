FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app:/app/src

WORKDIR /app

COPY apps/control-api/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

COPY apps/control-api/main.py /app/main.py
COPY services /app/services
COPY packages /app/packages
COPY src /app/src
COPY configs /app/configs
COPY infra/docker/init /app/infra/docker/init

EXPOSE 8080

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
