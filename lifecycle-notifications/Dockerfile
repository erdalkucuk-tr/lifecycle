FROM python:3.11-slim

WORKDIR /app

# Install curl for healthcheck
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

# Install dependencies
COPY lifecycle-notifications/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application (standalone - no shared dependency)
COPY lifecycle-notifications/ .

# Health check
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD curl -f http://localhost:3000/health || exit 1

EXPOSE 3000

CMD ["python", "main.py"]
