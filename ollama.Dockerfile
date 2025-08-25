FROM ollama/ollama:latest

# Descargamos el modelo en la fase de build
RUN ollama pull llama3.2:1b

# Al arrancar el contenedor, sólo sirve
CMD ["serve"]