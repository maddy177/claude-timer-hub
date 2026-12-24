from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "widget" / "assets"
SIZE = 1024
COLORS = ["#FF8A65", "#4DD0C4", "#FFC857", "#8AB4FF"]


def to_rgba(hex_color):
    return tuple(int(hex_color[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def build():
    image = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    draw.rounded_rectangle((40, 40, SIZE - 40, SIZE - 40), radius=230, fill=(16, 22, 34, 255))

    box = (200, 200, SIZE - 200, SIZE - 200)
    gap = 10
    for i, color in enumerate(COLORS):
        start = -90 + i * 90 + gap / 2
        end = start + 90 - gap
        draw.arc(box, start, end, fill=to_rgba(color), width=96)

    return image


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    base = build().resize((256, 256), Image.Resampling.LANCZOS)
    base.save(OUT / "icon.png")
    base.save(
        OUT / "icon.ico",
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    print("Wrote", OUT / "icon.png", "and", OUT / "icon.ico")


if __name__ == "__main__":
    main()