FROM python:3.9-slim

# Security: Don't run as root
# Dependencies: pandas, numpy
RUN pip install pandas numpy --no-cache-dir

WORKDIR /app

# Copy the harness script
COPY runner.py /app/runner.py

# Create a directory for mounting user strategies
RUN mkdir /input

# Create a non-root user and switch to it
RUN useradd -m sandboxuser
USER sandboxuser

# Entry point receives the path to the strategy file
ENTRYPOINT ["python", "/app/runner.py"]
