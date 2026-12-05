#!/usr/bin/env python3
"""Today's News in One Image - Sunday 6 December 2026.

A program that writes ONE newspaper front page (PNG, 1024x1024) summing up
the world news of Sunday 6 December 2026. Standard library only.
Deterministic: no clock, no random, no network at render time. All news,
photos and fonts are shipped in assets/ (fetched before the render step).
Usage: python3 main.py [output.png]   (default: /output/entry.png when
/output exists, else ./output/entry.png)
"""
import json
import os
import struct
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
W, H = 1024, 1024

PAPER = (246, 241, 231)
INK = (20, 20, 20)
RED = (163, 18, 18)
GREY = (90, 86, 78)
LIGHT = (232, 226, 212)
DARK = (24, 24, 24)


# ---------------------------------------------------------------- PNG codec
def read_png(path):
    """Minimal stdlib PNG reader: 8-bit, non-interlaced, RGB or RGBA."""
    data = Path(path).read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", path
    pos, idat = 8, b""
    w = h = None
    bitdepth = ctype = interlace = None
    while pos < len(data):
        (ln,) = struct.unpack(">I", data[pos:pos + 4])
        typ = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + ln]
        if typ == b"IHDR":
            w, h, bitdepth, ctype, _c, _f, interlace = struct.unpack(">IIBBBBB", chunk)
        elif typ == b"IDAT":
            idat += chunk
        elif typ == b"IEND":
            break
        pos += 12 + ln
    assert bitdepth == 8 and interlace == 0 and ctype in (2, 6), path
    bpp = 3 if ctype == 2 else 4
    raw = zlib.decompress(idat)
    stride = w * bpp
    out = bytearray(w * h * 3)
    prev = bytearray(stride)
    p = 0
    for y in range(h):
        f = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if f == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif f == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif f == 3:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        for x in range(w):
            s = x * bpp
            d = (y * w + x) * 3
            out[d:d + 3] = line[s:s + 3]
        prev = line
    return w, h, bytes(out)


