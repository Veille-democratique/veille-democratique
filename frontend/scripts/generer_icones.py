"""Icônes et logos du site, tirés du dessin du porteur : images/logo_drapeau_gris_uni_887px.png.

- icônes en couleurs, drapeau gris uni (charte, exception du 07/11/2026) : favicon.ico (16, 32, 48),
  favicon-32.png, apple-touch-icon.png (180, fond blanc opaque), icone-192.png, icone-512.png ;
- logos de l'en-tête en monochrome (charte) : images/logo-clair-96.png (--accent clair #1f3a93) et
  images/logo-sombre-96.png (--accent sombre #9db1f5), même procédé que l'aperçu Open Graph.

    python3 frontend/scripts/generer_icones.py images/logo_drapeau_gris_uni_887px.png
"""

import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageOps

PUBLIC = Path(__file__).resolve().parent.parent / "public"


def reduire(src: Image.Image, taille: int) -> Image.Image:
    return src.resize((taille, taille), Image.LANCZOS)


def monochrome(src: Image.Image, couleur: str, taille: int) -> Image.Image:
    """Encre du dessin devenue opacité dans la couleur donnée (comme generer_apercu.logo_monochrome), avec une
    pente plus forte : à 96 px, le drapeau gris resterait pâle ; il devient plein, comme sur l'ancien logo."""
    gris = ImageOps.grayscale(src.convert("RGB"))
    encre = ImageOps.autocontrast(ImageOps.invert(gris), cutoff=1)
    encre = encre.point(lambda v: 0 if v < 40 else min(255, round((v - 40) * 255 / 130)))
    alpha = ImageChops.multiply(encre, src.getchannel("A"))
    mono = Image.new("RGBA", src.size, couleur)
    mono.putalpha(alpha)
    return reduire(mono, taille)


def palette(im: Image.Image) -> Image.Image:
    """256 couleurs (comme les icônes précédentes) : fichiers deux fois plus légers, sans écart visible."""
    return im.quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)


def main(chemin: str) -> None:
    src = Image.open(chemin).convert("RGBA")
    palette(reduire(src, 512)).save(PUBLIC / "icone-512.png", optimize=True)
    palette(reduire(src, 192)).save(PUBLIC / "icone-192.png", optimize=True)
    reduire(src, 32).save(PUBLIC / "favicon-32.png", optimize=True)
    reduire(src, 48).save(PUBLIC / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    pomme = Image.new("RGBA", (180, 180), "#ffffff")
    pomme.alpha_composite(reduire(src, 180))
    palette(pomme.convert("RGB")).save(PUBLIC / "apple-touch-icon.png", optimize=True)
    monochrome(src, "#1f3a93", 96).save(PUBLIC / "images/logo-clair-96.png", optimize=True)
    monochrome(src, "#9db1f5", 96).save(PUBLIC / "images/logo-sombre-96.png", optimize=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "images/logo_drapeau_gris_uni_887px.png")
