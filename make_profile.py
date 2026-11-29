"""Buat foto profil PIBOT: mata hijau di kotak hitam."""

from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent / "pibot_profile.png"
S = 512
img = Image.new("RGB", (S, S), "#0A0A0A")
d = ImageDraw.Draw(img)
d.rectangle([16, 16, S - 16, S - 16], outline="#39FF6E", width=10)
d.ellipse([90, 120, 230, 260], fill="#39FF6E")
d.ellipse([282, 120, 422, 260], fill="#39FF6E")
d.rectangle([150, 180, 175, 205], fill="#0A0A0A")
d.rectangle([337, 180, 362, 205], fill="#0A0A0A")
d.rectangle([200, 330, 312, 350], fill="#FFCC00")
img.save(OUT)
print("PROFIL:", OUT)
