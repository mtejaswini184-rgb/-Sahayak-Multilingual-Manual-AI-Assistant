FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DATABASE_URL=sqlite:////app/db/sahayak.db
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends build-essential libgomp1 tesseract-ocr tesseract-ocr-eng tesseract-ocr-hin tesseract-ocr-tel tesseract-ocr-tam tesseract-ocr-kan tesseract-ocr-mal && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt
COPY . /app
RUN mkdir -p /app/db /app/data/uploads /app/data/voice && chmod -R 755 /app/data
EXPOSE 8000
CMD ["python", "docker_wait_and_run.py"]
