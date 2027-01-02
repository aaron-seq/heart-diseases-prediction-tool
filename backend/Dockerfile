# Multi-stage build for optimized API-only production image
# Note: API-only image; requirements-ml.txt is omitted by design, so prediction/readiness stay degraded (503) unless an ML runtime and valid artifacts are supplied.
FROM python:3.11-slim AS builder

WORKDIR /build

# Install hash-locked API dependencies into an isolated venv (no gcc/g++ needed),
# then remove pip/setuptools so unused build tooling and vendored CVEs do not ship at runtime.
COPY requirements-api.txt .
RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir --require-hashes -r requirements-api.txt \
    && /opt/venv/bin/pip uninstall -y pip setuptools wheel

# Runtime stage
FROM python:3.11-slim

WORKDIR /app

# Copy isolated venv from builder and strip unused base-image packaging tools
COPY --from=builder /opt/venv /opt/venv
RUN rm -rf /usr/local/lib/python3.11/site-packages/pip* \
           /usr/local/lib/python3.11/site-packages/setuptools* \
           /usr/local/lib/python3.11/site-packages/wheel* \
           /usr/local/bin/pip* \
           /usr/local/bin/wheel*
ENV PATH="/opt/venv/bin:$PATH"

# Create non-root user for security
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Copy application code (root-owned, read-only to appuser)
COPY app/ ./app/

# Create writable directories only for runtime logs and model mount point
RUN mkdir -p /app/models/saved_models /app/logs \
    && chown -R appuser:appuser /app/models /app/logs

# Switch to non-root user
USER appuser

# Python environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

# Expose port
EXPOSE 8000

# Health check using stdlib urllib (no wget/curl needed in slim image)
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=5)" || exit 1

# Run the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
