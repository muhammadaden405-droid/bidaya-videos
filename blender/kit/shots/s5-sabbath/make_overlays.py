"""Story 5 on-screen cards (transparent 1080x1920 PNGs, laid over the video with ffmpeg). Anton for headlines (as Story 1),
Montserrat for the light meter label and the source line."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FD = "/home/user/Blender Kit/.claude/skills/blender-shots/fonts/"
W, H = 1080, 1920
CREAM, BROWN = (255, 246, 230, 255), (42, 20, 12, 255)


def text_layer(lines):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); ds = ImageDraw.Draw(sh)
    for txt, yc, size, col, font in lines:
        f = ImageFont.truetype(FD + font, size); sw = max(4, size // 16)
        bb = d.textbbox((0, 0), txt, font=f, stroke_width=sw)
        assert bb[2] - bb[0] < W - 160, (txt, bb)
        x = (W - (bb[2] - bb[0])) / 2 - bb[0]; y = yc - (bb[3] - bb[1]) / 2 - bb[1]
        ds.text((x + 4, y + 10), txt, font=f, fill=(20, 8, 4, 170), stroke_width=sw + 2, stroke_fill=(20, 8, 4, 170))
        d.text((x, y), txt, font=f, fill=col or CREAM, stroke_width=sw, stroke_fill=BROWN)
    return Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), im)


def card(path, lines):
    text_layer([(t, y, s, c, "Anton-Regular.ttf") for t, y, s, c in lines]).save(path)


def meter(path, pct, y=560):
    """the crack-of-light meter: a dark slot that fills with light"""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x0, x1, h = 190, 890, 38
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((x0 - 6, y - 2, x1 + 6, y + h + 14), 22, fill=(10, 6, 4, 150))
    im = Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)), im); d = ImageDraw.Draw(im)
    d.rounded_rectangle((x0, y, x1, y + h), 19, fill=(28, 24, 22, 235), outline=(255, 238, 205, 255), width=4)
    if pct > 0:
        fx = x0 + 6 + (x1 - x0 - 12) * pct / 100
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(glow).rounded_rectangle((x0 + 6, y + 6, fx, y + h - 6), 13, fill=(255, 226, 160, 255))
        im = Image.alpha_composite(im, glow.filter(ImageFilter.GaussianBlur(10)))
        d = ImageDraw.Draw(im); d.rounded_rectangle((x0 + 6, y + 6, fx, y + h - 6), 13, fill=(255, 246, 222, 255))
    else:
        d.line((x0 + 30, y + h / 2, x0 + 60, y + h / 2 - 3), fill=(255, 238, 205, 200), width=3)
    lab = text_layer([("LIGHT", y - 40, 46, None, "Anton-Regular.ttf")])
    pc = text_layer([(f"{pct}%", y + h + 52, 64, (255, 226, 150, 255), "Anton-Regular.ttf")])
    Image.alpha_composite(Image.alpha_composite(im, lab), pc).save(path)



card("ov-hook.png", [("WHAT HE SAW OVER", 230, 110, None), ("THIS WALL…", 375, 124, (255, 214, 120, 255))])
for name, txt in (("sabbath", "THE SABBATH"), ("other", "EVERY OTHER DAY"), ("fri", "FRIDAY"), ("sat", "SATURDAY"), ("after", "AFTER THE SABBATH")):
    card(f"ov-{name}.png", [(txt, 300, 96, (255, 214, 120, 255) if name in ("sabbath", "sat") else None)])
card("ov-freeze.png", [("WHAT DID HE SEE?", 280, 116, (255, 214, 120, 255)), ("COMMENT BEFORE IT SHOWS", 1560, 66, None)])
text_layer([("Qur'an, al-A‘rāf 7:163–166", 1720, 36, (255, 240, 215, 235), "Montserrat-Bold.ttf"),
            ("Ibn ‘Abbās, in Tafsīr al-Ṭabarī", 1772, 36, (255, 240, 215, 235), "Montserrat-Bold.ttf")]).save("ov-source.png")
print("ok")