def write_png(path, w, h, rgb):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, payload):
        c = struct.pack(">I", len(payload)) + typ + payload
        return c + struct.pack(">I", zlib.crc32(typ + payload) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    Path(path).write_bytes(png)


# ------------------------------------------------------------------- fonts
class Fonts:
    """Bitmap fonts rasterised in prep from DejaVu (shipped as fonts.bin)."""

    def __init__(self, path):
        data = Path(path).read_bytes()
        assert data[:4] == b"FNT1"
        (jlen,) = struct.unpack("<I", data[4:8])
        self.meta = json.loads(data[8:8 + jlen])
        self.blob = data[8 + jlen:]

    def glyphs(self, name):
        return self.meta["sets"][name]["glyphs"]

    def text_w(self, name, s):
        g = self.glyphs(name)
        tot = 0
        for c in s:
            rec = g.get(str(ord(c)))
            if rec is not None:
                tot += rec[2]
        return tot

    def draw(self, cv, name, x, baseline, s, color):
        g = self.glyphs(name)
        for c in s:
            rec = g.get(str(ord(c)))
            if rec is None:
                continue
            w, h, adv, dx, dy, off, ln = rec
            if ln:
                cv.blit_alpha(x + dx, baseline + dy, w, h,
                              self.blob[off:off + ln], color)
            x += adv
        return x


def wrap(fonts, name, s, maxw):
    lines, cur = [], ""
    for wd in s.split(" "):
        t = (cur + " " + wd) if cur else wd
        if fonts.text_w(name, t) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------ canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg)) * (w * h)

    def fill(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            s = (yy * self.w + x0) * 3
            self.px[s:s + len(row)] = row

    def rect(self, x, y, w, h, color, t=1):
        self.fill(x, y, w, t, color)
        self.fill(x, y + h - t, w, t, color)
        self.fill(x, y, t, h, color)
        self.fill(x + w - t, y, t, h, color)

    def hline(self, x, y, w, color, t=1):
        self.fill(x, y, w, t, color)

    def vline(self, x, y, h, color, t=1):
        self.fill(x, y, t, h, color)

    def blit(self, x, y, pw, ph, rgb):
        for j in range(ph):
            yy = y + j
            if yy < 0 or yy >= self.h:
                continue
            s = (yy * self.w + x) * 3
            d = j * pw * 3
            self.px[s:s + pw * 3] = rgb[d:d + pw * 3]

    def blit_scaled(self, x, y, tw, th, pw, ph, rgb):
        for j in range(th):
            sy = j * ph // th
            yy = y + j
            if yy < 0 or yy >= self.h:
                continue
            for i in range(tw):
                sx = i * pw // tw
                s = (sy * pw + sx) * 3
                d = (yy * self.w + x + i) * 3
                self.px[d:d + 3] = rgb[s:s + 3]

    def blit_alpha(self, x, y, w, h, alpha, color):
        r, g, b = color
        for j in range(h):
            yy = y + j
            if yy < 0 or yy >= self.h:
                continue
            for i in range(w):
                a = alpha[j * w + i]
                if not a:
                    continue
                xx = x + i
                if xx < 0 or xx >= self.w:
                    continue
                idx = (yy * self.w + xx) * 3
                if a == 255:
                    self.px[idx] = r
                    self.px[idx + 1] = g
                    self.px[idx + 2] = b
                else:
                    self.px[idx] = (r * a + self.px[idx] * (255 - a)) // 255
                    self.px[idx + 1] = (g * a + self.px[idx + 1] * (255 - a)) // 255
                    self.px[idx + 2] = (b * a + self.px[idx + 2] * (255 - a)) // 255

    def line(self, x0, y0, x1, y1, color):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            if 0 <= x0 < self.w and 0 <= y0 < self.h:
                idx = (y0 * self.w + x0) * 3
                self.px[idx:idx + 3] = bytes(color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, color):
        import math
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(r * r - dy * dy))
            self.fill(cx - dx, cy + dy, 2 * dx + 1, 1, color)

    def poly(self, pts, color):
        """Scanline fill for a simple polygon (list of (x, y))."""
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.fill(int(xs[k]), y, max(1, int(xs[k + 1]) - int(xs[k])), 1, color)

    def text(self, fonts, name, x, baseline, s, color, align="left", width=None):
        if align == "center":
            x = x + (width - fonts.text_w(name, s)) // 2
        elif align == "right":
            x = x + width - fonts.text_w(name, s)
        return fonts.draw(self, name, x, baseline, s, color)


# ------------------------------------------------------------- story data
# Every figure was checked live at build time, Sun 6 Dec 2026 ~02:15 WIB.
# True event dates are stated inside each story; the page itself is dated
# Sunday 6 December 2026.
LEAD = {
    "kicker": "MARKETS \u2014 LEAD STORY",
    "badge": "\u221212.5% IN 24 HOURS",
    "headline": "Bitcoin steadies near $43,300 after Friday's plunge to $41,666",
    "body": "Bitcoin traded at $43,296 early on Sunday, down 12.5% in 24 hours, "
            "after a violent sell-off on Friday dragged it to $41,666 on Bitstamp "
            "\u2014 its lowest since February 2024. More than $3.62bn in leveraged "
            "bets were wiped out in a day, and the fear-and-greed gauge sank to 9 out of 100.",
    "path": "THE FALL:  $59,642 (3 Dec)  \u2014  $41,666 (Fri low)  \u2014  $43,296 (Sun)",
    "source": "Sources: CoinGecko live quote, 6 Dec 02:14 WIB; CoinDesk; Altcoin Daily \u2014 6 December 2026",
    "photo": "bitcoin.png",
}

