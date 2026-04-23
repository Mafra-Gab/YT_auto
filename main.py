import os
import re
import gc
import time
import json
import subprocess
import torch
from TTS.api import TTS

class XTTSProcessor:
    def __init__(self):
        self.model_name = "tts_models/multilingual/multi-dataset/xtts_v2"
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
        print(f"[*] Inicializando Motor XTTS v2 [{self.device}]...")
        self.tts = TTS(self.model_name).to(self.device)
        
        try:
            # Acesso direto via synthesizer para mapear a 'estante' de vozes
            self.available_speakers = list(self.tts.synthesizer.tts_model.speaker_manager.speakers.keys())
            print(f"[*] {len(self.available_speakers)} vozes padrão detectadas.")
        except Exception:
            self.available_speakers = []
            print("[!] Aviso: Lista de vozes internas inacessível. Use arquivos .wav.")
        print(f"[*] Vozes disponíveis: {self.available_speakers}")
        print(f"[*] {len(self.available_speakers)} vozes carregadas com sucesso.")

    def smart_chunks(self, text, max_len=250, overlap=40):
        """Divide texto em chunks respeitando pontuações e palavras."""
        if len(text) <= max_len:
            return [text]

        chunks = []
        start = 0
        while start < len(text):
            end = start + max_len
            if end < len(text):
                # Prioriza quebra em pontuação
                idx = max(
                    text.rfind('.', start, end),
                    text.rfind('!', start, end),
                    text.rfind('?', start, end)
                )
                if idx == -1 or idx <= start:
                    # Se não achou pontuação, quebra no espaço
                    idx = text.rfind(' ', start, end)
                if idx != -1 and idx > start:
                    end = idx + 1

            chunk = text[start:end].strip()
            if chunk: 
                chunks.append(chunk)
            
            # Avança com overlap para não perder contexto
            start = end - overlap
            if start < 0: 
                start = 0
                
            # Ajusta para próximo espaço após o overlap
            idx_space = text.find(' ', start)
            if idx_space != -1 and idx_space < end + overlap:
                start = idx_space
                
            if start >= len(text) or (end >= len(text)):
                break
                
        return chunks

    def normalize_text(self, text):
        if not text:
            return ""
        
        # 1. Remove caracteres especiais de formatação
        text = re.sub(r'[*_#\-\\]', ' ', text)
        
        # 2. TRATAMENTO DE PONTUAÇÃO (Onde estava o erro)
        # Substitui reticências por um ponto único e limar espaços extras
        # O XTTS lê "ponto" quando o ponto está isolado (ex: "palavra .")
        text = text.replace("...", ".") 
        
        # 3. Garante que não existam espaços ANTES da pontuação
        text = re.sub(r'\s+([.!?,])', r'\1', text)
        
        # 4. Garante que exista exatamente UM espaço APÓS a pontuação
        text = re.sub(r'([.!?,])(?=[^\s])', r'\1 ', text)
        
        # 5. Limpeza final de espaços duplos
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text

    def maintenance(self):
        if self.device == "cuda":
            torch.cuda.empty_cache()
        gc.collect()
        time.sleep(0.5 if self.device == "cpu" else 0.1)

    def process_script(self, task, output_dir, speaker_ref):
        os.makedirs(output_dir, exist_ok=True)
        final_out_path = os.path.join(output_dir, f"{task['id']}.wav")

        # 1. Normalização e Validação
        clean_text = self.normalize_text(task.get('text', ''))
        if not clean_text:
            return {"id": task.get('id'), "status": "empty_text"}
        
        # 2. Lógica de Chunking para Estabilidade (Bypass do limite de contexto do modelo)
        chunks = self.smart_chunks(clean_text, max_len=250)  # 250 para margem de segurança no i3
        temp_files = []

        try:
            is_wav = isinstance(speaker_ref, str) and speaker_ref.lower().endswith(".wav")
            
            for i, chunk in enumerate(chunks):
                chunk_path = os.path.join(output_dir, f"tmp_{task['id']}_{i}.wav")
                
                print(f"[*] Sintetizando Parte {i+1}/{len(chunks)} do ID {task['id']}...")
                with torch.inference_mode():
                    self.tts.tts_to_file(
                        text=chunk,
                        speaker_wav=speaker_ref if is_wav else None,
                        speaker=None if is_wav else speaker_ref,
                        language="pt",
                        file_path=chunk_path,
                        speed=1.1
                    )
                temp_files.append(chunk_path)
                self.maintenance()

            # 3. Concatenação de Emergência (Se houver chunks)
            if len(temp_files) > 1:
                # Usa FFmpeg para unir os pedaços sem re-encodagem (copy)
                concat_list = os.path.join(output_dir, "concat_list.txt")
                with open(concat_list, "w") as f:
                    for tf in temp_files:
                        f.write(f"file '{os.path.abspath(tf)}'\n")
                
                # Usando subprocess.run (mais limpo que os.system)
                subprocess.run([
                    "ffmpeg", "-f", "concat", "-safe", "0", 
                    "-i", concat_list, "-c", "copy", "-y", final_out_path
                ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
                
                os.remove(concat_list)
                # Limpa temporários
                for tf in temp_files:
                    if os.path.exists(tf):
                        os.remove(tf)
            else:
                os.rename(temp_files[0], final_out_path)

            # 4. Auditoria de Saída
            if not os.path.exists(final_out_path) or os.path.getsize(final_out_path) < 1000:
                raise RuntimeError("Integridade de áudio violada (arquivo muito pequeno ou inexistente).")

            return {"id": task['id'], "status": "ok", "path": final_out_path}

        except Exception as e:
            # Limpeza de emergência em caso de erro
            for tf in temp_files:
                if os.path.exists(tf):
                    try:
                        os.remove(tf)
                    except:
                        pass
            print(f"[CRITICAL ERROR] {task.get('id')}: {str(e)}")
            return {"id": task.get('id'), "status": "error", "message": str(e)}

    def process_batch(self, task_list, output_dir, speaker_ref):
        """Orquestra o processamento de múltiplos segmentos em lote."""
        results = []
        for task in task_list:
            print(f"[*] Processando segmento: {task['id']}...")
            res = self.process_script(task, output_dir, speaker_ref)
            results.append(res)
        return results