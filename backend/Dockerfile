FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl gcc libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install CPU-only torch FIRST via the pytorch CPU index (much smaller than
# the default CUDA bundle which crashes the Docker engine / WSL2 on low RAM).
# sentence-transformers pulls torch as a dependency; pinning torch here
# means pip resolves the already-installed CPU build instead of CUDA torch.
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.5.1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && python -m spacy download en_core_web_sm

COPY . .

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
