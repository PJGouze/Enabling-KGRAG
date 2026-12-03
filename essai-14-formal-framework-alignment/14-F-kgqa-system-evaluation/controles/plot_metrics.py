"""Generate a standalone plot of selected performance dimensions using Pillow."""
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parents[1]


def main(directory):
    metrics = json.loads((directory / "outputs/metrics.json").read_bytes())
    rows = {r["value"]: r for r in metrics if r["dimension"] == "snapshot"
            and r["mode"] == "oracle" and r["system"] == "lexical-neighborhood"}
    panels = [
        ("Exact answer match", "exact_match", "#147D75"),
        ("Sufficient evidence", "sufficient", "#416CC0"),
        ("Exhaustive evidence", "exhaustive", "#7D57AA"),
    ]
    img = Image.new("RGB", (1480, 545), "#FFFFFF")
    draw = ImageDraw.Draw(img)
    font_dir = Path("/usr/share/fonts/truetype/dejavu")
    title = ImageFont.truetype(str(font_dir / "DejaVuSans-Bold.ttf"), 32)
    subtitle = ImageFont.truetype(str(font_dir / "DejaVuSans.ttf"), 18)
    bold = ImageFont.truetype(str(font_dir / "DejaVuSans-Bold.ttf"), 20)
    text = ImageFont.truetype(str(font_dir / "DejaVuSans.ttf"), 17)
    draw.text((40, 30), "Lexical neighborhood KGQA by snapshot", font=title, fill="#19263D")
    draw.text((40, 80), "Oracle entity linking · pooled context conditions · instance-weighted estimates",
              font=subtitle, fill="#44546C")
    snapshots = ("org", "org-negative", "nobel-small", "nobel-full")
    for j, (label, metric, color) in enumerate(panels):
        left = 230 + j * 405
        draw.text((left, 136), label, font=bold, fill="#19263D")
        for i, snap in enumerate(snapshots):
            row = rows[snap]
            y = 201 + i * 69
            stat = row[metric]
            if j == 0:
                draw.text((40, y - 2), snap, font=bold, fill="#19263D")
                draw.text((40, y + 24), f"{row['instances']} instances", font=text, fill="#44546C")
            draw.rounded_rectangle((left, y, left + 278, y + 19), radius=8, fill="#E8EEF5")
            if stat["value"] is not None:
                width = round(278 * stat["value"])
                if width:
                    draw.rounded_rectangle((left, y, left + width, y + 19), radius=8, fill=color)
                percent = f"{stat['value']:.1%}"
            else:
                percent = "—"
            draw.text((left + 289, y - 1), percent, font=text, fill="#19263D")
            draw.text((left, y + 24), f"n = {stat['instances_defined']} defined instances", font=text, fill="#44546C")
    draw.text((40, 493), "Sufficiency and exhaustiveness are evaluated on positive references. Bars are separate metrics.",
              font=subtitle, fill="#44546C")
    img.save(directory / "outputs/performance-by-snapshot.png")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
