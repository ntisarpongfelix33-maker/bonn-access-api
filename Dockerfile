FROM python:3.13-slim
WORKDIR /srv

# Dependencies first: this layer is reused until requirements.txt changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app app
COPY db db
COPY data/sample_places.geojson data/sample_places.geojson

# Never run the service as root. A numeric id lets Kubernetes verify that.
USER 10001
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
