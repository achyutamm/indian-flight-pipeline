FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Install system dependencies (for psycopg2 compilation)
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Upgrade pip and install wheel for better package installation
RUN pip install --upgrade pip setuptools wheel

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --force-reinstall -r requirements.txt

# Copy entire app folder and data
COPY app /app
COPY .env /app/.env
COPY data /data

# Set environment variable so Python can find the .env
ENV PYTHONUNBUFFERED=1

# Run the ETL pipeline
CMD ["python", "pipeline.py"]