"""Deny Everything: a cat caught on the keyboard.

Pure standard library version (no Pillow): the PNG is encoded by hand
with zlib + struct, and every shape is rasterised into an RGB buffer.
One close-up frame: a glowing screen full of gibberish, keyboard below,
and a wide-eyed cat sitting on the keys with one paw still planted,
wearing the most innocent expression it can possibly manufacture.
"""
import math
import os
import struct
import zlib
from pathlib import Path

W, H = 1200, 900

# 5x7 pixel font (uppercase glyph shapes; lookup is case-insensitive).
FONT = {
    "a": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "b": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "c": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "d": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "e": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "f": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "g": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "h": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "i": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "j": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "k": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "l": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "m": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "n": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "o": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "p": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "r": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "s": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "t": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "u": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "v": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "w": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "x": ("#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"),
    "y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    ";": (".....", "..#..", "..#..", ".....", "..#..", "..#..", ".#..."),
    ":": (".....", "..#..", "..#..", ".....", "..#..", "..#..", "....."),
    ",": (".....", ".....", ".....", ".....", "..#..", "..#..", ".#..."),
    ".": (".....", ".....", ".....", ".....", ".....", "..#..", "..#.."),
    "[": (".####", ".#...", ".#...", ".#...", ".#...", ".#...", ".####"),
    "]": ("####.", "...#.", "...#.", "...#.", "...#.", "...#.", "####."),
    "\\": ("#....", "#....", ".#...", "..#..", "...#.", "....#", "....#"),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    " ": (".....",) * 7,
}


class Canvas:
    """Minimal RGB rasteriser: spans are filled with slice assignment."""

    def __init__(self, width, height, top, bottom):
        self.w, self.h = width, height
        self.px = bytearray(width * height * 3)
        for y in range(height):  # vertical background gradient
            t = y / max(1, height - 1)
            color = tuple(round(top[i] + (bottom[i] - top[i]) * t)
                          for i in range(3))
            self.span(y, 0, width, color)

    def span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0, x1 = max(0, int(x0)), min(self.w, int(x1))
        if x1 <= x0:
            return
        start = (y * self.w + x0) * 3
        self.px[start:start + (x1 - x0) * 3] = bytes(color) * (x1 - x0)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0), int(y1)):
            self.span(y, x0, x1, color)

    def rounded_rect(self, x0, y0, x1, y1, radius, color):
        r = min(radius, (x1 - x0) // 2, (y1 - y0) // 2)
        for y in range(int(y0), int(y1)):
            if y < y0 + r:
                dy = (y0 + r) - y - 0.5
            elif y >= y1 - r:
                dy = y - (y1 - r) + 0.5
            else:
                dy = 0
            inset = r - math.sqrt(max(0.0, r * r - dy * dy)) if dy else 0
            self.span(y, x0 + inset, x1 - inset, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            half = rx * math.sqrt(1 - t * t)
            self.span(y, cx - half, cx + half, color)

    def polygon(self, points, color):
        ys = [p[1] for p in points]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1]):
                if (ay <= y < by) or (by <= y < ay):
                    nodes.append(ax + (y - ay) * (bx - ax) / (by - ay))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, nodes[i], nodes[i + 1], color)

    def line(self, x0, y0, x1, y1, width, color):
        steps = max(1, int(math.hypot(x1 - x0, y1 - y0)))
        r = max(1.0, width / 2)
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, r, color)

    def arc(self, cx, cy, rx, ry, start, end, width, color):
        sweep = (end - start) % 360 or 360
        steps = max(8, int(sweep * max(rx, ry) / 40))
        prev = None
        for i in range(steps + 1):
            a = math.radians(start + sweep * i / steps)
            point = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.line(prev[0], prev[1], point[0], point[1], width, color)
            prev = point

    def text(self, x, y, s, scale, color):
        for ch in s:
            glyph = FONT.get(ch.lower(), FONT[" "])
            for row, bits in enumerate(glyph):
                for col, bit in enumerate(bits):
                    if bit == "#":
                        self.rect(x + col * scale, y + row * scale,
                                  x + (col + 1) * scale,
                                  y + (row + 1) * scale, color)
            x += 6 * scale


def draw_screen(c):
    # Layered halo so the screen visibly glows against the dark room.
    c.rounded_rect(66, 38, 1134, 452, 44, (24, 34, 58))
    c.rounded_rect(78, 49, 1122, 441, 36, (38, 56, 92))
    c.rounded_rect(90, 60, 1110, 430, 28, (96, 128, 178))   # bezel
    c.rounded_rect(97, 67, 1103, 423, 24, (26, 36, 58))     # glass
    gibberish = ["asdfghjkl;;;;", "qwertyuiop[]\\", "zzzzzzxcvbnm,.",
                 "1111111111111", "ppppppppppppp"]
    for i, row in enumerate(gibberish):
        c.text(140, 100 + i * 62, row, 7, (148, 236, 176))
    # Stacked on the right so the cat's head cannot hide the punchline.
    c.text(922, 322, "sent to:", 3, (255, 176, 124))
    c.text(886, 360, "EVERYONE!", 3, (255, 176, 124))


