# TagPilot Demo Walkthrough

TikTok’s review team asks for a short video of the workflow. This folder gives you deterministic demo assets so you can screen-record the CLI without touching production data.

## Steps

1. **Create a tiny placeholder clip** (or copy a real MP4):

   ```bash
   cd /home/sasch/social
   chmod +x demo/make_blank_video.sh
   ./demo/make_blank_video.sh
   ```
   
   This writes a 2‑second black video with “TagPilot Demo” text to `demo/assets/videos/demo_clip.mp4`.

2. **Use the demo settings** (copied automatically if `config/settings.yaml` is missing):

   ```bash
   cp config/settings.demo.yaml config/settings.yaml
   ```
   
   The demo config points `paths.video_output` to `demo/assets/videos`, enables dry-run everywhere, and limits the schedule to 2 posts/day.

3. **Run the scripted walkthrough** (perfect to capture on video):

   ```bash
   cd /home/sasch/social
   chmod +x demo/run_demo.sh
   ./demo/run_demo.sh
   ```
   
   The script performs:
   - `social-pipeline refresh-trends` → pulls Google Trends + Trends24 snapshots.
   - `social-pipeline index-videos` → reads the demo metadata JSON.
   - `social-pipeline preview-matches --limit 1` → shows the best clip for the top trend.
   - `social-pipeline run-once --dry-run True` → plans exactly one upload slot (no TikTok API call required).

4. **Record the terminal** (e.g., native screen recorder or OBS) while `run_demo.sh` prints its output. That’s the video TikTok wants.

## Notes

- All demo files live under `demo/` so your production data in `/TTS/local_tts/output` stays untouched.
- The TikTok credentials in `config/settings.demo.yaml` are placeholders; the worker never tries to upload because `run_once` runs with `--dry-run`.
- Feel free to run additional commands (e.g., `social-pipeline worker --dry-run True`) if you want to showcase the scheduler loop after the scripted part.
