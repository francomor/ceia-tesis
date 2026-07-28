# API de predicción PRONOSEQ IS15d (patrón clase6: python-slim + uvicorn).
# Build (desde desarrollo/):  docker build -f serving/Dockerfile -t pronoseq-api .
# Run: el modelo y el dataset se montan como volumen, no se hornean en la imagen.
#   docker run -p 8000:8000 -v "$PWD/data:/app/data" pronoseq-api
FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN pip install --no-cache-dir uv && \
    uv export --group serving --no-dev --no-emit-project > requirements.txt && \
    pip install --no-cache-dir -r requirements.txt

COPY shared/ shared/
COPY dataset_builder/ dataset_builder/
COPY model_pipeline/ model_pipeline/
COPY serving/ serving/

EXPOSE 8000

CMD ["uvicorn", "serving.app:app", "--host", "0.0.0.0", "--port", "8000"]
