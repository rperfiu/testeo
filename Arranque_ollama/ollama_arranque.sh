#!/bin/sh
set -e

echo "🚀 Iniciando servidor Ollama..."

# 1️⃣ Arranca el servidor Ollama en segundo plano
ollama serve &
OLLAMA_PID=$!

# 2️⃣ Espera unos segundos a que esté listo
echo "⏳ Esperando 10 segundos para que Ollama inicie..."
sleep 10

# 3️⃣ Descarga el modelo base
echo "⬇️  Descargando modelo base llama3.2:3b..."
ollama pull llama3.2:3b

# 4️⃣ Crea tu modelo personalizado
echo "🧠 Creando modelo personalizado olivIA_v2 desde Modelfile..."
ollama create olivIA_v2 -f /root/.ollama/arranque/Modelfile

# 5️⃣ Mantiene el contenedor corriendo en foreground
echo "📡 Servidor Ollama corriendo en primer plano..."
wait $OLLAMA_PID