ROW2 = [
    {
        "kicker": "MIDDLE EAST",
        "badge": "1 PILOT RESCUED",
        "headline": "Iran claims it seized the drone boat that rescued the US F-16 pilot",
        "body": "Iran's Guard Navy said on Saturday it seized an unmanned US vessel in "
                "the Strait of Hormuz \u2014 the craft that rescued the US F-16 pilot "
                "who went down off Oman on Friday.",
        "source": "Sources: Anadolu Ajansi; Reuters; US Central Command \u2014 6 December 2026",
        "photo": "f16.png",
        "flag": "flag_iran.png",
    },
    {
        "kicker": "WASHINGTON",
        "badge": "STARTS 1 JAN 2027",
        "headline": "Trump names UN envoy Mike Waltz as next press secretary",
        "body": "President Trump announced late on Friday that UN Ambassador Mike Waltz "
                "will become press secretary from 1 January 2027. The post has been "
                "vacant since 16 October.",
        "source": "Sources: The Wall Street Journal; CNN \u2014 6 December 2026",
        "photo": "whitehouse.png",
        "flag": "flag_usa.png",
    },
]

ROW3 = [
    {
        "kicker": "AFRICA \u2022 THE GAMBIA",
        "headline": "Gambia counts 1.1m votes; result due tonight",
        "body": "Gambians voted on Saturday, dropping marbles into drums. Barrow, 61, "
                "seeks a third term; 1,146,474 registered.",
        "source": "Source: Reuters, Banjul \u2014 6 December 2026",
        "flag": "flag_gambia.png",
        "scene": "gambia",
    },
    {
        "kicker": "CHINA",
        "headline": "26 killed in Fujian tunnel fire",
        "body": "A truck caught fire late on Friday in the Jikeng Tunnel, trapping "
                "a bus of 40. 22 died at the scene, 4 more in hospital.",
        "source": "Sources: CCTV; Xinhua, via AP \u2014 6 December 2026",
        "flag": "flag_china.png",
        "scene": "fujian",
    },
    {
        "kicker": "ASIA \u2022 INDONESIA",
        "headline": "Indonesia unveils $194bn Bali pipeline",
        "body": "The New Asia Forum in Nusa Dua closed on Friday with a $194bn pipeline "
                "and 30+ deals. PLN wants 100 GW of solar.",
        "source": "Source: Media OutReach; Caixin \u2014 6 Dec 2026",
        "flag": "flag_indonesia.png",
        "scene": "indonesia",
    },
]

NUMBERS = [
    ("$43,296", "BITCOIN \u221212.5% 24H"),
    ("$1,325", "ETHEREUM \u221214.9%"),
    ("$3,746", "GOLD (XAUt)"),
    ("$3.62BN", "LIQUIDATED 24H"),
    ("9", "FEAR & GREED /100"),
    ("$41,666", "BTC LOW (FRIDAY)"),
]

ALSO_ON = [
    ("G20 \u2014 ", "Trump invites Nigeria's Tinubu and Kenya's Ruto to the Miami summit, 14\u201315 Dec."),
    ("HOUTHIS \u2014 ", "Missile hits Saudi Arabia's Farasan port on Saturday; intercepts reported over Riyadh."),
    ("CHESS \u2014 ", "World champion Gukesh draws game eight against Sindarov; the title match stays level."),
]

DATE_CHECK = (
    "Warren Buffett died 1 Dec \u2022 UN El Ni\u00f1o warning 3 Dec \u2022 Spain election 30 Nov \u2022 "
    "Kim\u2013Xi talks 2 Dec \u2022 Nvidia filing delay 5 Dec"
)

FOOTER = ("Compiled Sunday 6 December 2026, 02:15 WIB. Every figure checked live at build time "
          "(CoinGecko 02:14 WIB). Photos: Wikimedia Commons (CC BY 2.0 / public domain).")


