FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY audit_proxy.py bio_screen_hook.py ./

USER 65532:65532
EXPOSE 8000
CMD ["uvicorn", "audit_proxy:app", "--host", "0.0.0.0", "--port", "8000"]
