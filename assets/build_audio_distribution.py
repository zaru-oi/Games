#!/usr/bin/env python3
"""Encode WAV masters as offline OGG/Vorbis files for Android distribution."""

import json
import shutil
import subprocess
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent
AUDIO = ROOT / "audio"
OGG_ROOT = AUDIO / "ogg"
MANIFEST = ROOT / "asset_manifest.json"


def main():
    encoder = shutil.which("ffmpeg")
    if not encoder:
        raise SystemExit("ffmpeg is required to build OGG/Vorbis distribution audio")

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    manifest["audio"] = [
        item for item in manifest["audio"]
        if item.get("format") != "OGG/Vorbis"
    ]

    wav_files = sorted(path for path in AUDIO.rglob("*.wav")
                       if OGG_ROOT not in path.parents)
    for source in wav_files:
        relative = source.relative_to(AUDIO)
        destination = OGG_ROOT / relative.with_suffix(".ogg")
        destination.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                encoder, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
                "-i", str(source), "-map_metadata", "-1", "-vn", "-ac", "1",
                "-c:a", "libvorbis", "-q:a", "3", str(destination)
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        with wave.open(str(source), "rb") as wav:
            sample_rate = wav.getframerate()
            channels = wav.getnchannels()
        manifest["audio"].append({
            "name": destination.name,
            "path": str(destination.relative_to(ROOT)),
            "function": f"OGG/Vorbis distribution encode of {relative.as_posix()}.",
            "format": "OGG/Vorbis",
            "sample_rate_hz": sample_rate,
            "channels": channels,
            "quality": 3,
            "source_wav": str(source.relative_to(ROOT)),
        })

    MANIFEST.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Encoded {len(wav_files)} WAV masters to OGG/Vorbis under {OGG_ROOT.relative_to(ROOT)}.")


if __name__ == "__main__":
    main()
