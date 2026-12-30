FROM python:3.13-slim
WORKDIR /app

# Copy requirements first so this layer is reused when only the code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
COPY templates/ templates/
COPY static/ static/

# Jenkins passes its build number here. Builds made by hand show "dev".
ARG VERSION=dev
ENV APP_VERSION=$VERSION

# Run as a normal user, not root.
USER 1000
EXPOSE 8000
# --keep-alive 0: a new connection per request, so Kubernetes can pick a pod each time.
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--threads", "4", "--keep-alive", "0", "--worker-tmp-dir", "/dev/shm", "app:create_app()"]
