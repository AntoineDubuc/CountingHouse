FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY portal ./portal
EXPOSE 8001
CMD ["uvicorn", "portal.main:app", "--host", "0.0.0.0", "--port", "8001"]
