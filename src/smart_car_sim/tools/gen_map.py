#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_map.py - generate an occupancy grid (PGM + YAML) that matches arena.world
so AMCL + move_base work out of the box (no manual mapping required).

Run from package dir:  python3 tools/gen_map.py
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
MAPS = os.path.join(PKG, "maps")
os.makedirs(MAPS, exist_ok=True)

RES = 0.05
XMIN, XMAX = -6.5, 6.5           # world extent covered by the map
YMIN, YMAX = -4.5, 4.5
W = int(round((XMAX - XMIN) / RES))   # 260
H = int(round((YMAX - YMIN) / RES))   # 180

FIELD_X, FIELD_Y = 6.0, 4.0      # arena half extents (inside faces of walls)
PAD = 0.10                       # inflate wall footprints in the map

# (cx, cy, sx, sy)  -- must mirror worlds/arena.world
WALLS = [
    # perimeter
    (0.0,  4.0, 12.06, 0.06),
    (0.0, -4.0, 12.06, 0.06),
    (-6.0, 0.0, 0.06, 8.06),
    (6.0,  0.0, 0.06, 8.06),
    # interior maze
    (-2.0,  2.6, 0.06, 2.8),
    (-2.0, -2.6, 0.06, 2.8),
    (-0.8,  1.2, 2.40, 0.06),
    (0.4,  -2.6, 0.06, 2.8),
    (2.6,   2.7, 0.06, 2.6),
]


def world_inside_wall(x, y):
    for cx, cy, sx, sy in WALLS:
        if (abs(x - cx) <= sx / 2.0 + PAD) and (abs(y - cy) <= sy / 2.0 + PAD):
            return True
    return False


def main():
    occ = bytearray([254]) * (W * H)   # 254 = free
    for row in range(H):
        # world y for this image row (row 0 == top == max y)
        y = YMIN + (H - 1 - row + 0.5) * RES
        for col in range(W):
            x = XMIN + (col + 0.5) * RES
            idx = row * W + col
            # outside the playable field -> occupied (keeps planner inside)
            if abs(x) > FIELD_X or abs(y) > FIELD_Y:
                occ[idx] = 0
                continue
            if world_inside_wall(x, y):
                occ[idx] = 0
    header = ("P5\n%d %d\n255\n" % (W, H)).encode("ascii")
    with open(os.path.join(MAPS, "arena.pgm"), "wb") as f:
        f.write(header)
        f.write(bytes(occ))

    yaml = """image: arena.pgm
resolution: %0.3f
origin: [%0.3f, %0.3f, 0.0]
negate: 0
occupied_thresh: 0.65
free_thresh: 0.196
""" % (RES, XMIN, YMIN)
    with open(os.path.join(MAPS, "arena.yaml"), "w") as f:
        f.write(yaml)
    print("map written:", W, "x", H, "cells ->", MAPS)


if __name__ == "__main__":
    main()
