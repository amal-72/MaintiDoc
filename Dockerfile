FROM python:3.13-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HF_HOME=/models
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py catalogue.json ./
COPY agent ./agent
COPY ingestion ./ingestion
COPY rag ./rag
COPY retrieval ./retrieval
COPY vision ./vision
COPY .streamlit ./.streamlit
EXPOSE 8000 8501
CMD ["python", "-m", "uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]
