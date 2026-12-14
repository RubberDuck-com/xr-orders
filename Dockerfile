FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY orders ./orders
RUN pip install --no-cache-dir .
EXPOSE 8000
HEALTHCHECK --interval=5s --timeout=3s --retries=20 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/healthz')"
CMD ["uvicorn", "orders.asgi:app", "--host", "0.0.0.0", "--port", "8000"]
