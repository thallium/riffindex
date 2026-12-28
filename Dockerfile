FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py server.py ./
COPY public/ ./public/
USER 65534
EXPOSE 8080
CMD ["gunicorn","--bind","0.0.0.0:8080","--threads","4","--timeout","90","app:app"]
ARG SOURCE
LABEL org.opencontainers.image.source=$SOURCE
