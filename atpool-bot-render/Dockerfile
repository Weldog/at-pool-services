# Same image runs locally AND in the cloud — this is what makes the
# "local now / cloud later / cloud from day one" question a non-decision.
FROM python:3.12-slim

WORKDIR /srv

# deps first for layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Cloud platforms (Cloud Run, Render, etc.) inject $PORT. Default 8000 locally.
ENV PORT=8000
# Unbuffered stdout so [BOOT]/[NOTIFY]/[BREVO] log lines appear in Render logs
# immediately instead of sitting in a block buffer.
ENV PYTHONUNBUFFERED=1
EXPOSE 8000

# Shell form so $PORT expands. 0.0.0.0 so it's reachable outside the container.
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT}
