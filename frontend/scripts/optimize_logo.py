"""Recorta márgenes del JPEG oficial. Conserva el fondo claro horneado."""

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1] / "public" / "assets" / "brand"
SOURCE = ROOT / "medicore-logo-original.jpg"


def distance(pixel: tuple[int, int, int], sample: tuple[int, int, int]) -> int:
    return abs(pixel[0] - sample[0]) + abs(pixel[1] - sample[1]) + abs(pixel[2] - sample[2])


def main() -> None:
    image = Image.open(SOURCE).convert("RGB")
    width, height = image.size
    sample = image.getpixel((2, 2))
    pixels = image.load()
    assert pixels is not None
    min_x, min_y, max_x, max_y = width, height, 0, 0
    for y in range(height):
        for x in range(width):
            if distance(pixels[x, y], sample) > 16:
                min_x = min(min_x, x)
                min_y = min(min_y, y)
                max_x = max(max_x, x)
                max_y = max(max_y, y)
    pad = 28
    box = (
        max(0, min_x - pad),
        max(0, min_y - pad),
        min(width, max_x + pad + 1),
        min(height, max_y + pad + 1),
    )
    cropped = image.crop(box)
    cropped.save(ROOT / "medicore-logo.png")
    cropped.save(ROOT / "medicore-logo-light.png")
    side = max(cropped.size)
    square = Image.new("RGB", (side, side), sample)
    square.paste(cropped, ((side - cropped.width) // 2, (side - cropped.height) // 2))
    square.resize((64, 64), Image.Resampling.LANCZOS).save(ROOT / "medicore-favicon.png")
    dark = ROOT / "medicore-logo-dark.png"
    if dark.exists():
        dark.unlink()
    print(f"recorte {box} tamaño {cropped.size}")


if __name__ == "__main__":
    main()
