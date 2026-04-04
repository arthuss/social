import os
import subprocess
from pathlib import Path

def build_retention_fix_variant(
    input_video_path: str, 
    output_video_path: str, 
    trim_start_sec: float = 0.0, 
    trim_end_sec: float = None,
    hook_text: str = "",
    font_size: int = 80
):
    """
    FFmpeg Rezept: "Retention Fixer"
    """
    
    os.makedirs(os.path.dirname(output_video_path), exist_ok=True)

    # 1. Optionale Sicherheitsprüfung der Länge (Falls <= 6 Sek -> Kein Trim)
    try:
        duration_cmd = [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", input_video_path
        ]
        duration_str = subprocess.check_output(duration_cmd).decode('utf-8').strip()
        duration = float(duration_str)
        if duration <= 6.0:
            print(f"⚠️ Video ist mit {duration:.1f}s <= 6s. Ignoriere Trim-Parameter und wende nur Text-Aufgabe an.")
            trim_start_sec = 0.0
            trim_end_sec = None
    except Exception as e:
        print(f"⚠️ Konnte Dauer nicht vorab prüfen: {e}")
    
    cmd = ["ffmpeg", "-y"]
    
    if trim_start_sec and float(trim_start_sec) > 0:
        cmd.extend(["-ss", str(trim_start_sec)])
    
    cmd.extend(["-i", input_video_path])
    
    if trim_end_sec and float(trim_end_sec) > 0:
        cmd.extend(["-to", str(trim_end_sec)])
    
    # Text Overlay nur setzen, wenn hook_text vorhanden ist
    if hook_text:
        escaped_text = hook_text.replace("'", "\\'").replace(":", "\\:")
        
        # Windows-Pfadsyntax für FFmpeg fontfile fixen (Escape-Hölle)
        # Arial als Standardschriftart für das Overlay
        drawtext_filter = (
            f"drawtext=fontfile='C\\\\\\\\Windows\\\\\\\\Fonts\\\\\\\\arial.ttf':text='{escaped_text}':"
            f"fontcolor=white:fontsize={font_size}:"
            f"x=(w-text_w)/2:y=(h-text_h)/4:"
            f"box=1:boxcolor=black@0.5:boxborderw=20"
        )
        cmd.extend(["-vf", drawtext_filter])
    
    # Video Kodierung
    cmd.extend([
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23"
    ])
    
    # Audio entweder kopieren oder re-encodieren, wenn Trim End gesetzt ist
    # Wenn wir -ss und -to verwenden, ist copy bei mp4 manchmal zickig, 
    # aber für einfache Trims reicht oft -c:a copy. (Wir forcieren aac für Sicherheit bei Start/End Cuts)
    cmd.extend(["-c:a", "aac", "-b:a", "192k"])
    
    cmd.append(output_video_path)
    
    print(f"Running FFmpeg: {' '.join(cmd)}")
    
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        print(f"✅ Variante erfolgreich erstellt: {output_video_path}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Fehler beim Rendern:\n{e.stderr.decode('utf-8')}")
        return False

if __name__ == "__main__":
    print("Starte Dummy-Testlauf für product52...")
    build_retention_fix_variant(
        input_video_path=r"C:\Users\sasch\AUTOMATE_SOCIAL\input\product52\production\product52_production_2160X3840.mp4",
        output_video_path=r"C:\Users\sasch\AUTOMATE_SOCIAL\social\data\variants\product52_retention_fix.mp4",
        trim_start_sec=2.5,
        hook_text="Wait for it... 🤯"
    )
