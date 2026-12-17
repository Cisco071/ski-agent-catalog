# Public, read-only MCP connector for the secondhand ski catalog.
# Serves MCP Streamable HTTP at /mcp and a health check at /health.
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TRANSPORT=http \
    HOST=0.0.0.0 \
    PORT=10000 \
    CATALOG_DB=/app/catalog.db

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY server.py .
COPY ski_catalog ./ski_catalog
# Real, hand-collected listings only: the synthetic examples never ship.
COPY data/real_listings_*.json ./data/

# Build the catalog at deploy time, then make it read-only.
RUN python -m ski_catalog.build --real --out /app/catalog.db && chmod 444 /app/catalog.db

RUN useradd --create-home --uid 10001 app
USER app

EXPOSE 10000
CMD ["python", "server.py"]
