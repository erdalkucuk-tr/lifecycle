# Multi-Stage Build for Lifecycle Core
FROM python:3.12-slim AS rust-builder
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl pkg-config libssl-dev \
    && rm -rf /var/lib/apt/lists/*
RUN curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y
ENV PATH="/root/.cargo/bin:${PATH}"
RUN pip install maturin

# Build Rust analysis_rs extension (Local context)
COPY analysis_rs/ analysis_rs/
RUN cd analysis_rs && maturin build --release --out dist

# Final Image
FROM python:3.12-slim
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl libssl3 ca-certificates tzdata \
    && rm -rf /var/lib/apt/lists/*

ENV TZ=Europe/Istanbul
ENV PYTHONUNBUFFERED=1

# Dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy Rust wheel from builder
COPY --from=rust-builder /app/analysis_rs/dist/*.whl ./dist/
RUN pip install ./dist/*.whl && rm -rf ./dist

# Create necessary directories
RUN mkdir -p data logs kyc_documents temp

# Copy all application files (Internal already contains shared)
RUN echo "Cache bust: 2026-01-09-fix-migrations"
COPY . .

# Final permissions
RUN groupadd -r appuser && useradd -r -g appuser appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
