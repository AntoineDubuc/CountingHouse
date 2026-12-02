FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY console ./console
EXPOSE 8003
CMD ["uvicorn", "console.main:app", "--host", "0.0.0.0", "--port", "8003"]
