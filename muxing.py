import subprocess
import os

def executar_muxing_final():
    # Parâmetros manuais - altere conforme o projeto
    project_id = "short_camomila_001"
    video_raw = "factory/01_raw/video_base.mp4"
    template = "assets/molduras/iphone_template.png"
    audio_final = f"./outputs/{project_id}_FINAL.wav"
    srt_path = "roteiro.srt"
    
    output = f"./outputs/{project_id}_DISTRO.mp4"

    # Filtro Complexo: Espelhamento (Evasão) + Overlay + Legenda
    # Force_style Alignment=2 centraliza na parte inferior
    subtitle_style = "force_style='Alignment=2,FontSize=18,PrimaryColour=&H0000FFFF,BorderStyle=1,Outline=2'"
    
    cmd = [
        "ffmpeg", "-i", template, "-i", video_raw, "-i", audio_final,
        "-filter_complex", 
        f"[1:v]hflip,scale=1080:-1[v_mirror]; [0:v][v_mirror]overlay=(main_w-overlay_w)/2:(main_h-overlay_h)/2,subtitles={srt_path}:{subtitle_style}[v_out]",
        "-map", "[v_out]", "-map 2:a",
        "-c:v", "libx264", "-preset", "superfast", "-crf", "22",
        "-c:a", "aac", "-b:a", "192k", "-y", output
    ]

    print(f"[*] Iniciando Muxing Final do projeto: {project_id}")
    subprocess.run(cmd, check=True)
    print(f"[OK] Vídeo renderizado: {output}")

if __name__ == "__main__":
    executar_muxing_final()