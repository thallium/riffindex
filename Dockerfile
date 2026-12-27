FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server.py index.html ./
USER 65534
ENV HOST=0.0.0.0
EXPOSE 8080
CMD ["python","server.py"]
ARG SOURCE
LABEL org.opencontainers.image.source=$SOURCE
