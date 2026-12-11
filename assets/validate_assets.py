#!/usr/bin/env python3
"""Validate manifest coverage, pixel PNGs, and offline audio deliverables."""

import array
import json
import shutil
import struct
import subprocess
import wave
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MANIFEST_PATH = ROOT / "asset_manifest.json"


def read_png(path):
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path}: invalid PNG signature")
    offset = 8
    compressed = bytearray()
    width = height = bit_depth = color_type = None
    saw_end = False
    while offset < len(data):
        size = struct.unpack(">I", data[offset:offset + 4])[0]
        kind = data[offset + 4:offset + 8]
        payload = data[offset + 8:offset + 8 + size]
        crc = struct.unpack(">I", data[offset + 8 + size:offset + 12 + size])[0]
        if zlib.crc32(kind + payload) & 0xFFFFFFFF != crc:
            raise ValueError(f"{path}: CRC mismatch in {kind.decode('ascii', 'replace')}")
        offset += size + 12
        if kind == b"IHDR":
            width, height, bit_depth, color_type, compression, filtering, interlace = struct.unpack(
                ">IIBBBBB", payload
            )
            if (compression, filtering, interlace) != (0, 0, 0):
                raise ValueError(f"{path}: unsupported PNG encoding")
        elif kind == b"IDAT":
            compressed.extend(payload)
        elif kind == b"IEND":
            saw_end = True
            break
    if not saw_end or (bit_depth, color_type) != (8, 6):
        raise ValueError(f"{path}: expected an 8-bit RGBA PNG")
    raw = zlib.decompress(compressed)
    stride = width * 4
    if len(raw) != height * (stride + 1):
        raise ValueError(f"{path}: decoded PNG size does not match IHDR")
    alpha_min, alpha_max = 255, 0
    for y in range(height):
        row = y * (stride + 1)
        if raw[row] != 0:
            raise ValueError(f"{path}: expected unfiltered pixel rows")
        for x in range(width):
            alpha = raw[row + 1 + x * 4 + 3]
            alpha_min = min(alpha_min, alpha)
            alpha_max = max(alpha_max, alpha)
    return width, height, alpha_min, alpha_max


def validate():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    games = manifest["games"]
    if len(games) != 17 or len({game["id"] for game in games}) != 17:
        raise ValueError("Expected 17 unique game entries")
    if len(manifest["common"]) != 3 or len(manifest["animations"]) != 9:
        raise ValueError("Unexpected shared visual asset coverage")

    all_assets = (
        [asset for game in games for asset in game["assets"]]
        + manifest["common"]
        + manifest["animations"]
        + manifest["audio"]
    )
    paths = [asset["path"] for asset in all_assets]
    if len(paths) != len(set(paths)):
        raise ValueError("Manifest contains duplicate asset paths")
    if len(manifest["audio"]) != 76:
        raise ValueError("Expected 38 WAV masters and 38 OGG/Vorbis distribution files")

    image_count = 0
    for game in games:
        if len(game["assets"]) != 5:
            raise ValueError(f"{game['id']}: expected icon, cover, background, sprite, and spritesheet")
        for asset in game["assets"]:
            path = ROOT / asset["path"]
            if not path.is_file():
                raise FileNotFoundError(path)
            width, height, alpha_min, alpha_max = read_png(path)
            expected = tuple(map(int, asset["dimensions"].split("x")))
            if (width, height) != expected:
                raise ValueError(f"{path}: expected {expected}, found {(width, height)}")
            if "_icon.png" in path.name or "_sprite_" in path.name:
                if alpha_min != 0 or alpha_max != 255:
                    raise ValueError(f"{path}: expected working transparent sprite alpha")
            if "_cover.png" in path.name or "_background_" in path.name:
                if alpha_min != 255:
                    raise ValueError(f"{path}: cover/background must be opaque")
            if "spritesheet" in path.name and (width, height) != (256, 64):
                raise ValueError(f"{path}: expected four horizontal 64x64 frames")
            image_count += 1

    for asset in manifest["common"] + manifest["animations"]:
        path = ROOT / asset["path"]
        if not path.is_file():
            raise FileNotFoundError(path)
        width, height, _, _ = read_png(path)
        expected = tuple(map(int, asset["dimensions"].split("x")))
        if (width, height) != expected:
            raise ValueError(f"{path}: expected {expected}, found {(width, height)}")
        if asset in manifest["animations"] and (
            asset.get("frame_count") != 4 or asset.get("frame_size") != "64x64"
        ):
            raise ValueError(f"{path}: invalid shared animation frame metadata")
        image_count += 1

    wav_assets = [asset for asset in manifest["audio"] if asset["format"] == "WAV"]
    ogg_assets = [asset for asset in manifest["audio"] if asset["format"] == "OGG/Vorbis"]
    if len(wav_assets) != 38 or len(ogg_assets) != 38:
        raise ValueError("Audio manifest must contain 38 WAV masters and 38 OGG encodes")
    wav_by_path = {asset["path"]: asset for asset in wav_assets}

    for asset in wav_assets:
        path = ROOT / asset["path"]
        with wave.open(str(path), "rb") as wav:
            channels, width, rate, frames = (
                wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getnframes()
            )
            if (channels, width) != (1, 2):
                raise ValueError(f"{path}: expected mono 16-bit PCM")
            expected_rate = 44100 if "/music/" in asset["path"] else 22050
            if rate != expected_rate or frames == 0:
                raise ValueError(f"{path}: unexpected sample rate or empty audio")
            values = array.array("h")
            values.frombytes(wav.readframes(frames))
        peak = max(abs(value) for value in values) / 32768
        duration = frames / rate
        if "/music/" in asset["path"]:
            if peak > 0.081 or not 3 <= duration <= 5:
                raise ValueError(f"{path}: BGM exceeds level or duration target")
            if abs(values[0]) >= 64 or abs(values[-1]) >= 64:
                raise ValueError(f"{path}: loop endpoints need a fade to silence")
        elif peak > 0.161 or not 0.1 <= duration <= 2:
            raise ValueError(f"{path}: SFX exceeds level or duration target")

    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise RuntimeError("ffprobe is required to validate OGG/Vorbis distribution assets")
    for asset in ogg_assets:
        path = ROOT / asset["path"]
        if not path.is_file() or path.read_bytes()[:4] != b"OggS":
            raise ValueError(f"{path}: invalid or missing OGG file")
        source = asset.get("source_wav")
        if source not in wav_by_path:
            raise ValueError(f"{path}: missing WAV master reference")
        result = subprocess.run(
            [
                ffprobe, "-v", "error", "-select_streams", "a:0",
                "-show_entries", "stream=codec_name,sample_rate,channels",
                "-of", "json", str(path)
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        stream = json.loads(result.stdout)["streams"][0]
        if (stream["codec_name"], int(stream["sample_rate"]), stream["channels"]) != (
            "vorbis", asset["sample_rate_hz"], 1
        ):
            raise ValueError(f"{path}: codec metadata does not match manifest")

    total_bytes = sum((ROOT / path).stat().st_size for path in paths)
    print(
        f"QC passed: {len(games)} games, {image_count} PNGs, "
        f"{len(wav_assets)} WAV masters, {len(ogg_assets)} OGG/Vorbis files; "
        f"{total_bytes} bytes of manifest assets."
    )


if __name__ == "__main__":
    validate()
