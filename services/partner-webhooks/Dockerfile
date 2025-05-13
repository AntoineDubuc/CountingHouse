FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY webhooks ./webhooks
EXPOSE 8002
CMD ["uvicorn", "webhooks.main:app", "--host", "0.0.0.0", "--port", "8002"]
