"""Deny Everything: a cat caught on the keyboard, drawn with Pillow.

One close-up frame: a glowing screen full of gibberish, keyboard below,
and a wide-eyed cat sitting on the keys with one paw still planted,
wearing the most innocent expression it can possibly manufacture.
Revision: screen glow warmed slightly so the denial reads at a glance.
"""
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 900


def font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def draw_screen(d):
    d.rounded_rectangle([90, 60, 1110, 430], 28, fill=(26, 36, 58),
                        outline=(96, 128, 178), width=6)
    gibberish = ["asdfghjkl;;;;", "qwertyuiop[]\\", "zzzzzzxcvbnm,.",
                 "1111111111111", "ppppppppppppp"]
    for i, row in enumerate(gibberish):
        d.text((140, 105 + i * 62), row, font=font(46),
               fill=(148, 236, 176))
    d.text((795, 375), "sent to: EVERYONE!", font=font(32),
           fill=(255, 176, 124))
    pass  # brows are drawn with the cat so they sit on top of the fur


def draw_keyboard(d):
    # Keyboard first, so the cat can loaf on top of the keys.
    d.rounded_rectangle([70, 560, 1130, 850], 30, fill=(54, 58, 70),
                        outline=(30, 32, 40), width=5)
    for r in range(3):
        for c in range(12):
            x, y = 105 + c * 84, 595 + r * 78
            shade = (88, 94, 112) if (r + c) % 2 else (76, 82, 100)
            d.rounded_rectangle([x, y, x + 68, y + 58], 10, fill=shade)
    d.rounded_rectangle([380, 800, 820, 840], 12, fill=(76, 82, 100))


def draw_cat(d):
    fur, cream, pink = (246, 168, 86), (255, 241, 222), (245, 152, 162)
    # tail curling around the keyboard
    d.arc([820, 600, 1140, 880], start=300, end=140, fill=fur, width=46)
    # body loafing across the keys
    d.ellipse([330, 470, 880, 800], fill=fur)
    d.ellipse([470, 600, 740, 790], fill=cream)
    # stripes
    for x in (430, 520, 690, 780):
        d.line([x, 500, x - 18, 575], fill=(216, 130, 56), width=16)
    # head, turned to camera
    d.ellipse([430, 250, 790, 590], fill=fur)
    for ear in ([455, 300, 520, 165, 590, 275], [765, 300, 700, 165, 630, 275]):
        d.polygon(ear, fill=fur)
        cx = sum(ear[::2]) / 3
        d.polygon([cx - 22, 275, cx, 205, cx + 22, 275], fill=pink)
    d.ellipse([520, 420, 700, 575], fill=cream)          # muzzle
    for ex in (520, 700):                                  # huge innocent eyes
        d.ellipse([ex - 52, 345, ex + 52, 465], fill=(255, 255, 255))
        d.ellipse([ex - 30, 368, ex + 30, 448], fill=(42, 92, 62))
        d.ellipse([ex - 13, 385, ex + 13, 432], fill=(15, 15, 15))
        d.ellipse([ex - 22, 378, ex - 2, 398], fill=(255, 255, 255))
    d.polygon([592, 468, 628, 468, 610, 492], fill=pink)  # nose
    d.arc([565, 478, 610, 518], 10, 160, fill=(122, 72, 52), width=6)
    d.arc([610, 478, 655, 518], 20, 170, fill=(122, 72, 52), width=6)
    for side in (-1, 1):                                   # whiskers
        for dy in (-16, 0, 16):
            d.line([610 + side * 55, 488 + dy, 610 + side * 215, 478 + dy * 2],
                   fill=(255, 255, 255), width=5)
    # the incriminating paw, still planted on the keys
    d.ellipse([770, 700, 940, 815], fill=fur)
    for i in range(3):
        d.line([830 + i * 34, 712, 830 + i * 34, 748],
               fill=(216, 130, 56), width=7)
    d.ellipse([300, 720, 450, 815], fill=fur)              # other paw tucked
    # raised brows sell the denial
    d.arc([478, 318, 562, 378], 200, 330, fill=(152, 92, 42), width=9)
    d.arc([658, 318, 742, 378], 210, 340, fill=(152, 92, 42), width=9)


def main():
    img = Image.new("RGB", (W, H), (19, 21, 32))
    d = ImageDraw.Draw(img)
    draw_screen(d)
    draw_keyboard(d)
    draw_cat(d)
    if Path("/output").is_dir():
        dest = Path("/output/entry.png")
    elif os.environ.get("MAKEFUN_OUTPUT_DIR"):
        dest = Path(os.environ["MAKEFUN_OUTPUT_DIR"]) / "entry.png"
    else:
        dest = Path("entry.png")
    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest)
    print(f"wrote {dest} ({W}x{H})")


if __name__ == "__main__":
    main()
