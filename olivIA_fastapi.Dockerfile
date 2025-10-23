# Imagen base con Python
FROM python:3.11-slim

# Crear directorio de la app
WORKDIR /app

# Crear carpeta API_FastAPI dentro del contenedor
RUN mkdir -p /app/API_FastAPI

# Copiar dependencias
COPY ./API_FastAPI/requirements.txt /app/API_FastAPI/requirements.txt

# Instalar dependencias
RUN pip install --no-cache-dir -r /app/API_FastAPI/requirements.txt

# Copiar el código de la API dentro de su carpeta
COPY ./API_FastAPI /app/API_FastAPI

# Asegurar que Python reconozca la raíz del proyecto
ENV PYTHONPATH=/app

# Exponer puerto
EXPOSE 8000

# Arranque de FastAPI (ahora sí)
CMD ["uvicorn", "API_FastAPI.main:app", "--host", "0.0.0.0", "--port", "8000"]
