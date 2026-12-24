from __future__ import annotations

import re
import textwrap
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "documentation" / "JARVIS-User-Guide.md"
OUTPUT = ROOT / "documentation" / "JARVIS-User-Guide.pdf"


def esc(value: str) -> str:
    return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def pages_from_markdown() -> list[list[tuple[int, str]]]:
    lines: list[tuple[int, str]] = []
    for raw in SOURCE.read_text(encoding="utf-8").splitlines():
        line = re.sub(r"[#*`]", "", raw).strip()
        if not line:
            lines.append((0, ""))
            continue
        if line.startswith("- ") or re.match(r"\d+\. ", line):
            line = "• " + line
        width = 78 if len(lines) == 0 else 88
        lines.extend((0, part) for part in textwrap.wrap(line, width=width) or [""])
    pages: list[list[tuple[int, str]]] = [[]]
    used = 0
    for line in lines:
        if used >= 43:
            pages.append([])
            used = 0
        pages[-1].append(line)
        used += 1
    return pages


def make_pdf() -> bytes:
    pages = pages_from_markdown()
    objects: list[bytes] = []
    page_count = len(pages)
    font_object = 3 + page_count * 2
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    kids = " ".join(f"{3 + index * 2} 0 R" for index in range(page_count))
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {page_count} >>".encode())
    for index, lines in enumerate(pages):
        page_object = 3 + index * 2
        content_object = page_object + 1
        objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 {font_object} 0 R >> >> /Contents {content_object} 0 R >>".encode())
        commands = ["BT", "/F1 20 Tf", "54 730 Td"]
        first = True
        for _, line in lines:
            if first:
                commands.append(f"({esc(line)}) Tj")
                first = False
            else:
                commands.extend(["0 -16 Td", "/F1 11 Tf", f"({esc(line)}) Tj"])
        commands.append("ET")
        stream = "\n".join(commands).encode("latin-1", "replace")
        objects.append(b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    output = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output.extend(f"{number} 0 obj\n".encode())
        output.extend(body)
        output.extend(b"\nendobj\n")
    xref = len(output)
    output.extend(f"xref\n0 {len(objects) + 1}\n".encode())
    output.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode())
    output.extend(f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return bytes(output)


def main() -> None:
    OUTPUT.write_bytes(make_pdf())


if __name__ == "__main__":
    main()
