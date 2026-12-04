FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN groupadd -g 10001 app && useradd -u 10001 -g app -m app
WORKDIR /app
COPY apps/api/requirements.lock ./requirements.lock
RUN pip install --no-cache-dir -r requirements.lock
COPY apps/api/ ./
RUN mkdir -p /data/uploads && chown -R app:app /data
USER 10001:10001
EXPOSE 8000
CMD ["uvicorn","repoguard.main:app","--host","0.0.0.0","--port","8000"]
