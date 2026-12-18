FROM python:3.12-slim

WORKDIR /app

# Install system dependencies required for building some python packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install dependencies
# We do this before copying the rest of the code to leverage Docker layer caching
COPY requirements.txt .
COPY vendor/indictranstoolkit ./vendor/indictranstoolkit
RUN python -m pip install --no-cache-dir --upgrade "pip>=26.3.1,<27" \
    && python -m pip install --no-cache-dir --default-timeout=900 --retries=10 \
    "setuptools>=84.1.0" wheel Cython packaging
# CPU is the default for local/single-host use; GPU Compose opts into CUDA.
ARG TORCH_BACKEND=cpu
RUN if [ "$TORCH_BACKEND" = cpu ]; then \
      pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu "torch==2.13.0"; \
    elif [ "$TORCH_BACKEND" = cuda ]; then \
      pip install --no-cache-dir "torch==2.13.0"; \
    else echo "TORCH_BACKEND must be cpu or cuda"; exit 2; fi
RUN pip install --no-cache-dir --default-timeout=900 --retries=10 \
    --no-build-isolation -r requirements.txt

# Pre-download the SpaCy NER model
RUN python -m spacy download en_core_web_sm

# Translation models download at startup into the mounted hf-cache volume.
# HF_TOKEN is supplied at runtime only; never persist credentials in image layers.

# Copy the rest of the application code
COPY . .

COPY indictrans/LICENSE ./LICENSE

# Expose the API port
EXPOSE 5001

# Start the FastAPI server — single worker (models are RAM-heavy)
CMD ["uvicorn", "backend_server:app", "--host", "0.0.0.0", "--port", "5001", "--workers", "1", "--timeout-keep-alive", "120"]
