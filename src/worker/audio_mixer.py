import os
import subprocess

def sync_and_blend_audio(
    input_video_path: str,
    music_path: str,
    output_video_path: str,
    video_climax_sec: float,
    audio_drop_sec: float,
    sfx_volume: float = 0.3,
    music_volume: float = 0.8
):
    """
    Mischt das Original-Audio (SFX leiser) mit einem Musik-Track.
    Richtet den Beat-Drop (audio_drop_sec) exakt am visuellen Höhepunkt (video_climax_sec) aus.
    """
    os.makedirs(os.path.dirname(output_video_path), exist_ok=True)

    cmd = ["ffmpeg", "-y"]
    
    # Differenz zwischen visuellem Climax und Audio-Drop berechnen
    time_diff = video_climax_sec - audio_drop_sec
    
    if time_diff >= 0:
        # Video-Climax kommt SPÄTER als der Audio-Drop.
        # Wir müssen die Musik um time_diff VERZÖGERN (adelay).
        delay_ms = int(time_diff * 1000)
        
        cmd.extend(["-i", input_video_path])
        cmd.extend(["-i", music_path])
        
        # Audio Filter Complex für Verzögerung und Lautstärke
        # [0:a] ist Original-Video Audio. [1:a] ist Musik.
        # amix=inputs=2:duration=first beendet das Video nach der Video-Länge.
        filter_complex = (
            f"[0:a]volume={sfx_volume}[sfx];"
            f"[1:a]volume={music_volume},adelay={delay_ms}|{delay_ms}[music];"
            f"[sfx][music]amix=inputs=2:duration=first:dropout_transition=2[aout]"
        )
    else:
        # Video-Climax kommt FRÜHER als der Audio-Drop.
        # Wir müssen die Musik um abs(time_diff) VORSPULEN (abschneiden).
        trim_sec = abs(time_diff)
        
        cmd.extend(["-i", input_video_path])
        cmd.extend(["-ss", str(trim_sec), "-i", music_path])
        
        # Filter Complex (ohne Delay, da Musik ja vorher schon beschnitten wurde durch -ss beim Input)
        filter_complex = (
            f"[0:a]volume={sfx_volume}[sfx];"
            f"[1:a]volume={music_volume}[music];"
            f"[sfx][music]amix=inputs=2:duration=first:dropout_transition=2[aout]"
        )

    cmd.extend(["-filter_complex", filter_complex])
    
    # Video unberührt lassen, nur neues Audio mappen
    cmd.extend([
        "-map", "0:v",
        "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "192k",
        output_video_path
    ])

    print(f"Running Audio Sync Mix: {' '.join(cmd)}")
    
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        print(f"✅ Audio-Mix erfolgreich erstellt: {output_video_path}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Fehler beim Audio-Mix:\n{e.stderr.decode('utf-8')}")
        return False

# Beispiel-Aufruf
if __name__ == "__main__":
    pass