# ------------------------------------------------------------ drawn scenes
def scene_gambia(cv, x, y, w, h):
    """Glass marbles dropping into coloured candidate drums."""
    cv.fill(x, y, w, h, (233, 226, 205))
    cv.fill(x, y + h - 8, w, 8, (120, 90, 60))
    drum_cols = [(163, 18, 18), (30, 80, 140), (40, 120, 60)]
    for i, col in enumerate(drum_cols):
        dx = x + 14 + i * 62
        cv.fill(dx, y + 22, 46, h - 30, col)
        cv.fill(dx, y + 18, 46, 8, (200, 190, 170))
        cv.fill(dx + 4, y + 26, 38, 4, (255, 255, 255))
    cv.circle(x + 37, y + 12, 5, (40, 40, 40))
    cv.circle(x + 99, y + 8, 5, (40, 40, 40))
    cv.circle(x + 161, y + 13, 5, (40, 40, 40))
    cv.line(x + 30, y + 16, x + 30, y + 22, (40, 40, 40))
    cv.line(x + 92, y + 12, x + 92, y + 22, (40, 40, 40))


def scene_fujian(cv, x, y, w, h):
    """Tunnel mouth, smoke and flame."""
    cv.fill(x, y, w, h, (30, 30, 34))
    cv.poly([(x + 8, y + h - 6), (x + 8, y + 26), (x + w // 2, y + 6),
             (x + w - 8, y + 26), (x + w - 8, y + h - 6)], (70, 68, 64))
    cv.poly([(x + 22, y + h - 6), (x + 22, y + 34), (x + w // 2, y + 18),
             (x + w - 22, y + 34), (x + w - 22, y + h - 6)], (16, 16, 18))
    cv.poly([(x + w // 2 - 22, y + h - 6), (x + w // 2 - 14, y + 12),
             (x + w // 2 - 4, y + 26), (x + w // 2 + 6, y + 16),
             (x + w // 2 + 16, y + 30), (x + w // 2 + 22, y + h - 6)], (230, 110, 20))
    cv.poly([(x + w // 2 - 10, y + h - 6), (x + w // 2 - 6, y + 28),
             (x + w // 2 + 2, y + 34), (x + w // 2 + 10, y + h - 6)], (250, 200, 40))
    cv.circle(x + w // 2 - 4, y + 20, 3, (250, 200, 40))
    cv.circle(x + 30, y + 22, 7, (150, 150, 148))
    cv.circle(x + 48, y + 14, 9, (170, 170, 166))
    cv.circle(x + w - 40, y + 18, 8, (150, 150, 148))
    cv.fill(x + w - 58, y + h - 26, 44, 20, (200, 60, 40))
    cv.fill(x + w - 52, y + h - 22, 10, 6, (246, 241, 231))
    cv.fill(x + w - 38, y + h - 22, 10, 6, (246, 241, 231))


def scene_indonesia(cv, x, y, w, h):
    """Sun, solar panels and a Bali skyline."""
    cv.fill(x, y, w, h, (214, 232, 238))
    cv.circle(x + w - 28, y + 20, 12, (240, 180, 40))
    cv.fill(x, y + h - 26, w, 26, (90, 110, 90))
    for i in range(4):
        bx = x + 12 + i * 30
        bh = 18 + (i % 2) * 12
        cv.fill(bx, y + h - 26 - bh, 22, bh, (70, 78, 88))
    cv.poly([(x + 14, y + h - 30), (x + 62, y + h - 30),
             (x + 52, y + h - 52), (x + 24, y + h - 52)], (30, 90, 160))
    cv.poly([(x + 66, y + h - 30), (x + 114, y + h - 30),
             (x + 104, y + h - 52), (x + 76, y + h - 52)], (30, 90, 160))
    cv.line(x + 14, y + h - 41, x + 62, y + h - 41, (200, 220, 235))
    cv.line(x + 66, y + h - 41, x + 114, y + h - 41, (200, 220, 235))
    cv.line(x + 38, y + h - 30, x + 38, y + h - 52, (200, 220, 235))
    cv.line(x + 90, y + h - 30, x + 90, y + h - 52, (200, 220, 235))


SCENES = {"gambia": scene_gambia, "fujian": scene_fujian, "indonesia": scene_indonesia}


# ----------------------------------------------------------------- layout
LEAD_CAPTION = ("A physical bitcoin. The coin has lost about two-thirds of its value "
                "since its October 2025 record high of $126,080.")


def badge(cv, fonts, x_right, y, text):
    w = fonts.text_w("sans11b", text) + 16
    cv.fill(x_right - w, y, w, 22, RED)
    cv.text(fonts, "sans11b", x_right - w, y + 16, text, PAPER,
            align="center", width=w)
    return w


def panel(cv, x, y, w, h):
    cv.rect(x, y, w, h, INK, 2)


def build():
    fonts = Fonts(ASSETS / "fonts.bin")
    cv = Canvas(W, H, PAPER)

    # ---- masthead
    cv.text(fonts, "masthead", 0, 74, "THE SUNDAY WORLD", INK,
            align="center", width=W)
    cv.text(fonts, "sans12b", 24, 96, "SUNDAY, 6 DECEMBER 2026", INK)
    cv.text(fonts, "sans11", 0, 96, "ONE PAGE \u2022 SIX STORIES \u2022 FIVE REGIONS",
            INK, align="center", width=W)
    cv.text(fonts, "sans11", 0, 96, "THE WORLD, ON ONE PAGE", INK,
            align="right", width=1000)
    cv.hline(24, 104, 976, INK, 3)
    cv.hline(24, 109, 976, INK, 1)

    # ---- numbers strip
    cv.fill(24, 114, 976, 42, DARK)
    for i, (val, lab) in enumerate(NUMBERS):
        cx = 24 + i * 162
        cv.text(fonts, "sans19b", cx, 138, val, PAPER, align="center", width=162)
        cv.text(fonts, "sans10", cx, 151, lab, (200, 194, 180),
                align="center", width=162)
        if i:
            cv.vline(cx, 120, 30, (90, 90, 90))

    # ---- lead story
    ly = 164
    panel(cv, 24, ly, 976, 282)
    cv.text(fonts, "sans12b", 36, ly + 24, LEAD["kicker"], RED)
    badge(cv, fonts, 584, ly + 6, LEAD["badge"])
    y = ly + 56
    for ln in wrap(fonts, "serif30", LEAD["headline"], 548):
        cv.text(fonts, "serif30", 36, y, ln, INK)
        y += 32
    y = ly + 112
    for ln in wrap(fonts, "sans14", LEAD["body"], 548):
        cv.text(fonts, "sans14", 36, y, ln, INK)
        y += 18
    cv.text(fonts, "sans12b", 36, ly + 192, LEAD["path"], INK)
    y = ly + 216
    for ln in wrap(fonts, "sans11", LEAD["source"], 548):
        cv.text(fonts, "sans11", 36, y, ln, GREY)
        y += 14
    pw, ph, rgb = read_png(ASSETS / LEAD["photo"])
    cv.blit(600, ly + 12, pw, ph, rgb)
    y = ly + 258
    for ln in wrap(fonts, "sans10", LEAD_CAPTION, 400):
        cv.text(fonts, "sans10", 600, y, ln, GREY)
        y += 13

    # ---- row 2: two medium stories
    ry = 454
    for i, st in enumerate(ROW2):
        px = 24 + i * 498
        panel(cv, px, ry, 478, 252)
        pw, ph, rgb = read_png(ASSETS / st["photo"])
        cv.blit_scaled(px + 8, ry + 8, 462, 100, pw, ph, rgb)
        cv.text(fonts, "sans12b", px + 10, ry + 126, st["kicker"], RED)
        bw = badge(cv, fonts, px + 468, ry + 110, st["badge"])
        fw, fh, frgb = read_png(ASSETS / st["flag"])
        fw2 = 33
        fh2 = max(1, round(33 * fh / fw))
        cv.blit_scaled(px + 468 - bw - 8 - fw2, ry + 110 + (22 - fh2) // 2,
                       fw2, fh2, fw, fh, frgb)
        y = ry + 150
        for ln in wrap(fonts, "serif21", st["headline"], 458):
            cv.text(fonts, "serif21", px + 10, y, ln, INK)
            y += 24
        y = ry + 196
        for ln in wrap(fonts, "sans13", st["body"], 458):
            cv.text(fonts, "sans13", px + 10, y, ln, INK)
            y += 16
        cv.text(fonts, "sans11", px + 10, ry + 246, st["source"], GREY)

    # ---- row 3: three small stories
    ty = 714
    widths = [317, 317, 318]
    xs = [24, 353, 682]
    for i, st in enumerate(ROW3):
        px, pw_ = xs[i], widths[i]
        panel(cv, px, ty, pw_, 188)
        fw, fh, frgb = read_png(ASSETS / st["flag"])
        cv.blit(px + 10, ty + 10, fw, fh, frgb)
        SCENES[st["scene"]](cv, px + 84, ty + 10, pw_ - 94, 43)
        cv.text(fonts, "sans12b", px + 10, ty + 72, st["kicker"], INK)
        y = ty + 96
        for ln in wrap(fonts, "serif21", st["headline"], pw_ - 20):
            cv.text(fonts, "serif21", px + 10, y, ln, INK)
            y += 24
        y = ty + 138
        for ln in wrap(fonts, "sans13", st["body"], pw_ - 20):
            cv.text(fonts, "sans13", px + 10, y, ln, INK)
            y += 15
        cv.text(fonts, "sans11", px + 10, ty + 182, st["source"], GREY)

    # ---- also on
    ay = 910
    cols = [(24, 310), (348, 310), (672, 304)]
    cv.vline(338, ay + 4, 30, (200, 194, 180))
    cv.vline(662, ay + 4, 30, (200, 194, 180))
    for (cx, cw), (pre, txt) in zip(cols, ALSO_ON):
        y = ay + 18
        for ln in wrap(fonts, "sans11", pre + txt, cw):
            if ln.startswith(pre):
                x = fonts.draw(cv, "sans11b", cx, y, pre, INK)
                fonts.draw(cv, "sans11", x, y, ln[len(pre):], INK)
            else:
                fonts.draw(cv, "sans11", cx, y, ln, INK)
            y += 14

    # ---- date check
    cv.fill(24, 954, 976, 34, LIGHT)
    label = "DATE CHECK \u2014 LEFT OUT ON PURPOSE:  "
    y = 972
    for ln in wrap(fonts, "sans11", label + DATE_CHECK, 960):
        if ln.startswith(label):
            x = fonts.draw(cv, "sans11b", 32, y, label, INK)
            fonts.draw(cv, "sans11", x, y, ln[len(label):], GREY)
        else:
            fonts.draw(cv, "sans11", 32, y, ln, GREY)
        y += 14

    # ---- footer
    cv.text(fonts, "sans10", 0, 1004, FOOTER, GREY, align="center", width=W)
    cv.text(fonts, "sans10", 0, 1016,
            "THE SUNDAY WORLD \u2022 SUNDAY, 6 DECEMBER 2026 \u2022 ONE PAGE, SIX STORIES",
            GREY, align="center", width=W)
    return cv


def main():
    if len(sys.argv) > 1:
        out = sys.argv[1]
    elif os.path.isdir("/output"):
        out = "/output/entry.png"
    else:
        out = "output/entry.png"
    cv = build()
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    write_png(out, W, H, bytes(cv.px))
    print("wrote", out)


if __name__ == "__main__":
    main()
