import json
import urllib.request
import urllib.parse
import time
import os
from pathlib import Path

COMFYUI_URL = "http://127.0.0.1:8188"
TEMPLATE_PATH = r"C:\Users\sasch\AUTOMATE_SOCIAL\audio_ace_step_1_5_checkpoint.json"
OUTPUT_DIR = r"C:\Users\sasch\AUTOMATE_SOCIAL\social\data\music"

def get_template():
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def queue_prompt(prompt):
    p = {"prompt": prompt}
    data = json.dumps(p).encode('utf-8')
    req = urllib.request.Request(f"{COMFYUI_URL}/prompt", data=data)
    req.add_header('Content-Type', 'application/json')
    response = urllib.request.urlopen(req)
    return json.loads(response.read())

def get_history(prompt_id):
    req = urllib.request.Request(f"{COMFYUI_URL}/history/{prompt_id}")
    response = urllib.request.urlopen(req)
    return json.loads(response.read())

def download_audio(filename, subfolder, folder_type, save_path):
    # ComfyUI View API: /view?filename=...&subfolder=...&type=output
    url = f"{COMFYUI_URL}/view?filename={urllib.parse.quote(filename)}&type={folder_type}"
    if subfolder:
        url += f"&subfolder={urllib.parse.quote(subfolder)}"
    
    req = urllib.request.Request(url)
    response = urllib.request.urlopen(req)
    
    with open(save_path, "wb") as f:
        f.write(response.read())
    return save_path

def generate_music(
    tags: str, 
    lyrics: str = "Instrumental", 
    bpm: int = 120, 
    keyscale: str = "E minor",
    duration_sec: int = 30,
    output_filename: str = "generated_track.mp3"
):
    """
    Sendet einen dynamischen Prompt an ComfyUI, wartet auf das MP3-Rendering und lädt 
    die fertige Datei automatisch in unseren lokalen Data-Ordner herunter.
    """
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # 1. Template laden
    prompt = get_template()

    # 2. Werte überschreiben (Node 94 für ACE Step Configuration)
    node_94 = prompt["94"]["inputs"]
    node_94["tags"] = tags
    node_94["lyrics"] = lyrics
    node_94["bpm"] = bpm
    node_94["keyscale"] = keyscale
    node_94["duration"] = duration_sec
    
    # Optional: Zufälligen Seed setzen, damit es immer neu klingt
    import random
    node_94["seed"] = random.randint(1, 99999999)
    prompt["3"]["inputs"]["seed"] = random.randint(1, 99999999)

    # 3. Audio-Länge in Sekunden anpassen (Node 98 ist das leere Latent Audio)
    prompt["98"]["inputs"]["seconds"] = duration_sec

    # 4. Job abschicken
    print(f"Sende Musik-Generierungs-Auftrag an ComfyUI... (BPM: {bpm}, Dauer: {duration_sec}s)")
    queue_result = queue_prompt(prompt)
    prompt_id = queue_result["prompt_id"]

    # 5. Polling: Warten bis ComfyUI fertig ist
    print(f"Warte auf Abschluss (Prompt ID: {prompt_id})...")
    while True:
        history = get_history(prompt_id)
        if prompt_id in history:
            # Job ist fertig, wir holen die Datei-Infos
            outputs = history[prompt_id].get("outputs", {})
            
            # Node 104 ist der "SaveAudioMP3" Node
            if "104" in outputs and "audio" in outputs["104"]:
                audio_info = outputs["104"]["audio"][0]
                filename = audio_info["filename"]
                subfolder = audio_info.get("subfolder", "")
                folder_type = audio_info.get("type", "output")
                
                # Datei herunterladen
                save_path = os.path.join(OUTPUT_DIR, output_filename)
                print(f"Lade fertigen Track herunter: {save_path}")
                download_audio(filename, subfolder, folder_type, save_path)
                return save_path
            else:
                print("❌ Keine Audio-Outputs im ComfyUI History Object gefunden.")
                return None
        
        # 2 Sekunden warten, dann erneut fragen
        time.sleep(2)

if __name__ == "__main__":
    # Test-Aufruf
    # Stelle sicher, dass ComfyUI auf Port 8188 gestartet ist!
    # 
    # generate_music(
    #     tags="Aggressive Cyberpunk Synthwave, heavy low end, gritty texture, high-tech action sequence.",
    #     lyrics="Instrumental",
    #     bpm=130,
    #     keyscale="C minor",
    #     duration_sec=30,
    #     output_filename="test_cyberpunk_action.mp3"
    # )
    pass
