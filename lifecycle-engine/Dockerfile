# ------------------------------------------------------------------------------
# Builder Stage
# ------------------------------------------------------------------------------
FROM rust:1.83-slim-bookworm as builder

# Install build dependencies (OpenSSL)
RUN apt-get update && apt-get install -y libssl-dev pkg-config

WORKDIR /usr/src/app
COPY . .

# Build dependencies only first (caching optimization)
# (Skipping complex caching setup for simplicity in this prototype, just building)
RUN cargo build --release

# ------------------------------------------------------------------------------
# Runtime Stage
# ------------------------------------------------------------------------------
FROM debian:bookworm-slim

# Install OpenSSL, Ca-Certificates (Required for HTTPS/Binance)
RUN apt-get update && apt-get install -y libssl-dev ca-certificates && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy binary from builder
COPY --from=builder /usr/src/app/target/release/lifecycle-engine /app/lifecycle-engine

# Set environment
ENV RUST_LOG=info

CMD ["./lifecycle-engine"]
