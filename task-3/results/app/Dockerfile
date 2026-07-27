FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY export_table.py .

# Непривилегированный пользователь.
RUN useradd -m appuser
USER appuser

ENTRYPOINT ["python", "export_table.py"]
