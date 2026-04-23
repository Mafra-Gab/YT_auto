import json
import os
from main import XTTSProcessor

def executar_geracao():
    with open('roteiro.json', 'r', encoding='utf-8') as f:
        dados = json.load(f)
    
    project_id = dados.get('project_id')
    output_path = f"./outputs/{project_id}"
    
    # Instância única para não estourar a RAM do i3
    engine = XTTSProcessor()
    
    print(f"[*] Iniciando Geração de Áudio: {project_id}")
    engine.process_batch(dados['segments'], output_path, dados.get('speaker'))
    print(f"\n[OK] Fase 1 Concluída. Áudios em: {output_path}")
    print("[!] Valide a entonação antes de rodar o DNA Hack (.sh).")

if __name__ == "__main__":
    executar_geracao()