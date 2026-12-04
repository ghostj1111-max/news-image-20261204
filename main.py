#!/usr/bin/env python3
"""Draw one 1024x1024 PNG summing up the world news of Friday 4 December 2026.

Entry for the make.fun bounty "Sum up 4 December's world news in one image"
(news-image-20261204).

The program uses only the Python 3.13 standard library, reads nothing from the
network, uses no randomness and never looks at the clock, so two runs write
byte-identical output.  It writes /output/entry.png.
"""

from __future__ import annotations

import os
import struct
import sys
import zlib

WIDTH = 1024
HEIGHT = 1024

# ---------------------------------------------------------------------------
# Palette.  Flat ink-on-newsprint colours keep the PNG small and legible.
# ---------------------------------------------------------------------------
PAPER = (0xF2, 0xEE, 0xE4)
INK = (0x15, 0x17, 0x1A)
MUTED = (0x5B, 0x5F, 0x68)
RULE = (0xB4, 0xAE, 0x9F)
PANEL = (0xE7, 0xE1, 0xD4)
RED = (0xB3, 0x2A, 0x22)
BLUE = (0x1F, 0x4E, 0x79)
TEAL = (0x1C, 0x6B, 0x63)
GOLD = (0xC8, 0x8A, 0x1E)
PLUM = (0x5D, 0x2E, 0x62)
SAND = (0xD9, 0xCD, 0xB4)
WHITE = (0xFF, 0xFF, 0xFF)


class Canvas:
    """A plain RGB canvas with the few drawing primitives this image needs."""

    def __init__(self, width: int, height: int, fill: tuple[int, int, int]):
        self.width = width
        self.height = height
        self.buf = bytearray(bytes(fill) * (width * height))

    # -- pixels ------------------------------------------------------------
    def px(self, x: int, y: int, colour: tuple[int, int, int]) -> None:
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.buf[i] = colour[0]
            self.buf[i + 1] = colour[1]
            self.buf[i + 2] = colour[2]

    def rect(self, x: int, y: int, w: int, h: int, colour: tuple[int, int, int]) -> None:
        if w <= 0 or h <= 0:
            return
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.width, x + w)
        y1 = min(self.height, y + h)
        if x0 >= x1 or y0 >= y1:
            return
        row = bytes(colour) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.width + x0) * 3
            self.buf[i:i + len(row)] = row

    def frame(self, x: int, y: int, w: int, h: int, t: int,
              colour: tuple[int, int, int]) -> None:
        self.rect(x, y, w, t, colour)
        self.rect(x, y + h - t, w, t, colour)
        self.rect(x, y, t, h, colour)
        self.rect(x + w - t, y, t, h, colour)

    def hline(self, x: int, y: int, w: int, t: int,
              colour: tuple[int, int, int]) -> None:
        self.rect(x, y, w, t, colour)

    def vline(self, x: int, y: int, h: int, t: int,
              colour: tuple[int, int, int]) -> None:
        self.rect(x, y, t, h, colour)

    def line(self, x0: int, y0: int, x1: int, y1: int, t: int,
             colour: tuple[int, int, int]) -> None:
        """Bresenham line, drawn as a t-by-t brush so it stays crisp."""
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        off = t // 2
        while True:
            self.rect(x0 - off, y0 - off, t, t, colour)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def disc(self, cx: int, cy: int, r: int, colour: tuple[int, int, int]) -> None:
        rr = r * r
        for yy in range(-r, r + 1):
            span = rr - yy * yy
            if span < 0:
                continue
            w = int(span ** 0.5)
            self.rect(cx - w, cy + yy, 2 * w + 1, 1, colour)

    def ring(self, cx: int, cy: int, r: int, t: int,
             colour: tuple[int, int, int]) -> None:
        outer = r * r
        inner = max(0, r - t) * (r - t) if r - t > 0 else -1
        for yy in range(-r, r + 1):
            span = outer - yy * yy
            if span < 0:
                continue
            w = int(span ** 0.5)
            if inner >= 0 and inner - yy * yy >= 0:
                iw = int((inner - yy * yy) ** 0.5)
                self.rect(cx - w, cy + yy, w - iw + 1, 1, colour)
                self.rect(cx + iw, cy + yy, w - iw + 1, 1, colour)
            else:
                self.rect(cx - w, cy + yy, 2 * w + 1, 1, colour)

    def polygon(self, points: list[tuple[int, int]],
                colour: tuple[int, int, int]) -> None:
        """Even-odd scanline fill of a closed polygon."""
        if len(points) < 3:
            return
        ys = [p[1] for p in points]
        for y in range(max(0, min(ys)), min(self.height, max(ys) + 1)):
            xs: list[int] = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if y0 == y1:
                    continue
                if min(y0, y1) <= y < max(y0, y1):
                    xs.append(x0 + (y - y0) * (x1 - x0) // (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.rect(xs[i], y, xs[i + 1] - xs[i] + 1, 1, colour)

    # -- output ------------------------------------------------------------
    def png(self) -> bytes:
        raw = bytearray()
        stride = self.width * 3
        for y in range(self.height):
            raw.append(0)  # filter type 0: None
            raw += self.buf[y * stride:(y + 1) * stride]

        def chunk(tag: bytes, payload: bytes) -> bytes:
            return (struct.pack(">I", len(payload)) + tag + payload
                    + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF))

        head = struct.pack(">IIBBBBB", self.width, self.height, 8, 2, 0, 0, 0)
        body = zlib.compress(bytes(raw), 9)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head)
                + chunk(b"IDAT", body) + chunk(b"IEND", b""))