def draw_keyboard(c):
    # Keyboard first, so the cat can loaf on top of the keys.
    c.rounded_rect(70, 560, 1130, 850, 30, (30, 32, 40))
    c.rounded_rect(76, 566, 1124, 844, 26, (54, 58, 70))
    for r in range(3):
        for col in range(12):
            x, y = 105 + col * 84, 595 + r * 78
            shade = (88, 94, 112) if (r + col) % 2 else (76, 82, 100)
            c.rounded_rect(x, y, x + 68, y + 58, 10, shade)
            c.rounded_rect(x + 5, y + 5, x + 63, y + 22, 7,
                           tuple(min(255, v + 22) for v in shade))
    c.rounded_rect(380, 800, 820, 840, 12, (76, 82, 100))  # space bar


def draw_cat(c):
    fur, cream, pink = (246, 168, 86), (255, 241, 222), (245, 152, 162)
    stripe = (216, 130, 56)
    c.arc(980, 740, 160, 140, 300, 140, 46, fur)       # tail around keyboard
    c.ellipse(605, 635, 275, 165, fur)                 # body loafing on keys
    c.ellipse(605, 695, 135, 95, cream)                # belly
    for x0, x1 in ((392, 372), (818, 838)):            # flank stripes
        c.line(x0, 615, x1, 685, 15, stripe)
    c.ellipse(610, 420, 180, 170, fur)                 # head, turned to camera
    for x in (562, 610, 658):                          # forehead tabby marks
        c.line(x, 282, x, 318, 11, stripe)
    for ear in ([(455, 300), (520, 165), (590, 275)],
                [(765, 300), (700, 165), (630, 275)]):
        c.polygon(ear, fur)
        cx = sum(p[0] for p in ear) / 3
        c.polygon([(cx - 22, 275), (cx, 205), (cx + 22, 275)], pink)
    c.ellipse(610, 497, 90, 77, cream)                 # muzzle
    for ex in (520, 700):                              # huge innocent eyes
        c.ellipse(ex, 405, 52, 60, (255, 255, 255))
        c.ellipse(ex, 408, 30, 40, (42, 92, 62))
        c.ellipse(ex, 408, 13, 23, (15, 15, 15))
        c.ellipse(ex - 12, 388, 10, 10, (255, 255, 255))
    c.polygon([(592, 468), (628, 468), (610, 492)], pink)   # nose
    c.arc(587, 498, 23, 20, 10, 160, 6, (122, 72, 52))      # mouth
    c.arc(632, 498, 23, 20, 20, 170, 6, (122, 72, 52))
    for side in (-1, 1):                               # whiskers
        for dy in (-16, 0, 16):
            c.line(610 + side * 55, 488 + dy, 610 + side * 215,
                   478 + dy * 2, 5, (255, 255, 255))
    c.ellipse(855, 757, 85, 57, fur)                   # paw planted on keys
    for i in range(3):
        c.line(830 + i * 34, 712, 830 + i * 34, 748, 7, stripe)
    c.ellipse(375, 767, 75, 47, fur)                   # other paw tucked
    c.arc(520, 348, 42, 30, 200, 330, 9, (152, 92, 42))     # raised brows
    c.arc(700, 348, 42, 30, 210, 340, 9, (152, 92, 42))


def write_png(canvas, dest):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter type: none
        raw += canvas.px[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", canvas.w, canvas.h,
                                         8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
           + chunk(b"IEND", b""))
    dest.write_bytes(png)


def draw_denial_details(c):
    """Storytelling pass: the evidence the cat is pretending not to see."""
    # Block cursor still blinking after the first row of gibberish.
    c.rect(692, 100, 720, 149, (148, 236, 176))
    # Pressure rings radiating from the paw that is definitely not typing.
    c.arc(855, 757, 98, 68, 0, 360, 5, (255, 196, 110))
    c.arc(855, 757, 114, 80, 15, 345, 4, (214, 150, 84))
    # Two guilty sweat drops flying off the head.
    for cx, cy, s in ((392, 292, 1.0), (836, 268, 0.8)):
        c.polygon([(cx, cy - 34 * s), (cx - 17 * s, cy + 12 * s),
                   (cx + 17 * s, cy + 12 * s)], (140, 205, 245))
        c.ellipse(cx, cy + 14 * s, 17 * s, 19 * s, (140, 205, 245))
        c.ellipse(cx - 6 * s, cy + 8 * s, 5 * s, 8 * s, (225, 245, 255))


def main():
    canvas = Canvas(W, H, (19, 21, 32), (34, 30, 44))
    draw_screen(canvas)
    draw_keyboard(canvas)
    draw_cat(canvas)
    draw_denial_details(canvas)
    if Path("/output").is_dir():
        dest = Path("/output/entry.png")
    elif os.environ.get("MAKEFUN_OUTPUT_DIR"):
        dest = Path(os.environ["MAKEFUN_OUTPUT_DIR"]) / "entry.png"
    else:
        dest = Path("entry.png")
    dest.parent.mkdir(parents=True, exist_ok=True)
    write_png(canvas, dest)
    print(f"wrote {dest} ({W}x{H}) - cat denies everything, stdlib PNG")


if __name__ == "__main__":
    main()
