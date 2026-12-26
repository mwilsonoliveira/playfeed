FROM python:3.12-slim
WORKDIR /app
COPY apps/api/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY apps/api/playfeed ./playfeed
COPY apps/api/sources.json .
ENV PLAYFEED_DB_PATH=/data/playfeed.sqlite
RUN mkdir /data && chown -R 10001:10001 /data /app
USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "playfeed.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
