from __future__ import annotations

import struct
import zlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "resources" / "icons"


def chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def make_png(size: int = 256) -> bytes:
    rows = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            dx = (x - size / 2) / (size / 2)
            dy = (y - size / 2) / (size / 2)
            radius = (dx * dx + dy * dy) ** 0.5
            inside = radius < 0.88
            ring = 0.62 < radius < 0.72
            angular = abs(dx) < 0.09 and -0.45 < dy < 0.48 or abs(dy - 0.35) < 0.08 and -0.25 < dx < 0.42
            if ring or angular:
                color = (0, 240, 255, 255)
            elif inside:
                color = (7, 22, 37, 255)
            else:
                color = (3, 11, 22, 255)
            row.extend(color)
        rows.append(bytes(row))
    raw = b"".join(rows)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def make_ico(png: bytes, size: int = 256) -> bytes:
    header = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack("<BBBBHHII", 0 if size == 256 else size, 0 if size == 256 else size, 0, 0, 1, 32, len(png), 22)
    return header + entry + png


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    png = make_png()
    (OUTPUT / "jarvis.png").write_bytes(png)
    (OUTPUT / "jarvis.ico").write_bytes(make_ico(png))
    (OUTPUT / "jarvis.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256"><rect width="256" height="256" rx="36" fill="#030B16"/><circle cx="128" cy="128" r="82" fill="#071625" stroke="#00F0FF" stroke-width="12"/><path d="M128 70v116M128 186h58" fill="none" stroke="#00F0FF" stroke-width="18" stroke-linecap="square"/></svg>',
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
