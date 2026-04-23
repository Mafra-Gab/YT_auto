#!/bin/bash
# CONFIGURAÇÕES
PROJECT_NAME=$1
INPUT_DIR="./outputs/$PROJECT_NAME"
OUTPUT_FILE="./outputs/${PROJECT_NAME}_FINAL.wav"
LIST_FILE="lista_ffmpeg.txt"

# 1. GERAÇÃO DE DNA RANDÔMICO (Evasão de Assinatura)
# Variação de 1.03 a 1.07 para quebrar padrões de detecção neuronal
DYNAMIC_SPEED=$(python3 -c "import random; print(round(random.uniform(1.03, 1.07), 3))")

echo "[*] Montando DNA: $PROJECT_NAME | Speed: ${DYNAMIC_SPEED}x"

# 2. CONSTRUÇÃO DA LISTA (Ordem Alfabética Rígida)
> "$LIST_FILE"
for f in $(ls "$INPUT_DIR"/*.wav | sort); do
    echo "file '$f'" >> "$LIST_FILE"
done

# 3. PROCESSAMENTO DE SINAL (SINGLE PASS)
# - ar 44100: Garante consistência antes do mix
# - loudnorm: Normaliza para o padrão de transmissão do YouTube (-14 LUFS)
# - atempo: Aplica o deslocamento de tempo único deste projeto
ffmpeg -f concat -safe 0 -i "$LIST_FILE" \
    -filter_complex "arate=44100,atempo=${DYNAMIC_SPEED},loudnorm=I=-14:LRA=7:TP=-1.5" \
    -c:a pcm_s16le \
    -y "$OUTPUT_FILE"

# 4. LIMPEZA
rm "$LIST_FILE"

echo "[OK] Áudio pronto para Muxing: $OUTPUT_FILE"