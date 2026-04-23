import json
from datetime import timedelta

def gerar_srt(caminho_roteiro="roteiro.json", output_srt="roteiro.srt", speed_factor=1.1):
    with open(caminho_roteiro, 'r', encoding='utf-8') as f:
        dados = json.load(f)
    
    current_time = timedelta(seconds=0)
    with open(output_srt, 'w', encoding='utf-8') as f_out:
        for i, segment in enumerate(dados['segments']):
            text = segment['text']
            # Cálculo de duração baseado em caracteres/segundo e speed
            duration = (len(text) / 15) / speed_factor
            end_time = current_time + timedelta(seconds=duration)
            
            start_str = str(current_time)[:-3].replace('.', ',').zfill(12)
            end_str = str(end_time)[:-3].replace('.', ',').zfill(12)
            
            f_out.write(f"{i+1}\n{start_str} --> {end_str}\n{text}\n\n")
            current_time = end_time
    print(f"[*] Legenda gerada: {output_srt}")

if __name__ == "__main__":
    gerar_srt()