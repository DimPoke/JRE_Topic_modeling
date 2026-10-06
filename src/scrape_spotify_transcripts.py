"""
Scraping the Joe Rogan Experience transcripts with speaker labels using SpotifyScraper.

AI usage: Claude (Anthropic) was used in September/October 2026 to:
- Brainstorm and research literature on how text can automatically be split into meaningful chunks
- Research where transcripts with speaker labels for JRE can be found
- Generate the initial code for this script
- Troubleshoot errors with pathes, encoding and API integration

The code was reviewed and adjusted by CW.
"""

import json
import csv
from pathlib import Path
import time
from spotify_scraper import SpotifyClient
import spotify_scraper.api.transcripts as T

episodes_metadata_path = Path("data/episode data/jre_episodes_clean.csv")
cookies_path = Path("env/cookies.txt")
output_dir = Path("data/raw_transcripts")
output_dir.mkdir(parents=True, exist_ok=True)

# Modyfying transcript decoding to give the full body of responses
raw_body = {}
_orig = T.decode_envelope
def _spy(body):
    raw_body["body"] = body
    return _orig(body)
T.decode_envelope = _spy

# Read episode metadata
with open(episodes_metadata_path, encoding='utf-8-sig') as f:
    episodes = list(csv.DictReader(f))

# Test first with only 5
#episodes = episodes[:5]

print(f"Fetching {len(episodes)} transcripts...")

with SpotifyClient(cookies=str(cookies_path)) as client:
    for i, ep in enumerate(episodes):
        ep_id = ep["id"].strip()
        ep_name = ep.get("name", "").strip()
        
        # Sanitize name for filename
        safe_name = "".join(c if c.isalnum() or c in " -_" else "" for c in ep_name)[:100]
        filename = f"{safe_name} - {ep_id}.json" if safe_name else f"{ep_id}.json"
        filepath = output_dir / filename
        
        if filepath.exists():
            print(f"[{i+1}/{len(episodes)}] {filename} (skipped, exists)")
            continue
        
        try:
            transcript = client.get_transcript(ep_id)
            
            # Extract speaker turns from raw body
            turns = []
            speaker = None
            for item in raw_body.get("body", {}).get("section", []):
                if "title" in item:
                    speaker = item["title"].get("title")
                else:
                    s = (item.get("text") or {}).get("sentence")
                    if s and s.get("text"):
                        turns.append({
                            "speaker": speaker,
                            "start_ms": s.get("startMs", item.get("startMs", 0)),
                            "text": s["text"]
                        })
            
            # Save episode data
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump({
                    "episode_id": ep_id,
                    "episode_name": ep_name,
                    "language": transcript.language,
                    "is_auto_generated": transcript.is_auto_generated,
                    "turns": turns
                }, f, indent=1, ensure_ascii=False)
            
            print(f"[{i+1}/{len(episodes)}] {filename} DONE")
        
        except Exception as e:
            print(f"[{i+1}/{len(episodes)}] {filename} ERROR {type(e).__name__}: {e}")
        
        # Rate limit
        time.sleep(0.01)

print(f"\nDone. Transcripts saved to {output_dir}")