FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# Azure settings (endpoints, keys, deployment names) are passed in as
# environment variables at runtime: never bake .env into the image.
CMD ["python", "-m", "streamlit", "run", "app.py", \
     "--server.port=8000", "--server.address=0.0.0.0", "--server.headless=true"]
