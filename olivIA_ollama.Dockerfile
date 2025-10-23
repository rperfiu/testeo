# Imagen base oficial de Ollama
FROM ollama/ollama:latest

# Crear directorio de arranque por si no existe
RUN mkdir -p /root/.ollama/arranque

# Copiar los archivos de arranque
COPY ./Arranque_ollama/Modelfile /root/arranque/Modelfile

COPY ./Arranque_ollama/ollama_arranque.sh /root/arranque/ollama_arranque.sh

# Asegurar permisos y formato correcto
RUN sed -i 's/\r$//' /root/arranque/ollama_arranque.sh && \
    chmod +x /root/arranque/ollama_arranque.sh

# Exponer el puerto
EXPOSE 11434

# Sobrescribir el entrypoint por defecto de ollama
ENTRYPOINT ["/bin/sh", "-c"]
CMD ["/root/arranque/ollama_arranque.sh"]

