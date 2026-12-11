#!/usr/bin/env python3
"""Generate original, dependency-free pixel-art starter assets for Board Companion."""

from __future__ import annotations

import json
import math
import random
import struct
import wave
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
COMMON = ROOT / "common"
GAMES_DIR = ROOT / "games"
AUDIO = ROOT / "audio"

INK = (11, 13, 18, 255)
SLATE = (20, 24, 33, 255)
PANEL = (28, 34, 48, 255)
BORDER = (42, 50, 68, 255)
GOLD = (212, 168, 83, 255)
GOLD_DARK = (142, 111, 50, 255)
TEAL = (45, 212, 191, 255)
RED = (225, 29, 72, 255)
SKY = (56, 189, 248, 255)
AMBER = (245, 158, 11, 255)
IVORY = (243, 244, 246, 255)
SILVER = (156, 163, 175, 255)


class PixelCanvas:
    def __init__(self, width: int, height: int, color=(0, 0, 0, 0)):
        self.width = width
        self.height = height
        self.pixels = bytearray(color * (width * height))

    def put(self, x, y, color):
        x, y = int(x), int(y)
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 4
            self.pixels[i:i + 4] = bytes(color)

    def rect(self, x, y, w, h, color):
        x, y, w, h = int(x), int(y), int(w), int(h)
        if len(color) != 4:
            raise ValueError(f"Expected RGBA color, got {color!r}")
        for py in range(max(0, y), min(self.height, y + h)):
            start = (py * self.width + max(0, x)) * 4
            end = (py * self.width + min(self.width, x + w)) * 4
            if end > start:
                self.pixels[start:end] = bytes(color) * ((end - start) // 4)
        if len(self.pixels) != self.width * self.height * 4:
            raise AssertionError("Rectangle drawing changed the canvas buffer size")

    def outline(self, x, y, w, h, color, thickness=1):
        self.rect(x, y, w, thickness, color)
        self.rect(x, y + h - thickness, w, thickness, color)
        self.rect(x, y, thickness, h, color)
        self.rect(x + w - thickness, y, thickness, h, color)

    def line(self, x0, y0, x1, y1, color, thickness=1):
        x0, y0, x1, y1 = map(int, (x0, y0, x1, y1))
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            self.rect(x0 - thickness // 2, y0 - thickness // 2,
                      thickness, thickness, color)
            if x0 == x1 and y0 == y1:
                break
            twice = 2 * err
            if twice >= dy:
                err += dy
                x0 += sx
            if twice <= dx:
                err += dx
                y0 += sy

    def ellipse(self, x, y, w, h, color):
        cx, cy = x + (w - 1) / 2, y + (h - 1) / 2
        rx, ry = max(w / 2, 0.5), max(h / 2, 0.5)
        for py in range(int(y), int(y + h)):
            for px in range(int(x), int(x + w)):
                if ((px - cx) / rx) ** 2 + ((py - cy) / ry) ** 2 <= 1:
                    self.put(px, py, color)

    def blit(self, other, x, y, scale=1):
        for sy in range(other.height):
            for sx in range(other.width):
                i = (sy * other.width + sx) * 4
                color = tuple(other.pixels[i:i + 4])
                if color[3]:
                    self.rect(x + sx * scale, y + sy * scale, scale, scale, color)

    def resize_nearest(self, scale):
        out = PixelCanvas(self.width * scale, self.height * scale)
        for y in range(self.height):
            for x in range(self.width):
                i = (y * self.width + x) * 4
                out.rect(x * scale, y * scale, scale, scale,
                         tuple(self.pixels[i:i + 4]))
        return out

    def resize_to(self, width, height):
        out = PixelCanvas(width, height)
        for y in range(height):
            source_y = y * self.height // height
            for x in range(width):
                source_x = x * self.width // width
                i = (source_y * self.width + source_x) * 4
                out.put(x, y, tuple(self.pixels[i:i + 4]))
        return out

    def save_png(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = bytearray()
        stride = self.width * 4
        for y in range(self.height):
            raw.append(0)
            raw.extend(self.pixels[y * stride:(y + 1) * stride])

        def chunk(kind, data):
            return (struct.pack(">I", len(data)) + kind + data +
                    struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

        data = (b"\x89PNG\r\n\x1a\n" +
                chunk(b"IHDR", struct.pack(">2I5B", self.width, self.height,
                                            8, 6, 0, 0, 0)) +
                chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
                chunk(b"IEND", b""))
        path.write_bytes(data)


GAMES = [
    ("boom", "BOOM", "Arcade Party", (17, 26, 48), (241, 68, 44), (255, 190, 64), "bomb"),
    ("ticket-to-ride", "TICKET TO RIDE", "Retro Railway Adventure", (22, 38, 48), (62, 183, 197), (235, 174, 76), "train"),
    ("coup", "COUP", "Royal Political Intrigue", (40, 20, 30), (203, 54, 68), (232, 190, 92), "crown"),
    ("santorini", "SANTORINI", "Greek Mythology", (15, 43, 62), (46, 155, 215), (243, 241, 220), "island"),
    ("impostor", "IMPOSTOR", "Sci-Fi Social Deduction", (14, 25, 45), (67, 196, 199), (237, 86, 93), "astronaut"),
    ("the-chameleon", "THE CHAMELEON", "Mystery Detective", (23, 35, 40), (87, 190, 129), (232, 196, 102), "chameleon"),
    ("codenames", "CODENAMES", "Secret Agent", (19, 28, 42), (76, 158, 205), (210, 77, 89), "spy"),
    ("decrypto", "DECRYPTO", "Cryptography", (13, 28, 43), (50, 210, 197), (151, 129, 238), "cipher"),
    ("coop", "COOP", "Cooperative Mission", (17, 29, 44), (55, 171, 183), (228, 182, 82), "vault"),
    ("twenty-faces", "TWENTY FACES", "Character Guessing Mystery", (34, 30, 48), (185, 112, 193), (243, 184, 91), "faces"),
    ("bunker", "BUNKER", "Post-Apocalyptic Survival", (34, 39, 39), (185, 136, 73), (224, 76, 70), "bunker"),
    ("stop-jory", "STOP JORY", "Spy Investigation", (22, 28, 42), (70, 126, 181), (223, 177, 82), "magnifier"),
    ("werewolf", "WEREWOLF", "Dark Fantasy Village", (22, 23, 42), (133, 125, 196), (211, 205, 161), "wolf"),
    ("avalon", "AVALON", "Medieval Arthurian Fantasy", (20, 34, 48), (75, 145, 174), (222, 188, 107), "sword"),
    ("secret-hitler", "SECRET HITLER", "Historical Political Mystery", (35, 28, 33), (165, 69, 83), (207, 165, 88), "parliament"),
    ("ok-bridge", "OK BRIDGE", "Arcade Team Challenge", (16, 33, 49), (54, 174, 210), (236, 119, 68), "bridge"),
    ("bartender", "BARTENDER", "Retro Pixel Tavern", (39, 24, 38), (212, 69, 140), (241, 174, 71), "cocktail"),
]

GAME_SPECIFIC_ASSETS = {
    "boom": ("arcade", "bomb", "explosion"),
    "ticket-to-ride": ("railway", "train", "train_moving"),
    "coup": ("palace", "noble", "identity_reveal"),
    "santorini": ("island", "deity", "building"),
    "impostor": ("spaceship", "astronaut", "detection"),
    "the-chameleon": ("investigation", "chameleon", "disguise"),
    "codenames": ("intel", "agent", "word_reveal"),
    "decrypto": ("terminal", "cipher_machine", "decrypt"),
    "coop": ("operations", "vault", "mission_complete"),
    "twenty-faces": ("portrait_board", "suspect_cards", "elimination"),
    "bunker": ("wasteland", "survival_kit", "hazard_warning"),
    "stop-jory": ("investigation", "detective", "arrest"),
    "werewolf": ("night_village", "werewolf", "night_to_day"),
    "avalon": ("camelot", "knight", "mission_result"),
    "secret-hitler": ("parliament", "delegate", "policy_reveal"),
    "ok-bridge": ("arena", "relay_bridge", "point_score"),
    "bartender": ("tavern", "bartender", "serve_order"),
}


def draw_symbol(c, key, accent, second, light):
    outline, shadow = INK, (8, 11, 17, 255)
    if key == "bomb":
        c.ellipse(17, 19, 31, 31, outline)
        c.ellipse(19, 21, 27, 27, (36, 48, 65, 255))
        c.rect(23, 17, 9, 5, GOLD_DARK)
        c.line(27, 17, 32, 10, GOLD, 3)
        c.rect(31, 7, 4, 3, (255, 224, 121, 255))
        c.rect(13, 20, 3, 5, accent)
        c.rect(48, 35, 4, 4, second)
        c.rect(14, 43, 4, 4, GOLD)
        c.rect(39, 14, 3, 3, light)
    elif key == "train":
        c.rect(13, 24, 36, 19, outline)
        c.rect(18, 17, 18, 15, accent)
        c.rect(20, 20, 7, 6, light)
        c.rect(30, 20, 4, 6, light)
        c.rect(34, 28, 12, 12, second)
        c.rect(10, 39, 42, 6, GOLD_DARK)
        for x in (18, 37):
            c.ellipse(x, 39, 10, 10, outline)
            c.ellipse(x + 3, 42, 4, 4, SILVER)
        c.rect(22, 10, 6, 8, BORDER)
        c.rect(24, 7, 3, 3, SILVER)
    elif key == "crown":
        c.rect(15, 32, 35, 15, outline)
        c.rect(18, 35, 29, 8, accent)
        c.line(17, 34, 19, 16, GOLD, 4)
        c.line(19, 16, 31, 29, GOLD, 4)
        c.line(31, 29, 43, 14, GOLD, 4)
        c.line(43, 14, 48, 34, GOLD, 4)
        c.rect(20, 29, 25, 5, GOLD)
        for x in (18, 30, 43):
            c.rect(x, 13 if x != 30 else 27, 4, 4, light)
        c.rect(25, 37, 5, 5, second)
        c.rect(36, 37, 5, 5, second)
    elif key == "island":
        c.rect(14, 41, 38, 8, (69, 125, 105, 255))
        c.rect(17, 30, 15, 13, light)
        c.rect(35, 25, 15, 18, light)
        c.rect(20, 26, 9, 5, accent)
        c.rect(38, 21, 9, 5, accent)
        c.ellipse(21, 23, 8, 8, accent)
        c.ellipse(39, 18, 8, 8, accent)
        c.rect(23, 34, 4, 9, (34, 75, 98, 255))
        c.rect(41, 31, 4, 12, (34, 75, 98, 255))
        c.rect(5, 48, 54, 3, (56, 143, 180, 255))
        c.rect(8, 53, 18, 2, (56, 143, 180, 255))
    elif key == "astronaut":
        c.ellipse(17, 9, 31, 31, outline)
        c.ellipse(20, 12, 25, 25, light)
        c.rect(23, 17, 19, 13, (27, 54, 78, 255))
        c.rect(25, 19, 14, 3, accent)
        c.rect(18, 34, 29, 17, outline)
        c.rect(22, 34, 21, 13, light)
        c.rect(26, 38, 13, 7, second)
        c.rect(14, 38, 7, 12, accent)
        c.rect(44, 38, 7, 12, accent)
        c.rect(23, 49, 7, 8, light)
        c.rect(35, 49, 7, 8, light)
        c.rect(48, 11, 3, 3, SKY)
        c.rect(12, 17, 3, 3, GOLD)
    elif key == "chameleon":
        c.ellipse(14, 22, 34, 21, outline)
        c.ellipse(18, 25, 27, 13, accent)
        c.ellipse(35, 20, 17, 15, outline)
        c.ellipse(38, 23, 11, 9, second)
        c.rect(44, 25, 3, 3, INK)
        c.line(18, 36, 12, 47, accent, 4)
        c.line(37, 37, 44, 47, accent, 4)
        c.line(16, 31, 7, 29, light, 2)
        c.line(17, 40, 23, 49, outline, 3)
        c.line(40, 38, 35, 49, outline, 3)
        c.ellipse(7, 39, 15, 15, accent)
        c.ellipse(11, 43, 7, 7, (23, 35, 40, 255))
        c.rect(43, 30, 11, 2, RED)
    elif key == "spy":
        c.rect(20, 14, 25, 7, outline)
        c.rect(16, 20, 33, 5, accent)
        c.rect(22, 24, 20, 11, (32, 48, 67, 255))
        c.rect(25, 27, 5, 3, light)
        c.rect(35, 27, 5, 3, light)
        c.rect(20, 34, 25, 19, outline)
        c.rect(24, 36, 17, 14, (40, 61, 80, 255))
        c.rect(29, 36, 7, 13, second)
        c.rect(10, 17, 4, 4, GOLD)
        c.rect(49, 14, 4, 4, accent)
    elif key == "cipher":
        c.rect(11, 13, 42, 39, outline)
        c.rect(15, 17, 34, 30, (21, 44, 59, 255))
        c.rect(20, 21, 21, 3, accent)
        for y, widths in ((28, (4, 8, 4, 7)), (34, (7, 4, 9, 3)), (40, (3, 9, 5, 6))):
            x = 19
            for i, width in enumerate(widths):
                c.rect(x, y, width, 3, second if i % 2 else light)
                x += width + 2
        c.rect(23, 52, 18, 4, GOLD_DARK)
        c.rect(28, 56, 8, 3, accent)
    elif key == "vault":
        c.rect(11, 12, 42, 42, outline)
        c.rect(15, 16, 34, 34, (31, 50, 65, 255))
        c.ellipse(19, 20, 26, 26, accent)
        c.ellipse(23, 24, 18, 18, (28, 47, 62, 255))
        c.rect(30, 25, 4, 15, GOLD)
        c.rect(25, 30, 14, 4, GOLD)
        c.rect(17, 18, 4, 4, light)
        c.rect(45, 44, 4, 4, second)
    elif key == "faces":
        for x, color, hair in ((10, (227, 181, 133, 255), second),
                               (24, (188, 132, 98, 255), accent),
                               (38, (227, 192, 154, 255), GOLD_DARK)):
            c.rect(x, 12, 15, 42, outline)
            c.rect(x + 2, 14, 11, 38, (238, 230, 211, 255))
            c.rect(x + 3, 19, 9, 10, hair)
            c.ellipse(x + 4, 22, 7, 10, color)
            c.rect(x + 5, 27, 2, 2, INK)
            c.rect(x + 9, 27, 2, 2, INK)
            c.rect(x + 6, 33, 4, 2, RED)
            c.rect(x + 3, 39, 9, 9, color)
    elif key == "bunker":
        c.rect(10, 10, 44, 45, outline)
        c.rect(14, 14, 36, 37, (77, 83, 75, 255))
        c.rect(21, 21, 22, 30, (28, 35, 36, 255))
        c.rect(25, 25, 14, 26, (44, 51, 49, 255))
        for x in (16, 44):
            c.rect(x, 19, 4, 4, GOLD_DARK)
            c.rect(x, 42, 4, 4, GOLD_DARK)
        for x in range(23, 39, 6):
            c.rect(x, 16, 3, 3, second)
        c.rect(25, 47, 15, 4, accent)
    elif key == "magnifier":
        c.rect(17, 15, 26, 7, outline)
        c.rect(13, 21, 34, 5, accent)
        c.rect(23, 26, 16, 10, (34, 49, 67, 255))
        c.ellipse(9, 28, 27, 27, outline)
        c.ellipse(13, 32, 19, 19, SKY)
        c.rect(17, 34, 8, 3, (182, 226, 238, 255))
        c.line(34, 50, 48, 61, GOLD_DARK, 7)
        c.line(34, 49, 47, 60, GOLD, 3)
        c.rect(29, 33, 3, 3, light)
    elif key == "wolf":
        c.ellipse(31, 6, 27, 27, light)
        c.ellipse(38, 10, 17, 18, (175, 177, 180, 255))
        c.rect(17, 29, 29, 19, outline)
        c.rect(22, 27, 22, 16, (99, 102, 119, 255))
        c.rect(18, 25, 7, 13, (99, 102, 119, 255))
        c.rect(40, 25, 7, 13, (99, 102, 119, 255))
        c.rect(26, 33, 4, 3, RED)
        c.rect(36, 33, 4, 3, RED)
        c.rect(26, 46, 5, 10, outline)
        c.rect(38, 46, 5, 10, outline)
        c.rect(10, 12, 3, 3, SKY)
        c.rect(20, 7, 3, 3, GOLD)
    elif key == "sword":
        c.line(31, 8, 31, 44, light, 7)
        c.line(31, 10, 31, 41, SILVER, 3)
        c.rect(22, 39, 20, 5, GOLD)
        c.rect(28, 43, 7, 13, GOLD_DARK)
        c.rect(25, 54, 13, 5, (126, 76, 52, 255))
        c.rect(29, 5, 5, 5, SKY)
        c.rect(12, 24, 7, 4, accent)
        c.rect(45, 17, 5, 4, second)
    elif key == "parliament":
        c.rect(11, 18, 42, 34, outline)
        c.rect(15, 22, 34, 26, (62, 48, 49, 255))
        c.rect(17, 17, 30, 5, GOLD_DARK)
        for x in (19, 27, 35, 43):
            c.rect(x, 25, 4, 16, light)
            c.rect(x - 1, 23, 6, 3, GOLD)
        c.rect(21, 42, 23, 5, second)
        c.rect(24, 30, 5, 7, accent)
        c.rect(34, 30, 5, 7, (65, 108, 139, 255))
    elif key == "bridge":
        c.rect(8, 41, 48, 7, outline)
        for i in range(6):
            c.rect(10 + i * 7, 36 - (2 if 1 < i < 4 else 0), 7, 8, accent)
        c.rect(8, 47, 48, 4, GOLD_DARK)
        c.rect(12, 19, 5, 17, second)
        c.rect(47, 15, 5, 21, SKY)
        c.rect(17, 19, 12, 7, RED)
        c.rect(33, 16, 14, 7, TEAL)
        c.rect(19, 27, 4, 4, light)
        c.rect(38, 24, 4, 4, light)
    elif key == "cocktail":
        c.rect(16, 14, 32, 4, outline)
        c.line(18, 18, 30, 35, light, 3)
        c.line(46, 18, 34, 35, light, 3)
        c.rect(29, 35, 6, 13, GOLD_DARK)
        c.rect(22, 48, 20, 4, GOLD)
        c.rect(19, 22, 26, 7, accent)
        c.rect(24, 23, 4, 4, (255, 173, 194, 255))
        c.rect(36, 20, 4, 4, TEAL)
        c.line(37, 20, 45, 11, TEAL, 3)
        c.rect(13, 16, 4, 4, GOLD)
        c.rect(49, 23, 3, 3, light)
    c.rect(8, 57, 48, 2, shadow)


def make_icon(game):
    slug, _, _, bg, accent, second, symbol = game
    c = PixelCanvas(64, 64)
    c.rect(9, 6, 46, 52, BORDER)
    c.rect(11, 8, 42, 48, INK)
    c.rect(13, 10, 38, 44, bg + (255,))
    c.rect(13, 10, 38, 3, second + (255,))
    c.rect(9, 20, 3, 24, accent + (255,))
    c.rect(52, 20, 3, 24, accent + (255,))
    c.rect(13, 53, 38, 3, GOLD_DARK)
    draw_symbol(c, symbol, accent + (255,), second + (255,), IVORY)
    return c.resize_nearest(2)


def make_cover(game, icon):
    slug, _, _, base_bg, accent, second, symbol = game
    c = PixelCanvas(128, 72)
    top = tuple(base_bg) + (255,)
    mid = tuple(min(255, v + 9) for v in base_bg) + (255,)
    for y in range(72):
        color = top if y < 35 else mid
        c.rect(0, y, 128, 1, color)
    rng = random.Random(slug)
    for _ in range(40):
        x, y = rng.randrange(3, 126), rng.randrange(3, 50)
        if rng.randrange(3) == 0:
            c.rect(x, y, 1, 1, second + (255,))
    # Distinct environmental silhouettes tie each cover to its game theme.
    if symbol in ("train", "bridge"):
        for x, h in ((4, 15), (16, 21), (29, 12), (43, 19)):
            c.rect(x, 44 - h, 5, h, BORDER)
        c.line(0, 59, 128, 59, second + (255,), 2)
        c.line(0, 65, 128, 65, GOLD_DARK, 2)
        for x in range(4, 128, 16):
            c.line(x, 58, x - 5, 67, GOLD_DARK, 1)
    elif symbol in ("crown", "sword", "parliament"):
        for x in (5, 21, 39):
            c.rect(x, 20, 7, 36, BORDER)
            c.rect(x - 2, 17, 11, 4, second + (255,))
            c.rect(x - 2, 54, 11, 3, GOLD_DARK)
        c.rect(0, 60, 128, 12, INK)
    elif symbol == "island":
        c.rect(0, 52, 128, 20, (27, 103, 140, 255))
        c.rect(0, 56, 128, 2, (56, 143, 180, 255))
        c.rect(4, 46, 48, 9, (66, 131, 109, 255))
        for x, y, w in ((11, 39, 14), (30, 33, 15), (46, 40, 12)):
            c.rect(x, y, w, 14, IVORY)
            c.rect(x + 3, y - 4, w - 6, 5, accent + (255,))
    elif symbol in ("astronaut", "cipher", "vault"):
        for x, y, w, h in ((5, 19, 24, 25), (34, 11, 20, 35), (4, 48, 57, 5)):
            c.rect(x, y, w, h, BORDER)
            c.outline(x, y, w, h, accent + (255,))
        for x in (10, 16, 40):
            c.rect(x, 25, 4, 3, second + (255,))
            c.rect(x, 33, 10, 2, TEAL)
    elif symbol in ("spy", "chameleon", "magnifier", "faces"):
        c.rect(4, 15, 50, 34, (28, 39, 53, 255))
        c.outline(4, 15, 50, 34, GOLD_DARK)
        for x, y in ((10, 21), (23, 31), (39, 19), (45, 38)):
            c.rect(x, y, 5, 4, accent + (255,))
        c.line(12, 24, 41, 39, second + (255,), 1)
        c.line(27, 33, 42, 21, second + (255,), 1)
        if symbol == "faces":
            for x in (8, 22, 36):
                c.rect(x, 18, 8, 16, IVORY)
                c.rect(x + 2, 21, 4, 4, accent + (255,))
    elif symbol in ("wolf", "bunker"):
        c.rect(0, 54, 128, 18, (24, 31, 38, 255))
        for x, h in ((3, 17), (15, 27), (32, 20), (49, 30)):
            c.rect(x, 54 - h, 4, h, (31, 42, 51, 255))
        if symbol == "wolf":
            c.ellipse(23, 8, 26, 26, second + (255,))
            c.ellipse(28, 13, 16, 16, (184, 183, 170, 255))
        else:
            for x in range(5, 54, 8):
                c.rect(x, 48, 4, 6, accent + (255,))
    elif symbol == "cocktail":
        c.rect(0, 48, 128, 24, (42, 26, 40, 255))
        for x, h in ((5, 30), (20, 38), (40, 26)):
            c.rect(x, 49 - h, 7, h, BORDER)
            c.rect(x + 2, 52 - h, 3, 4, accent + (255,))
        c.rect(0, 47, 128, 3, GOLD_DARK)
        for x in (12, 34, 53):
            c.rect(x, 40, 2, 7, second + (255,))
    elif symbol == "bomb":
        c.rect(5, 49, 52, 5, (41, 54, 74, 255))
        for x, y in ((9, 20), (19, 12), (44, 17), (51, 31)):
            c.rect(x, y, 3, 3, GOLD)
        c.rect(3, 45, 56, 2, accent + (255,))
    c.rect(0, 68, 128, 4, INK)
    c.rect(0, 68, 128, 1, GOLD_DARK)
    # Leave an open, text-free area on the left for the app's rendered title.
    c.blit(icon.resize_to(42, 42), 78, 12, 1)
    c.outline(1, 1, 126, 70, BORDER, 1)
    c.rect(6, 63, 45, 2, accent + (255,))
    return c.resize_nearest(4)


def make_game_background(game):
    slug, _, _, base_bg, accent, second, symbol = game
    c = PixelCanvas(128, 72)
    dark = tuple(base_bg) + (255,)
    mid = tuple(min(255, v + 10) for v in base_bg) + (255,)
    for y in range(72):
        c.rect(0, y, 128, 1, dark if y < 40 else mid)

    if slug == "boom":
        for x in range(8, 128, 16):
            c.rect(x, 0, 1, 58, (30, 43, 62, 255))
        for y in range(8, 58, 12):
            c.rect(0, y, 128, 1, (30, 43, 62, 255))
        c.rect(0, 56, 128, 16, (15, 20, 33, 255))
        c.rect(22, 52, 84, 5, GOLD_DARK)
        c.rect(30, 47, 68, 5, accent + (255,))
        for x, y in ((12, 17), (41, 12), (104, 24), (87, 8), (17, 40)):
            c.rect(x, y, 2, 2, GOLD)
            c.rect(x - 2, y + 1, 6, 1, second + (255,))
    elif slug == "ticket-to-ride":
        c.rect(0, 44, 128, 28, (23, 36, 44, 255))
        for x, h in ((4, 17), (16, 24), (30, 14), (44, 22), (57, 16)):
            c.rect(x, 44 - h, 8, h, BORDER)
            c.rect(x + 2, 49 - h, 4, 3, second + (255,))
        c.rect(0, 49, 128, 2, GOLD_DARK)
        c.rect(0, 59, 128, 2, GOLD_DARK)
        for x in range(2, 128, 12):
            c.rect(x, 49, 3, 12, (112, 82, 57, 255))
        c.rect(0, 64, 128, 8, (16, 24, 31, 255))
    elif slug == "coup":
        c.rect(0, 55, 128, 17, (24, 15, 23, 255))
        for x, h in ((9, 47), (32, 39), (56, 49), (82, 42), (108, 48)):
            c.rect(x, 55 - h, 8, h, (35, 29, 38, 255))
            c.rect(x - 3, 6 + (x % 9), 14, 4, second + (255,))
            c.rect(x - 1, 54, 11, 3, GOLD_DARK)
        c.rect(0, 56, 128, 2, GOLD_DARK)
        for x in (20, 70, 98):
            c.rect(x, 19, 3, 8, AMBER)
            c.rect(x - 2, 17, 7, 3, GOLD_DARK)
    elif slug == "santorini":
        c.rect(0, 43, 128, 29, (24, 100, 139, 255))
        c.rect(0, 47, 128, 2, (49, 145, 183, 255))
        c.rect(0, 59, 128, 2, (40, 125, 165, 255))
        c.rect(0, 38, 60, 7, (64, 128, 105, 255))
        for x, y, w, h in ((9, 27, 16, 15), (30, 20, 17, 22), (49, 30, 12, 12)):
            c.rect(x, y, w, h, IVORY)
            c.rect(x + 3, y - 4, w - 6, 5, accent + (255,))
            c.rect(x + 5, y + 6, 4, h - 6, (35, 76, 96, 255))
        c.rect(80, 36, 36, 9, (74, 128, 107, 255))
        c.rect(91, 28, 16, 9, IVORY)
        c.rect(95, 24, 8, 5, accent + (255,))
    elif slug == "impostor":
        for x, y in ((8, 11), (23, 28), (43, 9), (67, 19), (94, 8), (113, 30)):
            c.rect(x, y, 2, 2, second + (255,))
        c.rect(0, 48, 128, 24, (12, 20, 33, 255))
        c.rect(5, 14, 45, 37, (20, 39, 55, 255))
        c.outline(5, 14, 45, 37, accent + (255,), 2)
        c.rect(10, 20, 35, 2, BORDER)
        c.rect(10, 27, 23, 3, TEAL)
        c.rect(10, 35, 29, 2, BORDER)
        c.rect(67, 8, 54, 47, (19, 33, 50, 255))
        c.outline(67, 8, 54, 47, BORDER, 3)
        c.rect(77, 18, 34, 30, (12, 23, 39, 255))
        c.rect(83, 25, 22, 2, accent + (255,))
        c.rect(83, 33, 12, 2, second + (255,))
        c.rect(83, 41, 20, 2, GOLD_DARK)
    elif slug == "the-chameleon":
        c.rect(0, 52, 128, 20, (15, 23, 29, 255))
        c.rect(8, 8, 82, 45, (27, 38, 42, 255))
        c.outline(8, 8, 82, 45, GOLD_DARK, 2)
        for x, y in ((17, 18), (36, 31), (65, 16), (74, 40), (51, 45)):
            c.rect(x, y, 5, 5, accent + (255,))
        c.line(20, 20, 38, 33, RED, 1)
        c.line(39, 33, 67, 18, RED, 1)
        c.line(68, 19, 76, 42, RED, 1)
        c.rect(101, 19, 18, 30, BORDER)
        c.rect(105, 23, 10, 4, second + (255,))
        c.rect(105, 31, 10, 2, SILVER)
        c.rect(105, 37, 7, 2, SILVER)
    elif slug == "codenames":
        c.rect(0, 54, 128, 18, (13, 19, 29, 255))
        for row in range(3):
            for col in range(5):
                x, y = 5 + col * 15, 8 + row * 15
                c.rect(x, y, 12, 12, (30, 40, 52, 255))
                c.outline(x, y, 12, 12, BORDER)
                c.rect(x + 3, y + 3, 6, 2, accent + (255,))
                if (row + col) % 4 == 0:
                    c.rect(x + 3, y + 7, 4, 2, second + (255,))
        c.rect(88, 8, 32, 46, (17, 27, 39, 255))
        c.outline(88, 8, 32, 46, GOLD_DARK, 2)
        c.rect(95, 16, 18, 3, SKY)
        c.rect(95, 25, 18, 3, RED)
        c.rect(95, 34, 18, 3, SKY)
        c.rect(95, 43, 18, 3, BORDER)
    elif slug == "decrypto":
        c.rect(0, 51, 128, 21, (9, 18, 29, 255))
        c.rect(7, 8, 114, 43, (15, 28, 41, 255))
        c.outline(7, 8, 114, 43, accent + (255,), 2)
        for row in range(4):
            y = 15 + row * 8
            c.rect(14, y, 6 + (row * 7) % 17, 3, second + (255,))
            c.rect(43, y, 3, 3, TEAL)
            c.rect(54, y, 6 + (row * 5) % 20, 3, accent + (255,))
            c.rect(88, y, 3, 3, GOLD)
            c.rect(99, y, 9 + (row * 3) % 14, 3, second + (255,))
        c.rect(44, 56, 40, 4, BORDER)
    elif slug == "coop":
        c.rect(0, 52, 128, 20, (12, 22, 32, 255))
        c.rect(7, 8, 43, 43, (20, 35, 46, 255))
        c.outline(7, 8, 43, 43, accent + (255,), 2)
        c.rect(14, 15, 29, 3, GOLD_DARK)
        c.rect(14, 24, 21, 3, TEAL)
        c.rect(14, 33, 29, 3, BORDER)
        c.rect(14, 42, 16, 3, second + (255,))
        c.rect(63, 12, 54, 42, BORDER)
        c.rect(67, 16, 46, 34, (25, 42, 54, 255))
        c.ellipse(76, 19, 28, 28, GOLD_DARK)
        c.ellipse(80, 23, 20, 20, (24, 38, 48, 255))
        c.rect(88, 26, 4, 14, GOLD)
        c.rect(83, 31, 14, 4, GOLD)
    elif slug == "twenty-faces":
        c.rect(0, 52, 128, 20, (21, 18, 32, 255))
        for row in range(2):
            for col in range(5):
                x, y = 8 + col * 22, 7 + row * 23
                c.rect(x, y, 17, 19, (239, 230, 211, 255))
                c.outline(x, y, 17, 19, GOLD_DARK)
                c.rect(x + 4, y + 3, 9, 5, accent + (255,))
                c.rect(x + 5, y + 8, 2, 2, INK)
                c.rect(x + 11, y + 8, 2, 2, INK)
                c.rect(x + 6, y + 12, 5, 2, second + (255,))
                if (row * 5 + col) % 3 == 0:
                    c.line(x + 2, y + 3, x + 14, y + 16, RED, 1)
    elif slug == "bunker":
        c.rect(0, 51, 128, 21, (26, 31, 31, 255))
        c.rect(0, 47, 128, 5, (81, 76, 64, 255))
        for x, h in ((4, 13), (19, 20), (43, 15), (103, 19), (119, 12)):
            c.rect(x, 47 - h, 5, h, (46, 51, 48, 255))
        c.rect(40, 17, 49, 37, (62, 69, 64, 255))
        c.outline(40, 17, 49, 37, GOLD_DARK, 2)
        c.rect(48, 24, 33, 30, (18, 25, 26, 255))
        c.rect(53, 27, 24, 27, (37, 44, 43, 255))
        for x in range(51, 78, 7):
            c.rect(x, 19, 3, 3, accent + (255,))
        c.rect(0, 64, 128, 8, (17, 23, 24, 255))
    elif slug == "stop-jory":
        c.rect(0, 53, 128, 19, (15, 21, 31, 255))
        c.rect(7, 7, 74, 46, (27, 35, 46, 255))
        c.outline(7, 7, 74, 46, GOLD_DARK, 2)
        for x, y in ((17, 18), (39, 14), (58, 34)):
            c.rect(x, y, 7, 9, IVORY)
            c.rect(x + 2, y + 2, 3, 2, SKY)
            c.rect(x + 2, y + 6, 3, 1, BORDER)
        c.line(20, 22, 43, 18, RED, 1)
        c.line(43, 18, 61, 38, RED, 1)
        c.rect(91, 13, 25, 37, (37, 48, 61, 255))
        c.rect(96, 17, 15, 4, accent + (255,))
        c.rect(96, 27, 12, 2, SILVER)
        c.rect(96, 34, 16, 2, SILVER)
        c.rect(96, 41, 10, 2, SILVER)
    elif slug == "werewolf":
        c.rect(0, 48, 128, 24, (18, 20, 34, 255))
        c.ellipse(72, 5, 29, 29, (211, 205, 161, 255))
        c.ellipse(81, 7, 25, 25, (22, 23, 42, 255))
        for x, h in ((4, 30), (18, 38), (36, 27), (94, 31), (113, 40)):
            c.rect(x, 51 - h, 5, h, (28, 34, 44, 255))
            c.rect(x + 2, 49 - h, 2, 6, (35, 47, 48, 255))
        for x, y, w, h in ((48, 32, 15, 20), (66, 27, 18, 25), (85, 35, 13, 17)):
            c.rect(x, y, w, h, (45, 43, 56, 255))
            c.rect(x + 3, y - 5, w - 6, 6, second + (255,))
            c.rect(x + w // 2 - 2, y + 8, 4, h - 8, (18, 22, 31, 255))
    elif slug == "avalon":
        c.rect(0, 52, 128, 20, (17, 27, 37, 255))
        c.rect(8, 37, 111, 16, (38, 53, 66, 255))
        c.rect(17, 21, 93, 18, (45, 62, 72, 255))
        c.rect(28, 13, 70, 10, (54, 72, 79, 255))
        c.rect(41, 7, 44, 8, (61, 79, 83, 255))
        for x in (24, 51, 78, 103):
            c.rect(x, 25, 9, 14, BORDER)
            c.rect(x - 2, 22, 13, 4, second + (255,))
        c.rect(0, 54, 128, 3, GOLD_DARK)
    elif slug == "secret-hitler":
        c.rect(0, 52, 128, 20, (27, 21, 27, 255))
        c.rect(9, 8, 110, 45, (43, 35, 41, 255))
        c.outline(9, 8, 110, 45, GOLD_DARK, 2)
        c.rect(15, 13, 98, 3, second + (255,))
        for row in range(3):
            for col in range(6):
                x, y = 17 + col * 15, 22 + row * 8
                c.rect(x, y, 9, 4, (76, 66, 69, 255))
                c.rect(x + 2, y + 1, 5, 1, GOLD_DARK)
        c.rect(51, 43, 27, 7, (95, 47, 54, 255))
        c.rect(58, 38, 13, 7, (130, 75, 73, 255))
    elif slug == "ok-bridge":
        c.rect(0, 54, 128, 18, (14, 24, 35, 255))
        c.rect(4, 16, 23, 42, (38, 55, 69, 255))
        c.rect(101, 16, 23, 42, (38, 55, 69, 255))
        c.rect(8, 12, 15, 5, accent + (255,))
        c.rect(105, 12, 15, 5, second + (255,))
        for i in range(7):
            x = 25 + i * 11
            y = 41 - (2 if 1 < i < 6 else 0)
            c.rect(x, y, 11, 12, GOLD_DARK)
            c.rect(x + 1, y + 1, 9, 7, (62, 86, 93, 255))
        c.rect(23, 51, 82, 4, BORDER)
        c.rect(4, 58, 120, 4, (10, 17, 25, 255))
    elif slug == "bartender":
        c.rect(0, 49, 128, 23, (33, 20, 32, 255))
        for x, y, w, h in ((8, 9, 23, 34), (39, 7, 22, 36), (70, 10, 22, 33), (100, 8, 20, 35)):
            c.rect(x, y, w, h, (49, 31, 47, 255))
            c.outline(x, y, w, h, GOLD_DARK)
            c.rect(x + 4, y + 7, w - 8, 4, accent + (255,))
            c.rect(x + 4, y + 19, w - 8, 2, second + (255,))
        c.rect(0, 47, 128, 4, (92, 48, 67, 255))
        c.rect(9, 58, 110, 5, GOLD_DARK)
    return c.resize_nearest(10)


def make_game_sprite(game):
    slug, _, _, _, accent, second, symbol = game
    c = PixelCanvas(64, 64)
    if slug == "boom":
        draw_symbol(c, "bomb", accent + (255,), second + (255,), IVORY)
    elif slug == "ticket-to-ride":
        draw_symbol(c, "train", accent + (255,), second + (255,), IVORY)
        c.rect(16, 53, 38, 3, GOLD_DARK)
    elif slug == "coup":
        c.rect(17, 18, 30, 39, INK)
        c.rect(20, 20, 24, 34, (114, 35, 48, 255))
        c.rect(24, 12, 16, 20, (224, 175, 128, 255))
        c.rect(22, 9, 20, 8, GOLD_DARK)
        c.rect(24, 6, 4, 8, GOLD)
        c.rect(31, 3, 4, 11, GOLD)
        c.rect(38, 6, 4, 8, GOLD)
        c.rect(27, 20, 3, 3, INK)
        c.rect(36, 20, 3, 3, INK)
        c.rect(29, 27, 8, 2, RED)
        c.rect(25, 35, 14, 12, (69, 29, 42, 255))
        c.rect(11, 56, 42, 3, GOLD_DARK)
    elif slug == "santorini":
        c.ellipse(23, 4, 18, 18, GOLD)
        c.rect(19, 19, 26, 34, INK)
        c.rect(23, 20, 18, 29, IVORY)
        c.rect(18, 24, 8, 4, accent + (255,))
        c.rect(38, 24, 8, 4, accent + (255,))
        c.rect(26, 24, 3, 3, INK)
        c.rect(35, 24, 3, 3, INK)
        c.rect(28, 31, 8, 3, GOLD_DARK)
        c.rect(20, 37, 24, 7, (58, 123, 146, 255))
        c.rect(25, 46, 14, 10, IVORY)
        c.rect(17, 55, 30, 4, GOLD_DARK)
        for x in (22, 40):
            c.rect(x, 15, 3, 5, TEAL)
    elif slug == "impostor":
        draw_symbol(c, "astronaut", accent + (255,), second + (255,), IVORY)
    elif slug == "the-chameleon":
        draw_symbol(c, "chameleon", accent + (255,), second + (255,), IVORY)
    elif slug == "codenames":
        draw_symbol(c, "spy", accent + (255,), second + (255,), IVORY)
    elif slug == "decrypto":
        draw_symbol(c, "cipher", accent + (255,), second + (255,), IVORY)
    elif slug == "coop":
        draw_symbol(c, "vault", accent + (255,), second + (255,), IVORY)
    elif slug == "twenty-faces":
        draw_symbol(c, "faces", accent + (255,), second + (255,), IVORY)
    elif slug == "bunker":
        c.rect(12, 17, 40, 35, INK)
        c.rect(16, 21, 32, 27, (66, 75, 70, 255))
        c.outline(16, 21, 32, 27, GOLD_DARK, 2)
        c.rect(20, 26, 10, 7, (34, 45, 45, 255))
        c.rect(34, 26, 9, 7, second + (255,))
        c.rect(20, 37, 23, 5, accent + (255,))
        c.rect(14, 53, 38, 5, (126, 91, 56, 255))
        for x in (18, 27, 36, 45):
            c.rect(x, 56, 4, 4, INK)
    elif slug == "stop-jory":
        c.rect(19, 16, 26, 7, INK)
        c.rect(15, 22, 34, 5, accent + (255,))
        c.rect(22, 27, 20, 12, (39, 50, 67, 255))
        c.rect(18, 38, 28, 19, INK)
        c.rect(22, 40, 20, 14, (53, 67, 82, 255))
        c.rect(27, 30, 3, 3, IVORY)
        c.rect(35, 30, 3, 3, IVORY)
        c.rect(28, 35, 8, 2, GOLD_DARK)
        c.rect(10, 46, 8, 12, second + (255,))
        c.rect(46, 46, 8, 12, second + (255,))
        c.rect(27, 57, 10, 4, GOLD_DARK)
    elif slug == "werewolf":
        draw_symbol(c, "wolf", accent + (255,), second + (255,), IVORY)
    elif slug == "avalon":
        c.rect(20, 13, 24, 27, INK)
        c.rect(23, 17, 18, 21, SILVER)
        c.rect(26, 21, 12, 11, (35, 49, 62, 255))
        c.rect(28, 24, 3, 3, GOLD)
        c.rect(34, 24, 3, 3, GOLD)
        c.rect(27, 35, 10, 3, INK)
        c.rect(17, 39, 30, 17, (61, 93, 113, 255))
        c.rect(12, 44, 8, 12, GOLD_DARK)
        c.rect(44, 44, 8, 12, GOLD_DARK)
        c.rect(29, 55, 7, 7, (112, 78, 51, 255))
        c.rect(28, 6, 8, 8, GOLD)
    elif slug == "secret-hitler":
        c.rect(20, 17, 24, 40, INK)
        c.rect(24, 20, 16, 17, (196, 155, 119, 255))
        c.rect(22, 17, 20, 5, (57, 59, 67, 255))
        c.rect(24, 28, 3, 3, INK)
        c.rect(37, 28, 3, 3, INK)
        c.rect(29, 33, 7, 2, RED)
        c.rect(22, 38, 20, 14, (61, 78, 91, 255))
        c.rect(29, 39, 6, 12, IVORY)
        c.rect(18, 53, 28, 5, GOLD_DARK)
    elif slug == "ok-bridge":
        draw_symbol(c, "bridge", accent + (255,), second + (255,), IVORY)
        c.rect(27, 12, 10, 4, GOLD)
        c.rect(31, 8, 3, 6, GOLD_DARK)
    elif slug == "bartender":
        c.rect(22, 11, 20, 20, (205, 157, 118, 255))
        c.rect(19, 8, 26, 7, INK)
        c.rect(22, 7, 20, 5, (98, 50, 67, 255))
        c.rect(26, 19, 3, 3, INK)
        c.rect(36, 19, 3, 3, INK)
        c.rect(29, 26, 8, 2, RED)
        c.rect(16, 31, 32, 25, INK)
        c.rect(20, 34, 24, 18, IVORY)
        c.rect(26, 34, 12, 17, accent + (255,))
        c.rect(11, 53, 42, 5, GOLD_DARK)
    return c


def make_game_animation(game):
    slug, _, _, _, accent, second, _ = game
    sheet = PixelCanvas(256, 64)
    for frame in range(4):
        c = PixelCanvas(64, 64)
        if slug == "boom":
            size = 8 + frame * 8
            x = (64 - size) // 2
            c.ellipse(x, x, size, size, (241, 68, 44, 255))
            inner = max(4, size - 8)
            c.ellipse((64 - inner) // 2, (64 - inner) // 2, inner, inner, GOLD)
            core = max(2, inner // 2)
            c.rect(32 - core // 2, 32 - core // 2, core, core, IVORY)
            for sx, sy in ((9, 11), (47, 9), (11, 46), (48, 43)):
                offset = frame * 2
                c.rect(sx - offset // 2, sy - offset // 2, 3, 3, second + (255,))
        elif slug == "ticket-to-ride":
            c.rect(0, 50, 64, 4, GOLD_DARK)
            c.rect(0, 59, 64, 4, GOLD_DARK)
            for x in range(2, 64, 10):
                c.rect(x, 50, 3, 13, (112, 82, 57, 255))
            x = 4 + frame * 5
            c.rect(x, 28, 34, 20, INK)
            c.rect(x + 5, 19, 19, 14, accent + (255,))
            c.rect(x + 8, 22, 7, 6, IVORY)
            c.rect(x + 17, 22, 4, 6, IVORY)
            c.rect(x + 23, 32, 12, 13, second + (255,))
            c.ellipse(x + 4, 43, 10, 10, INK)
            c.ellipse(x + 26, 43, 10, 10, INK)
            c.rect(x + 10, 11 - frame, 5, 5, (120, 139, 151, 180))
        elif slug == "coup":
            c.rect(17, 6, 30, 52, INK)
            c.rect(20, 9, 24, 46, (62, 28, 38, 255))
            c.outline(20, 9, 24, 46, GOLD_DARK, 2)
            if frame < 2:
                c.rect(23 + frame * 4, 13, 18 - frame * 8, 38, (125, 44, 58, 255))
                c.rect(26, 25, 12, 12, BORDER)
                c.rect(28, 28, 8, 6, (12, 18, 25, 255))
            else:
                c.rect(24, 15, 16, 18, (224, 175, 128, 255))
                c.rect(22, 11, 20, 8, GOLD_DARK)
                c.rect(25, 8, 4, 7, GOLD)
                c.rect(31, 5, 4, 10, GOLD)
                c.rect(37, 8, 4, 7, GOLD)
                c.rect(27, 22, 3, 3, INK)
                c.rect(35, 22, 3, 3, INK)
                c.rect(29, 28, 8, 2, RED)
            c.rect(25, 43, 14, 4, second + (255,))
        elif slug == "santorini":
            c.rect(20, 48, 24, 9, (54, 116, 100, 255))
            c.rect(23, 40, 18, 8, IVORY)
            if frame >= 1:
                c.rect(25, 32, 14, 8, IVORY)
                c.rect(28, 28, 8, 4, accent + (255,))
            if frame >= 2:
                c.rect(27, 21, 10, 11, IVORY)
                c.rect(29, 18, 6, 4, accent + (255,))
            if frame >= 3:
                c.rect(18, 52, 28, 5, GOLD_DARK)
                c.rect(13, 49, 6, 8, TEAL)
                c.rect(45, 49, 6, 8, TEAL)
        elif slug == "impostor":
            c.ellipse(19, 8, 26, 26, INK)
            c.ellipse(22, 11, 20, 20, IVORY)
            c.rect(26, 17, 14, 9, (27, 54, 78, 255))
            c.rect(17, 35, 30, 19, INK)
            c.rect(21, 36, 22, 14, IVORY)
            c.rect(26, 40, 12, 6, accent + (255,))
            c.rect(13, 40, 7, 10, accent + (255,))
            c.rect(44, 40, 7, 10, accent + (255,))
            scan_y = 13 + frame * 11
            c.rect(12, scan_y, 40, 2, RED)
            if frame == 3:
                c.rect(17, 4, 30, 3, RED)
                c.rect(17, 57, 30, 3, RED)
                c.rect(15, 5, 3, 5, RED)
                c.rect(46, 5, 3, 5, RED)
        elif slug == "the-chameleon":
            draw_symbol(c, "chameleon", accent + (255,), second + (255,), IVORY)
            for x, y in ((22, 28), (30, 31), (37, 27)):
                c.rect(x, y, 4, 4, second + (255,) if frame % 2 else accent + (255,))
            c.rect(9, 15, 3 + frame * 2, 2, IVORY)
        elif slug == "codenames":
            c.rect(12, 7, 40, 50, INK)
            c.rect(16, 11, 32, 42, (27, 38, 51, 255))
            c.outline(16, 11, 32, 42, GOLD_DARK, 2)
            c.rect(21, 17, 22, 4, accent + (255,))
            c.rect(21, 28, 22, 4, second + (255,) if frame >= 2 else BORDER)
            c.rect(21, 39, 22, 4, SKY if frame == 3 else BORDER)
            if frame >= 1:
                c.rect(27, 23, 10, 4, IVORY)
            if frame >= 2:
                c.rect(27, 34, 10, 4, IVORY)
        elif slug == "decrypto":
            c.rect(8, 9, 48, 46, INK)
            c.rect(12, 13, 40, 38, (12, 28, 42, 255))
            c.outline(12, 13, 40, 38, accent + (255,), 2)
            for row in range(4):
                y = 19 + row * 7
                shift = frame * 3
                c.rect(17 + (row * 4 + shift) % 12, y, 8, 3, second + (255,))
                c.rect(31 + (row * 3 + shift) % 10, y, 5, 3, TEAL)
            c.rect(20, 45, 24, 2, GOLD_DARK)
        elif slug == "coop":
            c.rect(10, 9, 44, 46, INK)
            c.rect(14, 13, 36, 38, (32, 49, 62, 255))
            c.outline(14, 13, 36, 38, GOLD_DARK, 2)
            c.ellipse(19, 19, 26, 26, GOLD_DARK)
            c.ellipse(23, 23, 18, 18, (27, 43, 55, 255))
            door_x = 25 + frame * 2
            c.rect(door_x, 26, 12, 18, (42, 61, 73, 255))
            c.rect(door_x + 2, 29, 3, 3, accent + (255,))
            c.rect(door_x + 2, 36, 3, 3, accent + (255,))
            c.rect(43, 16, 5, 5, TEAL if frame == 3 else RED)
        elif slug == "twenty-faces":
            for index in range(4):
                x, y = 5 + (index % 2) * 29, 5 + (index // 2) * 28
                c.rect(x, y, 23, 24, IVORY)
                c.outline(x, y, 23, 24, GOLD_DARK)
                c.rect(x + 5, y + 5, 13, 7, accent + (255,))
                c.rect(x + 7, y + 13, 3, 3, INK)
                c.rect(x + 14, y + 13, 3, 3, INK)
                if index < frame:
                    c.line(x + 3, y + 3, x + 20, y + 21, RED, 2)
                    c.line(x + 20, y + 3, x + 3, y + 21, RED, 2)
        elif slug == "bunker":
            c.rect(12, 10, 40, 44, INK)
            c.rect(16, 14, 32, 36, (54, 64, 61, 255))
            c.outline(16, 14, 32, 36, GOLD_DARK, 2)
            c.rect(23, 20, 18, 18, (25, 34, 35, 255))
            c.rect(20, 17, 24, 4, (224, 76, 70, 255) if frame % 2 else second + (255,))
            c.rect(24, 39, 16, 5, accent + (255,))
            c.rect(18, 48, 28, 3, GOLD_DARK)
        elif slug == "stop-jory":
            c.rect(16, 7, 32, 48, (25, 34, 47, 255))
            c.outline(16, 7, 32, 48, GOLD_DARK, 2)
            spotlight = 8 + frame * 9
            c.rect(32 - spotlight // 2, 11, spotlight, 35, (56, 189, 248, 100 + frame * 35))
            c.rect(27, 20, 10, 14, (31, 40, 52, 255))
            c.rect(24, 16, 16, 5, accent + (255,))
            c.rect(28, 34, 8, 4, GOLD_DARK)
            if frame >= 2:
                c.rect(24, 40, 7, 3, GOLD)
                c.rect(33, 40, 7, 3, GOLD)
                c.rect(29, 39, 6, 5, GOLD_DARK)
        elif slug == "werewolf":
            c.rect(0, 0, 64, 64, (17, 19, 34, 255))
            moon_x = 42 - frame * 7
            c.ellipse(moon_x, 7 + frame * 5, 17, 17, (211, 205, 161, 255))
            if frame < 3:
                c.ellipse(moon_x + 6, 5 + frame * 5, 16, 16, (17, 19, 34, 255))
            c.rect(0, 46, 64, 18, (23, 29, 39, 255))
            for x, h in ((4, 16), (17, 22), (42, 19), (54, 25)):
                c.rect(x, 46 - h, 5, h, (31, 40, 48, 255))
            if frame == 3:
                c.rect(11, 40, 3, 6, GOLD)
                c.rect(24, 36, 3, 10, GOLD)
        elif slug == "avalon":
            c.rect(9, 8, 46, 48, INK)
            c.rect(13, 12, 38, 40, (36, 51, 65, 255))
            c.outline(13, 12, 38, 40, GOLD_DARK, 2)
            c.rect(20, 18, 24, 22, (54, 83, 103, 255))
            c.rect(25, 21, 14, 10, IVORY)
            c.rect(27, 24, 3, 3, INK)
            c.rect(34, 24, 3, 3, INK)
            c.rect(29, 29, 8, 2, RED)
            c.rect(17, 36, 30, 10, accent + (255,))
            c.rect(28, 15, 8, 4, GOLD if frame == 3 else GOLD_DARK)
            c.rect(21, 48, 22, 3, GOLD_DARK)
        elif slug == "secret-hitler":
            c.rect(14, 7, 36, 50, INK)
            c.rect(18, 11, 28, 42, (40, 35, 39, 255))
            c.outline(18, 11, 28, 42, GOLD_DARK, 2)
            c.rect(23, 17, 18, 4, second + (255,))
            c.rect(24, 26, 16, 15, (62, 55, 58, 255))
            policy_width = (frame + 1) * 3
            c.rect(32 - policy_width // 2, 29, policy_width, 9,
                   accent + (255,) if frame >= 2 else (139, 55, 67, 255))
            c.rect(27, 46, 10, 3, GOLD_DARK)
        elif slug == "ok-bridge":
            c.rect(6, 47, 52, 6, BORDER)
            for index in range(6):
                x = 8 + index * 8
                c.rect(x, 34, 8, 13, GOLD_DARK)
                c.rect(x + 1, 35, 6, 8, (48, 67, 78, 255))
                if index < frame + 1:
                    c.rect(x + 1, 35, 6, 8, accent + (255,) if frame < 2 else second + (255,))
            c.rect(5, 17, 12, 5, accent + (255,))
            c.rect(47, 17, 12, 5, second + (255,))
            c.rect(30, 24, 4, 9, GOLD)
        elif slug == "bartender":
            c.rect(0, 50, 64, 14, (38, 25, 39, 255))
            c.rect(16, 50, 32, 5, GOLD_DARK)
            c.rect(20 + frame * 4, 34, 12, 16, INK)
            c.rect(23 + frame * 4, 38, 6, 9, accent + (255,))
            c.rect(8 + frame * 5, 27, 12, 9, IVORY)
            c.rect(9 + frame * 5, 29, 10, 4, second + (255,))
            c.rect(12 + frame * 5, 36, 4, 14, GOLD_DARK)
        sheet.blit(c, frame * 64, 0)
    return sheet


def make_ui_kit():
    c = PixelCanvas(192, 96, SLATE)
    # Three button states, a panel sample, a card frame, and a status badge.
    for y, color in ((7, GOLD), (27, TEAL), (47, RED)):
        c.rect(5, y + 2, 82, 14, INK)
        c.rect(5, y, 82, 14, BORDER)
        c.rect(7, y + 2, 78, 10, color)
        c.rect(11, y + 4, 70, 2, tuple(min(255, v + 35) for v in color[:3]) + (255,))
        c.rect(7, y + 11, 78, 3, tuple(max(0, v - 50) for v in color[:3]) + (255,))
    c.rect(98, 7, 86, 52, INK)
    c.rect(100, 9, 82, 48, PANEL)
    c.outline(100, 9, 82, 48, GOLD_DARK, 2)
    c.rect(106, 16, 70, 3, BORDER)
    c.rect(106, 24, 52, 3, BORDER)
    c.rect(106, 32, 62, 3, BORDER)
    c.rect(106, 46, 31, 5, TEAL)
    c.rect(5, 70, 48, 20, INK)
    c.rect(7, 72, 44, 16, PANEL)
    c.outline(7, 72, 44, 16, GOLD, 2)
    c.rect(62, 71, 20, 18, INK)
    c.rect(65, 73, 14, 14, GOLD)
    c.rect(69, 77, 6, 6, PANEL)
    c.ellipse(100, 69, 19, 19, INK)
    c.ellipse(103, 72, 13, 13, AMBER)
    c.ellipse(106, 75, 7, 7, PANEL)
    c.rect(124, 72, 60, 15, INK)
    c.rect(126, 74, 56, 11, BORDER)
    c.rect(128, 76, 52, 7, RED)
    return c.resize_nearest(2)


def make_timer():
    c = PixelCanvas(32, 32)
    c.ellipse(4, 4, 24, 24, BORDER)
    c.ellipse(6, 6, 20, 20, GOLD)
    c.ellipse(9, 9, 14, 14, PANEL)
    c.rect(14, 2, 4, 4, GOLD_DARK)
    c.rect(13, 14, 3, 7, IVORY)
    c.rect(15, 18, 7, 3, IVORY)
    return c.resize_nearest(2)


def make_loading_background():
    c = PixelCanvas(160, 90)
    for y in range(90):
        color = (11, 13, 18, 255) if y < 45 else (20, 24, 33, 255)
        c.rect(0, y, 160, 1, color)
    for x, y in ((14, 15), (38, 28), (122, 18), (145, 42), (73, 12), (97, 34)):
        c.rect(x, y, 2, 2, GOLD)
    c.rect(37, 66, 86, 3, BORDER)
    c.rect(43, 61, 74, 3, GOLD_DARK)
    c.rect(50, 54, 60, 3, GOLD)
    c.rect(58, 46, 44, 3, GOLD_DARK)
    c.rect(67, 37, 26, 3, GOLD)
    c.rect(78, 28, 5, 7, TEAL)
    c.rect(14, 79, 132, 2, BORDER)
    return c.resize_nearest(2)


def make_animation_sheet(kind):
    sheet = PixelCanvas(256, 64)
    for frame in range(4):
        c = PixelCanvas(64, 64)
        if kind == "splash_screen":
            c.rect(0, 0, 64, 64, (11, 13, 18, 255))
            c.ellipse(17 - frame, 17 - frame, 30 + frame * 2, 30 + frame * 2,
                      (142, 111, 50, 90 + frame * 35))
            inner = 18 + frame
            c.ellipse((64 - inner) // 2, (64 - inner) // 2, inner, inner, (11, 13, 18, 255))
            c.rect(28, 19, 8, 26, GOLD_DARK)
            c.rect(19, 28, 26, 8, GOLD_DARK)
            c.rect(29, 21, 6, 22, GOLD)
            c.rect(21, 29, 22, 6, GOLD)
            for x, y in ((9, 10), (49, 12), (11, 47), (47, 45)):
                c.rect(x + (frame % 2), y, 3, 3, IVORY if frame % 2 else TEAL)
        elif kind == "game_selection":
            for index in range(4):
                x = 4 + index * 15
                c.rect(x, 12, 12, 40, INK)
                c.rect(x + 2, 14, 8, 36, PANEL)
                c.outline(x + 2, 14, 8, 36,
                          GOLD if index == frame else BORDER,
                          2 if index == frame else 1)
                c.rect(x + 4, 20, 4, 8, TEAL if index == frame else BORDER)
                c.rect(x + 4, 33, 4, 2, SILVER)
                c.rect(x + 4, 38, 4, 2, SILVER)
            c.rect(4 + frame * 15, 8, 12, 3, GOLD)
        elif kind == "game_introduction":
            c.rect(7, 7, 50, 50, INK)
            c.rect(11, 11, 42, 42, PANEL)
            c.outline(11, 11, 42, 42, GOLD_DARK, 2)
            panel_width = max(3, 18 - frame * 5)
            c.rect(14, 15, panel_width, 34, (20, 29, 42, 255))
            c.rect(50 - panel_width, 15, panel_width, 34, (20, 29, 42, 255))
            c.ellipse(24, 21, 16, 16, GOLD if frame == 3 else TEAL)
            c.rect(27, 40, 10, 3, SILVER)
            if frame < 3:
                c.rect(29, 25, 6, 8, INK)
        elif kind == "voting":
            c.rect(8, 8, 48, 48, INK)
            c.rect(12, 12, 40, 40, PANEL)
            c.outline(12, 12, 40, 40, GOLD_DARK, 2)
            c.rect(17, 18, 30, 4, BORDER)
            c.rect(17, 27, 30, 4, BORDER)
            for index in range(frame + 1):
                c.rect(18 + index * 7, 38, 5, 7, TEAL if index % 2 == 0 else SKY)
            c.rect(18, 48, 8 + frame * 7, 2, GOLD)
        elif kind == "timer_warning":
            size = 22 + frame * 3
            inset = (64 - size) // 2
            ring_color = (245, 158, 11, 150 + frame * 35) if frame < 2 else (225, 29, 72, 220)
            c.ellipse(inset, inset, size, size, ring_color)
            inner = max(4, size - 6)
            c.ellipse((64 - inner) // 2, (64 - inner) // 2, inner, inner, (0, 0, 0, 0))
            c.ellipse(20, 20, 24, 24, PANEL)
            c.outline(20, 20, 24, 24, GOLD, 2)
            c.rect(30, 24, 4, 10 + (frame % 2) * 2, IVORY)
            c.rect(32, 32, 8, 4, IVORY)
        elif kind == "secret_reveal":
            c.rect(15, 7, 34, 50, INK)
            c.rect(18, 10, 28, 44, PANEL)
            c.outline(18, 10, 28, 44, GOLD_DARK, 2)
            reveal_width = (frame + 1) * 5
            c.rect(32 - reveal_width // 2, 15, reveal_width, 34, (45, 212, 191, 255))
            c.rect(27, 24, 10, 13, IVORY)
            c.rect(29, 26, 3, 3, GOLD)
            c.rect(33, 26, 2, 2, GOLD)
            if frame < 3:
                c.rect(11 + frame * 5, 13, 3, 3, IVORY)
                c.rect(46 - frame * 4, 42, 3, 3, GOLD)
        elif kind == "phase_transition":
            c.rect(0, 0, 64, 64, (11, 13,  18, 255))
            c.rect(0, 0, 64, 10, (20, 24, 33, 255))
            c.rect(0, 52, 64, 12, (20, 24, 33, 255))
            reveal = frame * 14
            c.rect(32 - reveal, 12, reveal * 2, 40, (28, 34, 48, 255))
            c.ellipse(24, 19, 16, 16, GOLD if frame == 3 else SILVER)
            c.ellipse(30, 16, 14, 14, (11, 13, 18, 255))
            c.rect(7, 43, 4, 9, BORDER)
            c.rect(15, 37, 5, 15, BORDER)
            c.rect(44, 40, 4, 12, BORDER)
            c.rect(53, 34, 5, 18, BORDER)
        elif kind == "victory":
            center = 32
            extent = 6 + frame * 5
            c.rect(center - 3, center - 3, 6, 6, GOLD)
            c.rect(center - extent, center - 1, extent - 4, 3, GOLD)
            c.rect(center + 4, center - 1, extent - 4, 3, GOLD)
            c.rect(center - 1, center - extent, 3, extent - 4, GOLD)
            c.rect(center - 1, center + 4, 3, extent - 4, GOLD)
            c.rect(11 + frame * 2, 13, 4, 4, IVORY)
            c.rect(47 - frame * 2, 45, 4, 4, TEAL)
            c.rect(15, 43 - frame, 3, 3, second_color(kind))
        elif kind == "defeat":
            c.rect(29, 12, 6, 40, (225, 29, 72, 80 + frame * 40))
            c.line(31, 16, 23 + frame, 27, RED, 2)
            c.line(23 + frame, 27, 34, 35, RED, 2)
            c.line(34, 35, 27 - frame, 48, RED, 2)
            c.rect(10 + frame * 3, 20 + frame, 3, 3, (225, 29, 72, 190))
            c.rect(49 - frame * 2, 38 - frame, 3, 3, (245, 158, 11, 180))
        sheet.blit(c, frame * 64, 0)
    return sheet


def second_color(kind):
    return TEAL if kind == "victory" else RED


def write_wave(path, samples, rate=22050):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(b"".join(struct.pack("<h", max(-32767, min(32767, int(s * 32767))))
                                 for s in samples))


def synth_notes(notes, rate=22050, volume=0.16):
    samples = []
    for freq, duration, kind in notes:
        count = int(rate * duration)
        for i in range(count):
            t = i / rate
            phase = (t * freq) % 1.0
            if kind == "square":
                value = 1.0 if phase < 0.5 else -1.0
            elif kind == "triangle":
                value = 1.0 - 4.0 * abs(phase - 0.5)
            else:
                value = math.sin(phase * math.tau)
            fade = min(1.0, i / max(1, int(rate * 0.008)),
                       (count - i) / max(1, int(rate * 0.025)))
            samples.append(value * volume * fade)
        samples.extend([0.0] * int(rate * 0.012))
    return samples


SFX = {
    "ui_click": [(880, .055, "square"), (1175, .045, "square")],
    "ui_hover": [(660, .065, "triangle")],
    "phase_start": [(392, .12, "triangle"), (587, .16, "triangle")],
    "timer_tick": [(880, .07, "square")],
    "timer_warning": [(740, .12, "square"), (587, .12, "square"), (740, .12, "square")],
    "vote_start": [(330, .13, "square"), (440, .13, "square"), (554, .18, "triangle")],
    "vote_confirm": [(660, .07, "square"), (880, .1, "triangle")],
    "secret_reveal": [(392, .10, "triangle"), (523, .10, "triangle"), (784, .2, "square")],
    "success": [(523, .10, "triangle"), (659, .10, "triangle"), (784, .18, "triangle")],
    "failure": [(392, .14, "triangle"), (311, .16, "triangle"), (233, .22, "triangle")],
    "victory": [(523, .12, "square"), (659, .12, "square"), (784, .12, "triangle"), (1047, .35, "triangle")],
    "defeat": [(392, .16, "triangle"), (349, .16, "triangle"), (294, .24, "triangle"), (196, .36, "triangle")],
    "game_start": [(262, .10, "square"), (392, .10, "square"), (523, .2, "triangle")],
    "games/boom/boom_pop": [(180, .09, "square"), (120, .16, "triangle")],
    "games/ticket-to-ride/train_whistle": [(784, .18, "triangle"), (659, .24, "triangle")],
    "games/coup/card_reveal": [(523, .07, "square"), (698, .11, "triangle")],
    "games/santorini/build_place": [(220, .045, "square"), (440, .08, "triangle")],
    "games/impostor/impostor_detect": [(660, .08, "square"), (990, .11, "square"), (1320, .14, "triangle")],
    "games/decrypto/cipher_decrypt": [(330, .06, "square"), (494, .06, "square"), (659, .12, "triangle")],
    "games/bunker/bunker_alarm": [(440, .12, "square"), (330, .12, "square"), (440, .12, "square")],
    "games/werewolf/werewolf_night": [(196, .24, "triangle"), (147, .3, "triangle")],
    "games/bartender/tavern_glass": [(1047, .045, "square"), (1318, .075, "triangle")],
    "games/the-chameleon/disguise_shift": [(440, .08, "triangle"), (554, .09, "triangle")],
    "games/codenames/clue_found": [(587, .07, "square"), (784, .12, "triangle")],
    "games/coop/mission_complete": [(392, .08, "triangle"), (523, .08, "triangle"), (659, .16, "triangle")],
    "games/twenty-faces/candidate_eliminated": [(494, .08, "square"), (370, .12, "triangle")],
    "games/stop-jory/arrest_confirm": [(330, .07, "square"), (440, .07, "square"), (659, .14, "triangle")],
    "games/avalon/quest_result": [(440, .08, "triangle"), (587, .08, "triangle"), (740, .15, "triangle")],
    "games/secret-hitler/policy_stamp": [(294, .055, "square"), (220, .09, "triangle")],
    "games/ok-bridge/point_score": [(523, .06, "square"), (659, .06, "square"), (784, .11, "triangle")],
}


def make_bgm(path, notes, rate=22050, beat=.45):
    pattern = []
    for note in notes:
        pattern.extend([(note, beat * .88, "triangle")])
    samples = synth_notes(pattern, rate, volume=.08)
    # Fade both boundaries to avoid a click when the phrase is looped.
    fade_n = min(int(rate * .06), len(samples) // 4)
    for i in range(fade_n):
        gain = i / max(1, fade_n)
        samples[i] *= gain
        samples[-1 - i] *= gain
    write_wave(path, samples, rate)


BGM = {
    "mystery": [392, 466, 523, 466, 349, 392, 466, 392],
    "fantasy": [392, 523, 587, 659, 587, 523, 440, 523],
    "sci_fi": [220, 330, 440, 494, 440, 330, 262, 330],
    "adventure": [392, 494, 587, 659, 587, 494, 440, 494],
    "arcade_party": [523, 659, 784, 659, 587, 740, 880, 740],
    "dark_atmosphere": [196, 233, 262, 233, 175, 196, 220, 196],
    "victory": [523, 659, 784, 1047, 880, 784, 659, 784],
    "defeat": [392, 349, 294, 233, 262, 233, 196, 175],
}


def main():
    manifest = {
        "style": "Dark retro pixel art; crisp nearest-neighbor scaling; original generated artwork/audio.",
        "palette": {
            "obsidian": "#0B0D12", "slate_night": "#141821",
            "elevated_night": "#1C2230", "border": "#2A3244",
            "gold_brass": "#D4A853", "gold_muted": "#8E6F32",
            "arcane_teal": "#2DD4BF", "crimson_threat": "#E11D48",
            "sky_accent": "#38BDF8", "amber_warn": "#F59E0B",
            "ivory": "#F3F4F6", "silver": "#9CA3AF"
        },
        "games": [],
        "common": [],
        "animations": [],
        "audio": []
    }

    for game in GAMES:
        slug, title, theme, bg, accent, second, symbol = game
        icon = make_icon(game)
        cover = make_cover(game, icon)
        icon_path = GAMES_DIR / slug / f"{slug.replace('-', '_')}_icon.png"
        cover_path = GAMES_DIR / slug / f"{slug.replace('-', '_')}_cover.png"
        icon.save_png(icon_path)
        cover.save_png(cover_path)
        manifest["games"].append({
            "id": slug, "title": title, "theme": theme,
            "assets": [
                {"name": icon_path.name, "path": str(icon_path.relative_to(ROOT)),
                 "function": f"Transparent pixel-art game icon for {title}.",
                 "dimensions": "128x128", "format": "PNG"},
                {"name": cover_path.name, "path": str(cover_path.relative_to(ROOT)),
                 "function": f"Title-free landscape cover for {title}; reserve left-side negative space for app-rendered title.",
                 "dimensions": "512x288", "format": "PNG"}
            ]
        })
        background_name, sprite_name, animation_name = GAME_SPECIFIC_ASSETS[slug]
        background_path = GAMES_DIR / slug / f"{slug.replace('-', '_')}_background_{background_name}.png"
        sprite_path = GAMES_DIR / slug / f"{slug.replace('-', '_')}_sprite_{sprite_name}.png"
        animation_path = GAMES_DIR / slug / f"{slug.replace('-', '_')}_{animation_name}_spritesheet.png"
        background = make_game_background(game)
        sprite = make_game_sprite(game)
        animation = make_game_animation(game)
        background.save_png(background_path)
        sprite.save_png(sprite_path)
        animation.save_png(animation_path)
        manifest["games"][-1]["assets"].extend([
            {"name": background_path.name, "path": str(background_path.relative_to(ROOT)),
             "function": f"Game-specific {background_name} scene for {title}.",
             "dimensions": "1280x720", "format": "PNG"},
            {"name": sprite_path.name, "path": str(sprite_path.relative_to(ROOT)),
             "function": f"Transparent {sprite_name} gameplay sprite for {title}.",
             "dimensions": "64x64", "format": "PNG"},
            {"name": animation_path.name, "path": str(animation_path.relative_to(ROOT)),
             "function": f"Four-frame {animation_name.replace('_', ' ')} gameplay effect for {title}.",
             "dimensions": "256x64", "format": "PNG",
             "frame_size": "64x64", "frame_count": 4,
             "layout": "horizontal", "suggested_playback_fps": 6,
             "suggested_hold_final_ms": 1333, "suggested_duration_ms": 2000}
        ])

    shared = [
        (COMMON / "ui" / "ui_kit.png", make_ui_kit(), "Pixel button states, panel, card frame, and status badge atlas."),
        (COMMON / "icons" / "timer.png", make_timer(), "Pixel timer icon for countdown UI."),
        (COMMON / "backgrounds" / "loading_background.png", make_loading_background(), "Reusable dark pixel-art loading background.")
    ]
    for path, image, purpose in shared:
        image.save_png(path)
        manifest["common"].append({
            "name": path.name, "path": str(path.relative_to(ROOT)),
            "function": purpose, "dimensions": f"{image.width}x{image.height}", "format": "PNG"
        })

    animation_specs = {
        "splash_screen": "Short pixel crest flourish for the app splash screen.",
        "game_selection": "Move the highlight across game cards without auto-selecting a game.",
        "game_introduction": "Reveal the selected game's visual card before its existing intro screen.",
        "voting": "Show vote tokens accumulating as players confirm their votes.",
        "timer_warning": "Pulse the countdown frame when time is low.",
        "secret_reveal": "Reveal hidden information as a short four-frame card transition.",
        "phase_transition": "Transition between game phases with a compact night/day-style wipe.",
        "victory": "Brief pixel burst for a confirmed success or victory event.",
        "defeat": "Brief restrained pixel effect for a confirmed failure or defeat event."
    }
    for name, purpose in animation_specs.items():
        path = COMMON / "animations" / f"{name}_spritesheet.png"
        image = make_animation_sheet(name)
        image.save_png(path)
        manifest["animations"].append({
            "name": path.name, "path": str(path.relative_to(ROOT)),
            "function": purpose, "dimensions": "256x64", "format": "PNG",
            "frame_size": "64x64", "frame_count": 4,
            "layout": "horizontal", "suggested_playback_fps": 6,
            "suggested_hold_final_ms": 1333, "suggested_duration_ms": 2000
        })

    for name, notes in SFX.items():
        if name.startswith("games/"):
            _, game_slug, sound_name = name.split("/", 2)
            path = AUDIO / "games" / game_slug / f"{sound_name}.wav"
        else:
            path = AUDIO / "common" / f"{name}.wav"
        write_wave(path, synth_notes(notes))
        manifest["audio"].append({
            "name": path.name, "path": str(path.relative_to(ROOT)),
            "function": f"Original low-volume chiptune cue: {name.replace('/', ' ')}.",
            "format": "WAV", "sample_rate_hz": 22050, "channels": 1, "bit_depth": 16
        })

    for name, notes in BGM.items():
        path = AUDIO / "music" / f"{name}.wav"
        make_bgm(path, notes)
        manifest["audio"].append({
            "name": path.name, "path": str(path.relative_to(ROOT)),
            "function": f"Original optional chiptune loop for the {name.replace('_', ' ')} category.",
            "format": "WAV", "sample_rate_hz": 22050, "channels": 1, "bit_depth": 16,
            "loop": True
        })

    (ROOT / "asset_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
