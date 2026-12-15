FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY ticket_service/ ./ticket_service/

EXPOSE 5001

CMD ["gunicorn", "--bind", "0.0.0.0:5001", "ticket_service.service:app"]
