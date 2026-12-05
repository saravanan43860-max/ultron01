FROM python:3.12.10-slim@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
WORKDIR /app
RUN useradd -m ultron
COPY requirements.lock .
RUN pip install --no-cache-dir --require-hashes -r requirements.lock
COPY . .
RUN mkdir -p /app/storage/projects && chown -R ultron:ultron /app/storage
USER ultron
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
