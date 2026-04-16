#!/usr/bin/env python3
"""
Pi 5 replacement for ledflowers.cc using Adafruit PioMatter.

Assumes:
- Raspberry Pi 5
- Adafruit RGB Matrix Bonnet (single-panel bonnet, not Triple/Active3)
- One 64x32 HUB75 panel
- Python virtual environment with:
    adafruit-blinka
    pillow
    numpy
    Adafruit-Blinka-Raspberry-Pi5-Piomatter

Example:
    python ledflowers_pi5.py --left-shape circle --right-shape triangle \
        --left-color 255,255,255 --right-color 255,255,0
"""

import argparse
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

import adafruit_blinka_raspberry_pi5_piomatter as piomatter


WIDTH = 64
HEIGHT = 32
N_ADDR_LINES = 4   # 64x32 panels typically use 4 address lines
ROTATION = piomatter.Orientation.Normal


def parse_rgb(text: str):
    try:
        parts = [int(x.strip()) for x in text.split(",")]
        if len(parts) != 3:
            raise ValueError
        if any(v < 0 or v > 255 for v in parts):
            raise ValueError
        return tuple(parts)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"Invalid RGB value '{text}'. Use format R,G,B with values 0-255."
        )


def add_shape(draw: ImageDraw.ImageDraw, shape: str, bbox, color):
    x0, y0, x1, y1 = bbox
    w = x1 - x0
    h = y1 - y0
    pad = 3

    if shape == "circle":
        draw.ellipse((x0 + pad, y0 + pad, x1 - pad, y1 - pad), fill=color)

    elif shape == "square":
        side = min(w, h) - 2 * pad
        cx = (x0 + x1) // 2
        cy = (y0 + y1) // 2
        half = side // 2
        draw.rectangle((cx - half, cy - half, cx + half, cy + half), fill=color)

    elif shape == "triangle":
        top = ((x0 + x1) // 2, y0 + pad)
        left = (x0 + pad, y1 - pad)
        right = (x1 - pad, y1 - pad)
        draw.polygon([top, left, right], fill=color)

    elif shape == "diamond":
        cx = (x0 + x1) // 2
        cy = (y0 + y1) // 2
        draw.polygon(
            [(cx, y0 + pad), (x1 - pad, cy), (cx, y1 - pad), (x0 + pad, cy)],
            fill=color,
        )

    elif shape == "flower":
        # simple 5-petal flower + center
        cx = (x0 + x1) // 2
        cy = (y0 + y1) // 2
        petal_r = min(w, h) // 7
        offset = min(w, h) // 5
        petals = [
            (cx, cy - offset),
            (cx + offset, cy - offset // 2),
            (cx + offset // 2, cy + offset),
            (cx - offset // 2, cy + offset),
            (cx - offset, cy - offset // 2),
        ]
        for px, py in petals:
            draw.ellipse(
                (px - petal_r, py - petal_r, px + petal_r, py + petal_r),
                fill=color,
            )
        center_r = max(2, petal_r - 1)
        draw.ellipse(
            (cx - center_r, cy - center_r, cx + center_r, cy + center_r),
            fill=(255, 220, 0),
        )

    else:
        raise ValueError(f"Unsupported shape: {shape}")


def build_canvas(left_shape, right_shape, left_color, right_color):
    canvas = Image.new("RGB", (WIDTH, HEIGHT), (0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    # Left half
    add_shape(draw, left_shape, (0, 0, WIDTH // 2 - 1, HEIGHT - 1), left_color)

    # Right half
    add_shape(draw, right_shape, (WIDTH // 2, 0, WIDTH - 1, HEIGHT - 1), right_color)

    return canvas


def init_matrix():
    geometry = piomatter.Geometry(
        width=WIDTH,
        height=HEIGHT,
        n_addr_lines=N_ADDR_LINES,
        rotation=ROTATION,
    )

    framebuffer = np.zeros((geometry.height, geometry.width, 3), dtype=np.uint8)

    matrix = piomatter.PioMatter(
        colorspace=piomatter.Colorspace.RGB888Packed,
        pinout=piomatter.Pinout.AdafruitMatrixBonnet,
        framebuffer=framebuffer,
        geometry=geometry,
    )
    return matrix, framebuffer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--left-shape", default="flower",
                        choices=["circle", "square", "triangle", "diamond", "flower"])
    parser.add_argument("--right-shape", default="flower",
                        choices=["circle", "square", "triangle", "diamond", "flower"])
    parser.add_argument("--left-color", default="255,255,255", type=parse_rgb)
    parser.add_argument("--right-color", default="255,255,0", type=parse_rgb)
    parser.add_argument("--hold", type=float, default=0.0,
                        help="Seconds to keep refreshing. 0 means wait for Enter.")
    args = parser.parse_args()

    matrix, framebuffer = init_matrix()
    canvas = build_canvas(
        args.left_shape,
        args.right_shape,
        args.left_color,
        args.right_color,
    )

    framebuffer[:] = np.asarray(canvas)
    matrix.show()

    if args.hold > 0:
        end = time.time() + args.hold
        while time.time() < end:
            matrix.show()
            time.sleep(0.03)
    else:
        input("Press Enter to exit...")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)