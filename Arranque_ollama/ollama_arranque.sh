#!/bin/sh
set -e

# 1️ Arranca el servidor Ollama en background
ollama serve &

# 2️ Espera unos segundos a que esté listo
sleep 5

# 3️ Descarga el modelo base
ollama pull llama3.2:3b

# 4️ Crea tu modelo personalizado
ollama create olivIA_v2 -f /root/.ollama/arranque/Modelfile

# 5️ Mantén el contenedor corriendo en foreground
wait