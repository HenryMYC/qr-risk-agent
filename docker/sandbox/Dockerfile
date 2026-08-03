FROM mcr.microsoft.com/playwright/python:v1.60.0-noble

USER root
WORKDIR /app
ENV PIP_NO_CACHE_DIR=1 \
    PYTHONUNBUFFERED=1

COPY sandbox_worker/requirements.txt /app/requirements.txt
RUN pip install -r /app/requirements.txt
COPY sandbox_worker /app/sandbox_worker
RUN chown -R pwuser:pwuser /app

USER pwuser
CMD ["python", "-m", "uvicorn", "sandbox_worker.app:app", "--host", "0.0.0.0", "--port", "9000", "--workers", "1"]
