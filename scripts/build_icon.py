"""Gera o ícone multirresolução a partir dos tokens visuais do MenuMan."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw


def build_icon() -> Path:
    """Renderiza a marca minimalista e salva um ICO para Windows."""
    size = 256
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((0, 0, 255, 255), radius=48, fill="#0B0C0E")
    draw.rounded_rectangle((62, 64, 194, 88), radius=4, fill="#F2F4F6")
    draw.rounded_rectangle((62, 116, 154, 140), radius=4, fill="#F2F4F6")
    draw.rounded_rectangle((62, 168, 194, 192), radius=4, fill="#F2F4F6")
    draw.rounded_rectangle((174, 112, 194, 140), radius=4, fill="#9EABB9")
    target = Path(__file__).resolve().parents[1] / "assets" / "menuman.ico"
    image.save(target, format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    return target


if __name__ == "__main__":
    print(build_icon())
