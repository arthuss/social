import os
import time
import shutil
from pathlib import Path

# Module imports
try:
    from .db import get_connection, get_next_candidate
    from .gemini_analyzer import analyze_video_for_variant
    from .comfyui_music_client import generate_music
    from .variant_builder import build_retention_fix_variant
    from .audio_mixer import sync_and_blend_audio
except ImportError:
    from db import get_connection, get_next_candidate
    from gemini_analyzer import analyze_video_for_variant
    from comfyui_music_client import generate_music
    from variant_builder import build_retention_fix_variant
    from audio_mixer import sync_and_blend_audio


INPUT_DIR = r"C:\Users\sasch\AUTOMATE_SOCIAL\input"
PRODUCTS_DIR = r"C:\Users\sasch\AUTOMATE_SOCIAL\products"
READY_DIR = r"C:\Users\sasch\AUTOMATE_SOCIAL\social\data\ready_to_post"
TEMP_DIR = r"C:\Users\sasch\AUTOMATE_SOCIAL\social\data\temp"

def setup_directories():
    os.makedirs(READY_DIR, exist_ok=True)
    os.makedirs(TEMP_DIR, exist_ok=True)

def update_asset_status(product_id, status):
    """Markiert das Video in der DB z.B. als 'prepared'."""
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE assets SET status = ? WHERE product_id = ?", (status, product_id))
    conn.commit()
    conn.close()

def get_video_path(product_id, asset_type):
    """Sucht den echten Videopfad basierend auf Typ (Hype vs. Wallpaper)."""
    base_dir = INPUT_DIR if asset_type == 'hype' else PRODUCTS_DIR
    
    # Produktions-Video Pfad erraten (meistens unter production/)
    prod_video = os.path.join(base_dir, product_id, "production", f"{product_id}_production_2160X3840.mp4")
    if os.path.exists(prod_video):
        return prod_video
        
    return None

def process_next_asset():
    """
    Der Main Workflow:
    1. Holt nächstes neu hinzuzufügendes Asset aus der DB
    2. Analysiert es via AI (Gemini)
    3. Generiert passende Musik (ComfyUI)
    4. Schneidet & beschriftet das Bild (FFmpeg)
    5. Bezieht das Audio passgenau darunter (FFmpeg)
    6. Legt das File + Meta in den 'ready_to_post' Ordner für n8n
    """
    candidate = get_next_candidate()
    
    if not candidate:
        print("Keine neuen Assets in der Queue gefunden. Warte...")
        return False
        
    product_id = candidate['product_id']
    asset_type = candidate['asset_type']
    
    print(f"\n🚀 Starte Pipeline für: {product_id} (Typ: {asset_type})")
    
    # 1. Pfad ermitteln
    video_path = get_video_path(product_id, asset_type)
    if not video_path:
        print(f"❌ Konnte Videodatei für {product_id} nicht finden. Überspringe...")
        update_asset_status(product_id, 'file_missing')
        return True
        
    print(f"🎬 Original-Video: {video_path}")
    
    # 2. Video von Gemini analysieren lassen
    print("🧠 Sende Video an Gemini Analyzer...")
    analysis = analyze_video_for_variant(video_path)
    
    music_params = analysis.get("music", {
        "tags": "Dark synthwave instrumental, punchy bass, cinematic flow.",
        "bpm": 120,
        "keyscale": "C minor",
        "audio_drop_sec": 2.0
    })
    
    video_climax_sec = analysis.get("video_climax_sec", 2.0)
    hook_text = analysis.get("hook_text", "") if asset_type == 'hype' else ""
    
    # 3. ComfyUI ACE 1.5 Soundtrack generieren
    print(f"🎵 Generiere massgeschneiderten ACE-Soundtrack ({music_params.get('bpm', 120)} BPM)...")
    music_output_filename = f"{product_id}_track.mp3"
    music_path = generate_music(
        tags=music_params.get("tags", "Epic trailer music"),
        lyrics="Instrumental",
        bpm=music_params.get("bpm", 120),
        keyscale=music_params.get("keyscale", "C minor"),
        duration_sec=30,
        output_filename=music_output_filename
    )
    
    if not music_path or not os.path.exists(music_path):
        print("❌ Musik konnte nicht generiert werden. Abbruch für dieses Asset.")
        return True
        
    # 4. Video Rendern (Retention Fix / Text)
    print("✂️ Baue visuelle Variante in FFmpeg...")
    temp_video = os.path.join(TEMP_DIR, f"{product_id}_visual_only.mp4")
    visual_success = build_retention_fix_variant(
        input_video_path=video_path,
        output_video_path=temp_video,
        trim_start_sec=analysis.get("trim_start_sec", 0.0),
        trim_end_sec=analysis.get("trim_end_sec"),
        hook_text=hook_text
    )
    
    if not visual_success:
        print("❌ Visueller Schnitt fehlgeschlagen.")
        return True
        
    # 5. Audio einmischen und exakt synchronisieren
    print("🎛️ Mische Audio passgenau unter das Video...")
    final_video = os.path.join(READY_DIR, f"{product_id}_final_social.mp4")
    
    audio_success = sync_and_blend_audio(
        input_video_path=temp_video,
        music_path=music_path,
        output_video_path=final_video,
        video_climax_sec=video_climax_sec,
        audio_drop_sec=music_params.get("audio_drop_sec", 2.0),
        sfx_volume=0.3,
        music_volume=1.0
    )
    
    if audio_success:
        print(f"🎉 Asset {product_id} erfolgreich assembliert!")
        base_dir = INPUT_DIR if asset_type == 'hype' else PRODUCTS_DIR
        meta_src = os.path.join(base_dir, product_id, "metadata.json")
        if os.path.exists(meta_src):
            shutil.copy(meta_src, os.path.join(READY_DIR, f"{product_id}_metadata.json"))
            
        update_asset_status(product_id, 'prepared')
    else:
        print("❌ Audio-Mischen fehlgeschlagen.")
        
    if os.path.exists(temp_video):
        os.remove(temp_video)
        
    return True

def run_loop():
    setup_directories()
    print("========================================")
    print("🤖 SOCIAL AUTOMATION PIPELINE GESTARTET 🤖")
    print("========================================")
    
    while True:
        try:
            ran_asset = process_next_asset()
            if not ran_asset:
                print("Warte 60 Sekunden...")
                time.sleep(60)
            else:
                print("⏳ Kurze Abkühlphase (5s) vorm nächsten Asset...")
                time.sleep(5)
                
        except KeyboardInterrupt:
            print("\nLoop manuell beendet.")
            break
        except Exception as e:
            print(f"\n❌ Fehler in der Loop: {e}")
            time.sleep(10)

if __name__ == "__main__":
    # Einen einzigen Durchlauf testen:
    setup_directories()
    process_next_asset()
