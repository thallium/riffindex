FROM python:3.12-slim
WORKDIR /app
ENV HOME=/tmp PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && patchright install --with-deps chromium \
    && chmod -R o+rx /ms-playwright \
    && rm -rf /var/lib/apt/lists/*
COPY app.py server.py ./
COPY public/ ./public/
USER 65534
EXPOSE 8080
CMD ["gunicorn","--bind","0.0.0.0:8080","--threads","4","--timeout","90","app:app"]
ARG SOURCE
LABEL org.opencontainers.image.source=$SOURCE