# ---------------------------------------------------------------------------
# A 5x7 bitmap face, written out here so the program needs no font file.
# Only the glyphs this image uses are defined; text is upper-cased on render.
# ---------------------------------------------------------------------------
GLYPHS: dict[str, tuple[str, ...]] = {
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#.#.#", "#..##", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": ("..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".#...", "#...."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "'": (".##..", ".##..", ".#...", ".....", ".....", ".....", "....."),
    '"': ("##.##", "##.##", ".....", ".....", ".....", ".....", "....."),
    "(": ("..#..", ".#...", "#....", "#....", "#....", ".#...", "..#.."),
    ")": ("..#..", "...#.", "....#", "....#", "....#", "...#.", "..#.."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#.."),
    "%": ("#...#", "#..#.", "...#.", "..#..", ".#...", ".#..#", "#...#"),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "&": (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    "*": (".....", "#.#.#", ".###.", "#####", ".###.", "#.#.#", "....."),
    "·": (".....", ".....", ".....", ".##..", ".##..", ".....", "....."),
    "°": (".##..", "#..#.", ".##..", ".....", ".....", ".....", "....."),
}

CELL_W = 5
CELL_H = 7


def text_width(s: str, scale: int, track: int = 1) -> int:
    """Pixel width of s drawn at this scale, with `track` cells of letterspace."""
    if not s:
        return 0
    step = (CELL_W + track) * scale
    return len(s) * step - track * scale


def draw_text(c: Canvas, x: int, y: int, s: str, scale: int,
              colour: tuple[int, int, int], track: int = 1) -> int:
    """Draw s with its top-left at (x, y).  Returns the x past the last glyph."""
    step = (CELL_W + track) * scale
    cx = x
    for ch in s.upper():
        rows = GLYPHS.get(ch)
        if rows is None:
            rows = GLYPHS["?"]
        for ry, row in enumerate(rows):
            run = 0
            for rx in range(CELL_W + 1):
                on = rx < CELL_W and row[rx] == "#"
                if on:
                    run += 1
                elif run:
                    c.rect(cx + (rx - run) * scale, y + ry * scale,
                           run * scale, scale, colour)
                    run = 0
        cx += step
    return cx - track * scale


def draw_text_centred(c: Canvas, cx: int, y: int, s: str, scale: int,
                      colour: tuple[int, int, int], track: int = 1) -> None:
    draw_text(c, cx - text_width(s, scale, track) // 2, y, s, scale, colour, track)


def wrap(s: str, scale: int, max_px: int, track: int = 1) -> list[str]:
    """Greedy word wrap to a pixel width."""
    words = s.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        trial = w if not cur else cur + " " + w
        if text_width(trial, scale, track) <= max_px or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------------------
# The day's news.  Six stories, chosen for weight and for spread across
# regions and fields, plus three one-line items.  Every line is written from
# reporting dated Friday 4 December 2026; nothing here is fetched at run time.
# ---------------------------------------------------------------------------
STEEL = (0x8A, 0x4B, 0x1E)

STORIES = (
    {
        "tag": "GULF · IRAN WAR",
        "accent": RED,
        "icon": "intercept",
        "head": "SAUDI AIR DEFENCES DOWN HOUTHI MISSILE OVER RIYADH",
        "body": "Iran reports more tankers ablaze after mine strikes in the "
                "Strait of Hormuz, shut to normal shipping. At the UN, China "
                "presses for a full ceasefire in the war on Iran.",
    },
    {
        "tag": "GAZA · AID",
        "accent": TEAL,
        "icon": "flood",
        "head": "UN CHIEF PRESSES ISRAEL TO LET FLOOD RELIEF INTO GAZA",
        "body": "Winter storms damage 67 displacement sites and a five-year-old "
                "drowns. Guterres asks for tents, pumps and machinery, and calls "
                "a fourth winter without shelter unacceptable.",
    },
    {
        "tag": "NATO · UKRAINE",
        "accent": BLUE,
        "icon": "talks",
        "head": "RUBIO: RUSSIA IS NOT SERIOUS ABOUT PEACE",
        "body": "The assessment, given privately, splits with White House envoys "
                "Witkoff and Kushner, who call their Moscow talks productive. "
                "Russian strikes keep hitting Kyiv.",
    },
    {
        "tag": "INDIA · ECONOMY",
        "accent": GOLD,
        "icon": "rates",
        "head": "RBI SHOCKS MARKETS WITH HALF-POINT RISE TO 6.00%",
        "body": "Twice the move economists expected. Governor Malhotra cites "
                "inflation above the 6% ceiling, broadening core prices and "
                "stronger than forecast growth.",
    },
    {
        "tag": "SOUTH KOREA · COURTS",
        "accent": PLUM,
        "icon": "gavel",
        "head": "SEOUL COURT RULES ON YOON'S PYONGYANG DRONE CASE",
        "body": "Seoul High Court delivers its verdict two years after the "
                "martial law bid. The first trial gave the ex-president 30 years "
                "for sending drones north to manufacture a pretext.",
    },
    {
        "tag": "CANADA · CYBER",
        "accent": STEEL,
        "icon": "cyber",
        "head": "OTTAWA REPORTS AI-ASSISTED HACK OF FEDERAL NETWORKS",
        "body": "An export permit system is among those hit. The government "
                "warns some online services may be suspended while the intrusion "
                "is contained.",
    },
)

BRIEFS = (
    "AUSTRALIA: HACKERS REACHED 14 MILLION WOOLWORTHS CUSTOMER RECORDS",
    "HORN OF AFRICA: UN SAYS FAMINE SIGNS ARE FLASHING RED IN SUDAN AND SOMALIA",
    "CLIMATE: WMO CALLS THE RECORD EL NINO OFF THE CHARTS, EFFECTS INTO 2027",
)


# ---------------------------------------------------------------------------
# Icons.  Each is drawn inside an s-by-s box whose top-left is (x, y).
# ---------------------------------------------------------------------------
def icon_intercept(c: Canvas, x: int, y: int, s: int, ac: tuple[int, int, int]) -> None:
    cx = x + s // 2
    base = y + s - 10
    c.ring(cx, base, s // 2 - 4, 4, ac)
    c.rect(x, base + 1, s, s, PANEL)
    c.hline(x + 4, base, s - 8, 4, INK)
    c.line(x + s - 8, y + 4, cx + 6, base - 24, 4, INK)
    c.disc(cx + 4, base - 26, 7, ac)
    for d in (-10, 0, 10):
        c.line(cx + 4 + d // 2, base - 26, cx + 4 + d, base - 40, 2, ac)


def icon_flood(c: Canvas, x: int, y: int, s: int, ac: tuple[int, int, int]) -> None:
    for i in range(5):
        rx = x + 6 + i * 17
        c.line(rx, y + 2, rx - 6, y + 20, 2, MUTED)
    tip = (x + s // 2, y + 20)
    c.polygon([tip, (x + 8, y + s - 20), (x + s - 8, y + s - 20)], ac)
    c.polygon([tip, (x + s // 2 - 7, y + s - 20), (x + s // 2 + 7, y + s - 20)], PANEL)
    c.rect(x, y + s - 20, s, 8, BLUE)
    c.rect(x, y + s - 12, s, 4, MUTED)


def icon_talks(c: Canvas, x: int, y: int, s: int, ac: tuple[int, int, int]) -> None:
    c.rect(x + 4, y + 18, s // 2 - 10, 34, ac)
    c.rect(x + s // 2 + 6, y + 18, s // 2 - 10, 34, MUTED)
    for i in range(4):
        yy = y + 8 + i * 20
        c.line(x + s // 2, yy, x + s // 2 + (6 if i % 2 == 0 else -6), yy + 20, 5, RED)
    c.hline(x + 4, y + s - 14, s - 8, 4, INK)


def icon_rates(c: Canvas, x: int, y: int, s: int, ac: tuple[int, int, int]) -> None:
    c.hline(x + 6, y + s - 12, s - 12, 3, INK)
    c.vline(x + 6, y + 10, s - 22, 3, INK)
    for i, h in enumerate((14, 24, 36, 54)):
        bx = x + 14 + i * 17
        c.rect(bx, y + s - 12 - h, 12, h, ac if i == 3 else SAND)
        c.frame(bx, y + s - 12 - h, 12, h, 2, INK)
    c.line(x + 16, y + 44, x + s - 12, y + 12, 4, RED)
    c.polygon([(x + s - 10, y + 6), (x + s - 26, y + 14), (x + s - 16, y + 24)], RED)


def icon_gavel(c: Canvas, x: int, y: int, s: int, ac: tuple[int, int, int]) -> None:
    c.rect(x + 8, y + 10, 30, 14, ac)
    c.line(x + 34, y + 22, x + s - 16, y + 46, 8, ac)
    c.rect(x + 6, y + s - 20, s - 12, 7, INK)
    c.hline(x + 14, y + s - 30, s - 28, 4, MUTED)
    c.disc(x + s - 18, y + 16, 5, INK)
    for d in (-12, 12):
        c.line(x + s - 18, y + 16, x + s - 18 + d, y + 10, 2, INK)


def icon_cyber(c: Canvas, x: int, y: int, s: int, ac: tuple[int, int, int]) -> None:
    pts = [(x + s // 2, y + 4), (x + s - 8, y + 18), (x + s - 12, y + s - 26),
           (x + s // 2, y + s - 6), (x + 12, y + s - 26), (x + 8, y + 18)]
    c.polygon(pts, ac)
    for r in range(4):
        for col in range(5):
            if (r * 5 + col) % 3:
                c.rect(x + 24 + col * 8, y + 24 + r * 11, 5, 5, PAPER)
    c.line(x + s // 2 + 10, y + 6, x + s // 2 - 8, y + s - 8, 4, PAPER)


ICONS = {
    "intercept": icon_intercept,
    "flood": icon_flood,
    "talks": icon_talks,
    "rates": icon_rates,
    "gavel": icon_gavel,
    "cyber": icon_cyber,
}


# ---------------------------------------------------------------------------
# Layout.
# ---------------------------------------------------------------------------
MARGIN = 36
COL_GAP = 16
PANEL_W = (WIDTH - 2 * MARGIN - COL_GAP) // 2
PANEL_H = 220
GRID_TOP = 196
ROW_STEP = PANEL_H + 16


def draw_masthead(c: Canvas) -> None:
    inner = WIDTH - 2 * MARGIN
    c.hline(MARGIN, MARGIN, inner, 4, INK)
    c.hline(MARGIN, MARGIN + 8, inner, 1, INK)
    draw_text_centred(c, WIDTH // 2, MARGIN + 22, "ONE DAY OF WORLD NEWS", 2, MUTED, 4)
    draw_text_centred(c, WIDTH // 2, MARGIN + 48, "FRIDAY 4 DECEMBER 2026", 7, INK, 1)
    draw_text_centred(c, WIDTH // 2, MARGIN + 112,
                      "GULF · GAZA · NATO · INDIA · KOREA · CANADA",
                      2, INK, 2)
    c.hline(MARGIN, MARGIN + 136, inner, 2, RULE)


def draw_panel(c: Canvas, x: int, y: int, story: dict) -> None:
    accent = story["accent"]
    c.rect(x, y, PANEL_W, PANEL_H, PANEL)
    c.frame(x, y, PANEL_W, PANEL_H, 2, RULE)
    c.rect(x + 2, y + 2, PANEL_W - 4, 22, accent)
    draw_text(c, x + 10, y + 9, story["tag"], 2, WHITE, 2)

    box = 86
    ICONS[story["icon"]](c, x + 10, y + 34, box, accent)

    head_x = x + 10 + box + 12
    head_w = PANEL_W - (head_x - x) - 12
    lines = wrap(story["head"], 3, head_w, 1)
    if len(lines) > 3:
        raise SystemExit("headline needs %d lines: %r" % (len(lines), story["head"]))
    for i, line in enumerate(lines):
        draw_text(c, head_x, y + 36 + i * 25, line, 3, INK, 1)
    c.hline(x + 12, y + 128, PANEL_W - 24, 1, RULE)

    body_w = PANEL_W - 24
    body = wrap(story["body"], 2, body_w, 1)
    if len(body) > 5:
        raise SystemExit("body needs %d lines: %r" % (len(body), story["body"]))
    for i, line in enumerate(body):
        draw_text(c, x + 12, y + 136 + i * 17, line, 2, MUTED, 1)


def draw_briefs(c: Canvas) -> None:
    inner = WIDTH - 2 * MARGIN
    top = 896
    c.hline(MARGIN, top, inner, 2, INK)
    draw_text(c, MARGIN, top + 8, "ALSO ON 4 DECEMBER 2026", 2, RED, 3)
    for i, line in enumerate(BRIEFS):
        yy = top + 30 + i * 20
        c.rect(MARGIN, yy + 4, 6, 6, INK)
        draw_text(c, MARGIN + 14, yy, line, 2, INK, 1)
    c.hline(MARGIN, HEIGHT - MARGIN - 2, inner, 1, RULE)


def compose() -> Canvas:
    c = Canvas(WIDTH, HEIGHT, PAPER)
    draw_masthead(c)
    for i, story in enumerate(STORIES):
        col = i % 2
        row = i // 2
        x = MARGIN + col * (PANEL_W + COL_GAP)
        y = GRID_TOP + row * ROW_STEP
        draw_panel(c, x, y, story)
    draw_briefs(c)
    return c


def main() -> int:
    out_dir = "/output"
    out_path = os.path.join(out_dir, "entry.png")
    data = compose().png()
    if len(data) > 1024 * 1024:
        raise SystemExit("image is %d bytes, over the 1 MiB limit" % len(data))
    os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "wb") as fh:
        fh.write(data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
