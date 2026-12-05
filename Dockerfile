FROM python:3.12-slim

ARG WITH_ARGOS=false
ENV PYTHONUNBUFFERED=1 \
    DATA_DIR=/app/data \
    HF_HOME=/app/data/models \
    ARGOS_PACKAGES_DIR=/app/data/argos

WORKDIR /app
COPY requirements.txt requirements-argos.txt ./
RUN pip install --no-cache-dir -r requirements.txt && \
    if [ "$WITH_ARGOS" = "true" ]; then \
      pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && \
      pip install --no-cache-dir -r requirements-argos.txt; \
    fi

COPY app ./app
VOLUME ["/app/data"]
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
