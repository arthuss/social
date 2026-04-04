import json
import os
from google import genai
from google.genai import types

def analyze_video_for_variant(video_path: str) -> dict:
    """
    Gibt das Video an Gemini weiter, um dynamisch den perfekten Schnitt und Hook-Text zu bestimmen.
    Nutzt das offizielle google-genai SDK, da das alte gemini-cli keine Videouploads am Terminal untersützt.
    Erwartet GEMINI_API_KEY in den System-Umgebungsvariablen.
    """
    
    prompt = """You are an expert TikTok/Shorts video editor, retention strategist, and music director.
Watch this video. Your goal is to maximize the first 3-second retention rate and score a perfect audio track.
1. Analyze the pacing and visual climax.
- CRITICAL RULE: If the video is 6 seconds or shorter, DO NOT trim it ("trim_start_sec": 0.0, "trim_end_sec": null). Short clips cannot be cut further. Instead, limit your action to adding a caption ("action": "add_text_only") and providing the "hook_text".
- For videos longer than 6 seconds: If the beginning is slow or boring, identify the exact second (float) where the actual action/climax starts (trim_start_sec). If the hook is great but the ending drags, identify where to cut the end.
- Propose a very short, aggressive text overlay (hook_text) that matches the visual.
2. Determine the exact visual climax timestamp in the final cut (video_climax_sec).
3. Act as a ComfyUI ACE 1.5 Audio Prompt Engineer: Write the perfect style "tags" for the new soundtrack, the BPM, the keyscale, and the point where the music's "drop" hits (audio_drop_sec).

Respond ONLY with a valid JSON object. No markdown formatting, no explanations outside the JSON.
Format:
{
  "needs_edit": true,
  "action": "trim_start" | "trim_end" | "trim_both" | "add_text_only" | "keep_original",
  "trim_start_sec": 0.0,
  "trim_end_sec": null,
  "hook_text": "Wait for it...",
  "video_climax_sec": 2.0,
  "music": {
    "tags": "Aggressive Cyberpunk Synthwave, heavy bass drop, gritty texture, fast tempo.",
    "bpm": 130,
    "keyscale": "E minor",
    "audio_drop_sec": 4.5
  },
  "reasoning": "The video is 5 seconds long, so no trim was applied. Added a text hook. Climax is at 2.0s."
}
"""

    if "GEMINI_API_KEY" not in os.environ:
        print("❌ ACHTUNG: GEMINI_API_KEY ist nicht in den Umgebungsvariablen gesetzt!")
        return {"needs_edit": False, "action": "keep_original"}

    print(f"Sende {os.path.basename(video_path)} zur Analyse an Gemini 1.5 Pro via Python SDK...")
    
    try:
        client = genai.Client()
        
        # 1. Lade das Video in die API hoch
        print("Lade Video hoch (~ paar Sekunden)...")
        uploaded_file = client.files.upload(file=video_path)
        
        # 2. Generiere den Inhalt und frage nach JSON Output
        print("Analysiere Video...")
        response = client.models.generate_content(
            model='gemini-1.5-pro',
            contents=[uploaded_file, prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
            ),
        )
        
        # 3. Aufräumen (Video auf Google Servern wieder löschen)
        client.files.delete(name=uploaded_file.name)
        
        raw_output = response.text.strip()
        decision = json.loads(raw_output)
        
        print(f"✅ Gemini Entscheidung: {decision.get('action')} (Trim Start: {decision.get('trim_start_sec', 0)}s) - Reason: {decision.get('reasoning')}")
        return decision
        
    except Exception as e:
        print(f"❌ Fehler bei der Gemini-Analyse via SDK: {e}")
        return {"needs_edit": False, "action": "keep_original"}

if __name__ == "__main__":
    # Test-Aufruf
    test_video = r"C:\Users\sasch\AUTOMATE_SOCIAL\input\product52\production\product52_production_2160X3840.mp4"
    if os.path.exists(test_video):
        analyze_video_for_variant(test_video)
