FROM python:3.12-slim-bookworm

WORKDIR /app
ENV PYTHONUNBUFFERED=1

RUN pip install --no-cache-dir paho-mqtt==2.1.0

COPY main.py ./main.py

CMD ["python", "main.py"]
