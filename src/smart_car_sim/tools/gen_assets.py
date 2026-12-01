#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate Gazebo texture assets for the smart_car_sim arena:
  - arena_floor.png   : blue competition mat with white line track (visual line following)
  - fruit_*.png       : white cards with fruit pictures (YOLO targets)
  - qr_sign_*.png     : white cards with real decodable QR codes (QR recognition)
  - simulation_preview.png : a top-down "仿真图" rendering for the README

Requires: Pillow, numpy, qrcode  (pip install pillow numpy qrcode)
Run from the package dir:  python3 tools/gen_assets.py
"""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
TEX = os.path.join(PKG, "materials", "textures")
DOCS = os.path.join(PKG, "docs")
os.makedirs(TEX, exist_ok=True)
os.makedirs(DOCS, exist_ok=True)

BLUE = (47, 79, 148)        # competition mat blue
BLUE_DARK = (38, 64, 120)
WHITE = (238, 238, 232)
WALL_BLACK = (32, 32, 36)

# ----------------------------------------------------------------------------
def font(size):
    for name in ("DejaVuSans-Bold.ttf", "arialbd.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            continue
    return ImageFont.load_default()

# ----------------------------------------------------------------------------
def make_floor():
    """Blue mat 12m(x) x 8m(y) -> 2400x1600 px (200 px/m). White athletics track."""
    W, H = 2400, 1600
    ppm = 200.0
    img = Image.new("RGB", (W, H), BLUE)
    d = ImageDraw.Draw(img)

    # subtle mat seams / vignette to look woven
    for x in range(0, W, 400):
        d.line([(x, 0), (x, H)], fill=(BLUE_DARK), width=2)
    for y in range(0, H, 400):
        d.line([(0, y), (W, y)], fill=(BLUE_DARK), width=2)

    def mx(m):
        return int(W / 2 + m * ppm)

    def my(m):
        return int(H / 2 - m * ppm)  # world +y is image up

    cx, cy = 0.0, 0.0
    # big outer stadium (rounded rectangle) track, double line
    ow, oh = 5.3, 3.4       # half extents
    r = oh
    lw = 10
    # outer boundary rounded-rect
    d.rounded_rectangle([mx(-ow), my(oh), mx(ow), my(-oh)], radius=int(r * ppm),
                        outline=WHITE, width=lw)
    d.rounded_rectangle([mx(-ow + 0.35), my(oh - 0.35), mx(ow - 0.35), my(-oh + 0.35)],
                        radius=int((r - 0.35) * ppm), outline=WHITE, width=6)
    # inner lane oval
    d.rounded_rectangle([mx(-ow + 1.1), my(oh - 1.1), mx(ow - 1.1), my(-oh + 1.1)],
                        radius=int((r - 1.1) * ppm), outline=WHITE, width=8)
    # center midfield line
    d.line([(mx(0), my(oh - 0.35)), (mx(0), my(-oh + 0.35))], fill=WHITE, width=8)
    # center circle (concentric, right side like video)
    for rr in (1.15, 0.55):
        d.ellipse([mx(1.9) - int(rr * ppm), my(0) - int(rr * ppm),
                   mx(1.9) + int(rr * ppm), my(0) + int(rr * ppm)],
                  outline=WHITE, width=8)
    # penalty-ish small circle left
    d.ellipse([mx(-2.2) - int(0.45 * ppm), my(0) - int(0.45 * ppm),
               mx(-2.2) + int(0.45 * ppm), my(0) + int(0.45 * ppm)],
              outline=WHITE, width=6)
    # straight lane dashes (top and bottom)
    for i in range(-4, 5):
        x0 = mx(i * 1.0)
        d.line([(x0, my(oh - 0.9)), (x0 + int(0.4 * ppm), my(oh - 0.9))], fill=WHITE, width=5)
        d.line([(x0, my(-oh + 0.9)), (x0 + int(0.4 * ppm), my(-oh + 0.9))], fill=WHITE, width=5)
    # start square (white outline) near left-center where robot starts
    sx, sy, ss = -3.4, 0.0, 0.9
    d.rectangle([mx(sx - ss / 2), my(sy + ss / 2), mx(sx + ss / 2), my(sy - ss / 2)],
                outline=WHITE, width=8)

    img.save(os.path.join(TEX, "arena_floor.png"))
    return img

# ----------------------------------------------------------------------------
def _card_base(w=512, h=620):
    img = Image.new("RGB", (w, h), (250, 250, 248))
    d = ImageDraw.Draw(img)
    d.rectangle([2, 2, w - 3, h - 3], outline=(200, 200, 200), width=4)
    return img, d

def fruit_apple():
    img, d = _card_base()
    cx, cy = 256, 290
    d.ellipse([cx - 140, cy - 120, cx + 140, cy + 160], fill=(206, 40, 40))
    d.ellipse([cx - 150, cy - 130, cx + 150, cy + 150], fill=(214, 45, 45))
    # chew the top
    d.ellipse([cx - 120, cy - 175, cx + 20, cy - 60], fill=(250, 250, 248))
    d.ellipse([cx - 10, cy - 175, cx + 120, cy - 60], fill=(250, 250, 248))
    # stem
    d.line([(cx, cy - 100), (cx + 10, cy - 175)], fill=(90, 60, 30), width=14)
    # leaf
    d.ellipse([cx + 10, cy - 190, cx + 110, cy - 140], fill=(60, 150, 60))
    # highlight
    d.ellipse([cx - 90, cy - 60, cx - 30, cy + 10], fill=(245, 130, 130))
    d.text((20, 540), "apple", fill=(40, 110, 110), font=font(48))
    img.save(os.path.join(TEX, "fruit_apple.png"))

def fruit_banana():
    img, d = _card_base()
    # crescent: two arcs
    d.arc([150, 120, 420, 560], start=20, end=160, fill=(240, 205, 40), width=90)
    d.arc([190, 170, 380, 520], start=25, end=155, fill=(250, 250, 248), width=55)
    # tips
    d.ellipse([150, 430, 200, 480], fill=(150, 110, 40))
    d.ellipse([380, 130, 430, 180], fill=(150, 110, 40))
    d.text((20, 540), "banana", fill=(40, 110, 110), font=font(44))
    img.save(os.path.join(TEX, "fruit_banana.png"))

def fruit_broccoli():
    img, d = _card_base()
    # stalk
    d.rounded_rectangle([230, 330, 300, 520], radius=20, fill=(150, 190, 90))
    # florets
    greens = [(70, 140, 60), (90, 165, 70), (60, 120, 55)]
    blobs = [(190, 250), (320, 250), (255, 190), (215, 320), (300, 320), (255, 260)]
    for i, (x, y) in enumerate(blobs):
        r = 75 if i % 2 == 0 else 62
        d.ellipse([x - r, y - r, x + r, y + r], fill=greens[i % 3])
    d.text((20, 540), "broccoli", fill=(40, 110, 110), font=font(44))
    img.save(os.path.join(TEX, "fruit_broccoli.png"))

def fruit_tomato():
    img, d = _card_base()
    cx, cy = 256, 300
    d.ellipse([cx - 140, cy - 130, cx + 140, cy + 150], fill=(210, 50, 45))
    d.ellipse([cx - 130, cy - 120, cx + 130, cy + 140], fill=(220, 60, 50))
    # calyx (green star)
    for a in range(0, 360, 45):
        rad = math.radians(a)
        x2 = cx + 120 * math.cos(rad)
        y2 = cy - 130 + 70 * math.sin(rad)
        d.polygon([(cx, cy - 130), (x2 - 8, y2 - 6), (x2 + 8, y2 + 6)], fill=(60, 150, 70))
    d.ellipse([cx - 25, cy - 155, cx + 25, cy - 105], fill=(60, 150, 70))
    d.ellipse([cx - 85, cy - 60, cx - 25, cy + 10], fill=(245, 140, 135))
    d.text((20, 540), "tomato", fill=(40, 110, 110), font=font(44))
    img.save(os.path.join(TEX, "fruit_tomato.png"))

# ----------------------------------------------------------------------------
def make_qr(text, fname):
    import qrcode
    qr = qrcode.QRCode(version=3, box_size=10, border=2,
                       error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(text)
    qr.make(fit=True)
    qimg = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    # put on a white card with a thin blue frame (like the video sign)
    w, h = 512, 620
    card = Image.new("RGB", (w, h), (252, 252, 250))
    d = ImageDraw.Draw(card)
    d.rectangle([2, 2, w - 3, h - 3], outline=(200, 200, 205), width=4)
    qr_side = 380
    qimg = qimg.resize((qr_side, qr_side), Image.NEAREST)
    card.paste(qimg, ((w - qr_side) // 2, (h - qr_side) // 2 - 10))
    d.rectangle([(w - qr_side) // 2 - 6, (h - qr_side) // 2 - 16,
                 (w + qr_side) // 2 + 6, (h + qr_side) // 2 + qr_side - qr_side + 6],
                outline=(60, 110, 110), width=3)
    card.save(os.path.join(TEX, fname))

# ----------------------------------------------------------------------------
def make_preview():
    """Top-down simulation figure for docs / README, loosely matching the video."""
    S = 1600
    scale = S / 13.0  # meters -> px, field ~13m wide
    img = Image.new("RGB", (S, int(S * 0.7)), (225, 225, 225))
    d = ImageDraw.Draw(img)
    ox, oy = S / 2, int(S * 0.7) / 2

    def X(m): return int(ox + m * scale)
    def Y(m): return int(oy - m * scale)

    # floor 12x8 blue
    d.rectangle([X(-6), Y(4), X(6), Y(-4)], fill=BLUE)
    # reuse track style
    ow, oh = 5.0, 3.2
    d.rounded_rectangle([X(-ow), Y(oh), X(ow), Y(-oh)], radius=int(oh * scale), outline=WHITE, width=5)
    d.rounded_rectangle([X(-ow + 1.0), Y(oh - 1.0), X(ow - 1.0), Y(-oh + 1.0)],
                        radius=int((oh - 1.0) * scale), outline=WHITE, width=4)
    for rr in (1.1, 0.5):
        d.ellipse([X(1.9) - int(rr * scale), Y(0) - int(rr * scale),
                   X(1.9) + int(rr * scale), Y(0) + int(rr * scale)], outline=WHITE, width=4)
    # start square
    d.rectangle([X(-3.85), Y(0.45), X(-2.95), Y(-0.45)], outline=WHITE, width=5)

    # perimeter walls
    def wall(x0, y0, x1, y1, t=0.12):
        d.line([X(x0), Y(y0), X(x1), Y(y1)], fill=WALL_BLACK, width=max(6, int(t * scale)))
    wall(-6, 4, 6, 4); wall(6, 4, 6, -4); wall(6, -4, -6, -4); wall(-6, -4, -6, 4)
    # interior partitions (maze-ish)
    wall(-2.0, 4, -2.0, 1.2)
    wall(-2.0, -1.2, -2.0, -4)
    wall(-2.0, 1.2, 0.4, 1.2)
    wall(0.4, -1.2, 0.4, -4)
    wall(2.6, 4, 2.6, 1.4)

    # fruit boards (on walls)
    fruits = [(-4.0, 4.0, "apple"), (-0.8, 4.0, "banana"),
              (3.5, 4.0, "broccoli"), (5.2, -2.0, "tomato")]
    for fx, fy, name in fruits:
        d.rectangle([X(fx - 0.35), Y(fy) - 14, X(fx + 0.35), Y(fy) + 14], fill=(250, 250, 248), outline=(150, 150, 150))
        col = {"apple": (210, 50, 50), "banana": (235, 205, 40),
               "broccoli": (80, 150, 70), "tomato": (220, 60, 50)}[name]
        d.ellipse([X(fx) - 9, Y(fy) - 9, X(fx) + 9, Y(fy) + 9], fill=col)
    # qr boards
    for qx, qy in [(-4.6, 2.2), (5.6, 2.2)]:
        d.rectangle([X(qx - 0.3), Y(qy) - 13, X(qx + 0.3), Y(qy) + 13], fill=(250, 250, 248), outline=(60, 110, 110))
        d.rectangle([X(qx) - 7, Y(qy) - 7, X(qx) + 7, Y(qy) + 7], fill=(20, 20, 20))
    # red ball
    bx, by = 3.2, -0.6
    d.ellipse([X(bx) - 12, Y(by) - 12, X(bx) + 12, Y(by) + 12], fill=(220, 40, 40), outline=(120, 0, 0))
    # robot at start (with lidar rings + FOV + heading)
    rx, ry, yaw = -3.4, 0.0, 0.0
    # lidar scan rings
    for rr, a in [(1.4, 40), (1.0, 80), (0.6, 120)]:
        d.ellipse([X(rx) - int(rr * scale), Y(ry) - int(rr * scale),
                   X(rx) + int(rr * scale), Y(ry) + int(rr * scale)],
                  outline=(80, 200, 255, a), width=2)
    # camera FOV wedge (green)
    fov = 60
    d.pieslice([X(rx) - int(2.4 * scale), Y(ry) - int(2.4 * scale),
                X(rx) + int(2.4 * scale), Y(ry) + int(2.4 * scale)],
               start=-30 - 0, end=30 - 0, fill=(80, 220, 120))
    # robot body
    d.rectangle([X(rx) - 16, Y(ry) - 11, X(rx) + 16, Y(ry) + 11], fill=(25, 25, 28), outline=(0, 200, 255), width=2)
    d.ellipse([X(rx) - 5, Y(ry) - 5, X(rx) + 5, Y(ry) + 5], outline=(0, 220, 220), width=2)

    # legend
    d.rectangle([12, 12, 470, 150], fill=(255, 255, 255), outline=(180, 180, 180))
    d.text((26, 24), "SMART CAR  SIMULATION  (ROS1 Noetic / Gazebo)", fill=(20, 20, 20), font=font(20))
    d.text((26, 62), "[LiDAR] cyan rings + scan   [YOLO] green camera FOV", fill=(20, 90, 20), font=font(17))
    d.text((26, 92), "[QR] teal cards  [Line] white track", fill=(20, 20, 120), font=font(17))
    d.text((26, 120), "robot: black 4-wheel car @ start square", fill=(60, 60, 60), font=font(17))

    img.save(os.path.join(DOCS, "simulation_preview.png"))

# ----------------------------------------------------------------------------
if __name__ == "__main__":
    make_floor()
    fruit_apple(); fruit_banana(); fruit_broccoli(); fruit_tomato()
    make_qr("SMART-CAR-ZONE-A", "qr_sign_1.png")
    make_qr("SMART-CAR-ZONE-B", "qr_sign_2.png")
    make_preview()
    print("assets written to", TEX, "and", DOCS)
