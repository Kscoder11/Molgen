FROM python:3.12-slim
WORKDIR /srv/molgen
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libxrender1 libxext6 && rm -rf /var/lib/apt/lists/*
COPY backend/requirements*.txt backend/
RUN pip install --no-cache-dir -r backend/requirements-evaluation.txt
COPY backend backend
COPY data/1HEW.pdb data/
COPY scripts scripts
WORKDIR /srv/molgen/backend
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
