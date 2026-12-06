FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/*.py backend/
COPY frontend frontend
COPY data/fixtures.json data/fixtures.json
ENV VOXCOMPLY_STORAGE=firestore PYTHONUNBUFFERED=1
USER 65532
CMD ["sh", "-c", "exec python -m uvicorn backend.main:create_app --factory --host 0.0.0.0 --port ${PORT:-8080} --ws-max-size 8192"]
