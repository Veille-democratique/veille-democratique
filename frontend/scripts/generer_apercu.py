"""Image d'aperçu Open Graph (1200 × 630) de Veille démocratique : public/images/apercu-1200x630.png.

Logo du porteur en monochrome (charte : couleur --accent, drapeau d'une couleur unie), nom du site et mention
« non officiel » aux couleurs du bandeau. Police Noto Sans (SIL OFL), rendue en pixels.
Source du logo hors dépôt : images/logo_drapeau_gris_uni_887px.png.

    python3 frontend/scripts/generer_apercu.py images/logo_drapeau_gris_uni_887px.png
"""

import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

L, H = 1200, 630
FOND, ENCRE, ENCRE_DOUCE, ACCENT = "#ffffff", "#1e1e28", "#555a66", "#1f3a93"
ALERTE, FOND_ALERTE = "#8a5a00", "#fff4dc"
POLICE = "/usr/share/fonts/truetype/noto/NotoSans-{}.ttf"
SORTIE = Path(__file__).resolve().parent.parent / "public/images/apercu-1200x630.png"


def logo_monochrome(chemin: str, taille: int) -> Image.Image:
    """Encre du dessin (sombre sur fond clair) devenue opacité, dans la couleur d'accent ; coins transparents
    de l'original conservés."""
    src = Image.open(chemin).convert("RGBA")
    gris = ImageOps.grayscale(src.convert("RGB"))
    encre = ImageOps.autocontrast(ImageOps.invert(gris), cutoff=1)
    # Fond crème de l'original rendu transparent (sinon un carré teinté apparaît derrière le dessin)
    encre = encre.point(lambda v: 0 if v < 40 else min(255, round((v - 40) * 255 / 215)))
    alpha = ImageChops.multiply(encre, src.getchannel("A"))
    mono = Image.new("RGBA", src.size, ACCENT)
    mono.putalpha(alpha)
    return mono.resize((taille, taille), Image.LANCZOS)


def lignes(dessin, texte, police, largeur):
    mots, courant, res = texte.split(" "), "", []  # pas split() : il couperait aux espaces insécables
    for m in mots:
        essai = f"{courant} {m}".strip()
        if dessin.textlength(essai, font=police) <= largeur:
            courant = essai
        else:
            res.append(courant)
            courant = m
    return [*res, courant]


def main(chemin_logo: str) -> None:
    img = Image.new("RGB", (L, H), FOND)
    d = ImageDraw.Draw(img)
    # Bandeau « non officiel », comme en tête de chaque page
    d.rectangle([0, 0, L, 64], fill=FOND_ALERTE)
    d.text((48, 32), "Site citoyen non officiel — sans lien avec l'Assemblée nationale ni le Conseil constitutionnel",
           font=ImageFont.truetype(POLICE.format("Regular"), 22), fill=ALERTE, anchor="lm")
    d.rectangle([0, 64, L, 70], fill=ACCENT)
    logo = logo_monochrome(chemin_logo, 440)
    img.paste(logo, (40, 130), logo)
    x, largeur = 520, L - 520 - 56
    titre = ImageFont.truetype(POLICE.format("Bold"), 58)
    y = 150
    for ligne in lignes(d, "Veille démocratique", titre, largeur):
        d.text((x, y), ligne, font=titre, fill=ENCRE)
        y += 72
    y += 24
    texte = ImageFont.truetype(POLICE.format("Regular"), 30)
    for ligne in lignes(d, "Décisions et débats de l'Assemblée nationale, contrôle du Conseil "
                        "constitutionnel\u00a0: données publiques et sourcées", texte, largeur):
        d.text((x, y), ligne, font=texte, fill=ENCRE_DOUCE)
        y += 42
    d.text((x, H - 60), "veille-democratique.fr", font=ImageFont.truetype(POLICE.format("Bold"), 28),
           fill=ACCENT, anchor="ls")
    img.save(SORTIE, optimize=True)
    print(SORTIE, SORTIE.stat().st_size, "octets")


if __name__ == "__main__":
    main(sys.argv[1])
