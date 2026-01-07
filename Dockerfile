# Container image for Cloud Run / Docker
FROM python:3.11-slim

# Prevents python from writing .pyc files and enables stdout/stderr unbuffered
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

WORKDIR /app

# System deps (optional): build tools for some libs
RUN apt-get update -y && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Python deps first to leverage Docker layer cache
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy app code
COPY . .

# Expose port (Cloud Run uses PORT env var; default 8080)
EXPOSE 8080

# Start with gunicorn in production mode
# app:app refers to `app` object in app.py
CMD exec gunicorn -w 2 -k gthread --threads 8 --timeout 60 --bind :${PORT} app:app
