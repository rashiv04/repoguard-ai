FROM golang:1.24-bookworm AS tools
RUN GOBIN=/tools go install github.com/zricethezav/gitleaks/v8@v8.24.2
RUN GOBIN=/tools go install github.com/google/osv-scanner/v2/cmd/osv-scanner@v2.0.2
FROM python:3.12-slim
ENV PYTHONPATH=/app PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 GIT_TERMINAL_PROMPT=0 GIT_LFS_SKIP_SMUDGE=1
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/* && groupadd -g 10001 app && useradd -u 10001 -g app -m app
WORKDIR /app
COPY apps/api/requirements.lock ./requirements.lock
RUN pip install --no-cache-dir -r requirements.lock && chmod +x /usr/local/lib/python3.12/site-packages/semgrep/bin/semgrep-core
COPY --from=tools /tools/gitleaks /tools/osv-scanner /usr/local/bin/
COPY apps/api/ ./
COPY tests/ /tests/
COPY pytest.ini /pytest.ini
RUN mkdir -p /data/uploads && chown -R app:app /data
USER 10001:10001
CMD ["celery","-A","repoguard.tasks:celery","worker","--loglevel=WARNING","--concurrency=1"]
