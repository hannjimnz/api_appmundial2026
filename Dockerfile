# Si marca error con esta versión, probar con otra
FROM python:3.11-slim  
#REVISAR VERSION 

WORKDIR /usr/src/app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Copiar el entorno virtual con las librerías nativas ya instaladas desde la etapa de construcción
COPY --from=builder /usr/src/app/venv /usr/src/app/venv
ENV PATH="/usr/src/app/venv/bin:$PATH"

# Copiar todo el código fuente de tu aplicación FastAPI
COPY requeriments.txt .

# Exponer el puerto por defecto que utiliza Uvicorn para FastAPI, Sumar el número de lista
# Uvicorn es la interfaz de la puerta de enlace (Gateway) del servidor asíncrono. 
EXPOSE 8000
#CAMBIARLO AL NUMERO DE LISTA DE ALGUNA 
# Comando para arrancar el servidor asíncrono Uvicorn en producción
# Se configuran 'workers' para manejar múltiples solicitudes en paralelo de forma eficiente
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]