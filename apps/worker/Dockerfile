FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app:/app/src

WORKDIR /app

COPY apps/worker/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

COPY apps/worker/main.py /app/main.py
COPY services /app/services
COPY packages /app/packages
COPY src /app/src
COPY configs /app/configs
COPY infra/docker/init /app/infra/docker/init

EXPOSE 8081

CMD ["python", "main.py"]
