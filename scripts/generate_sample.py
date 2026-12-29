"""Generate original silent preview footage. No external video or audio is used."""

import math
from pathlib import Path
import random
import subprocess
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "frontend" / "public" / "media" / "sample.mp4"
WIDTH, HEIGHT, FPS, SECONDS = 960, 540, 24, 20


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    if OUTPUT.exists():
        print(f"Sample already exists: {OUTPUT}. Remove it explicitly to regenerate.")
        return
    base = Image.new("RGB", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(base)
    for y in range(HEIGHT):
        fraction = y / HEIGHT
        draw.line((0, y, WIDTH, y), fill=(int(10 + fraction * 12), int(19 + fraction * 19), int(27 + fraction * 15)))
    rng = random.Random(42)
    stars = [(rng.randrange(WIDTH), rng.randrange(400), rng.randrange(50, 130)) for _ in range(90)]
    title_font = ImageFont.load_default(size=31)
    small_font = ImageFont.load_default(size=12)
    command = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{WIDTH}x{HEIGHT}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "24",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(OUTPUT),
    ]
    process = subprocess.Popen(command, stdin=subprocess.PIPE)
    try:
        for frame in range(SECONDS * FPS):
            t = frame / FPS
            image = base.copy()
            canvas = ImageDraw.Draw(image)
            for x, y, brightness in stars:
                shift = math.sin(t / 8) * (y / 90 + 2)
                fade = int(brightness * (0.75 + 0.25 * math.sin(t + x)))
                canvas.ellipse((x + shift, y, x + shift + 1.4, y + 1.4), fill=(fade, fade + 12, fade + 10))
            orb_x = 665 + math.sin(t / 9) * 15
            orb_y = 205 + math.sin(t / 6) * 9
            for radius in range(110, 88, -1):
                color = (32 + (110 - radius) * 2, 49 + (110 - radius) * 3, 52 + (110 - radius) * 2)
                canvas.ellipse((orb_x - radius, orb_y - radius, orb_x + radius, orb_y + radius), fill=color)
            canvas.ellipse((orb_x - 87, orb_y - 87, orb_x + 87, orb_y + 87), fill=(166, 191, 177))
            canvas.ellipse((orb_x - 53, orb_y - 101, orb_x + 109, orb_y + 76), fill=(23, 38, 43))
            shift = math.sin(t / 10) * 10
            canvas.polygon(
                [(0, 455), (180 + shift, 310), (310, 426), (465 + shift, 327), (690, 465), (960, 355), (960, 540), (0, 540)],
                fill=(12, 24, 28),
            )
            canvas.polygon(
                [(0, 493), (157, 425), (370 + shift, 495), (550, 421), (790, 485), (960, 442), (960, 540), (0, 540)], fill=(8, 17, 21)
            )
            canvas.text((47, 48), "FRAME / MOTION STUDY 001", font=small_font, fill=(153, 175, 159))
            canvas.text((47, 276), "A different point of view.", font=title_font, fill=(224, 230, 219))
            canvas.text((49, 323), "ORIGINAL SILENT PREVIEW", font=small_font, fill=(139, 166, 151))
            canvas.line((49, 484, 911, 484), fill=(47, 65, 57), width=2)
            canvas.line((49, 484, 49 + int(862 * frame / (SECONDS * FPS)), 484), fill=(184, 214, 189), width=2)
            canvas.text((49, 503), f"{t:04.1f} / {SECONDS}.0", font=small_font, fill=(110, 141, 123))
            process.stdin.write(image.tobytes())
        process.stdin.close()
        if process.wait() != 0:
            raise RuntimeError("Video encoding failed")
    finally:
        if process.poll() is None:
            process.kill()
    print(f"Generated {SECONDS}s of silent H.264 video: {OUTPUT}")


if __name__ == "__main__":
    main()
