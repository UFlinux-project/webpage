"""One-time asset preparation. Production builds use the prepared images."""
from pathlib import Path
import subprocess

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'


def encode_avif(source, destination, width, *, crf=25):
    """Preserve sRGB appearance and UI detail in 10-bit SDR."""
    convert = (
        f'scale={width}:-1:in_range=full:out_range=tv:out_color_matrix=bt709:'
        'flags=lanczos+accurate_rnd+full_chroma_int,format=yuv444p10le,'
        'setparams=range=limited:color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709'
    )
    subprocess.run([
        'ffmpeg', '-v', 'error', '-y', '-i', str(source), '-map_metadata', '-1',
        '-vf', convert, '-frames:v', '1', '-c:v', 'libaom-av1', '-crf', str(crf),
        '-b:v', '0', '-cpu-used', '4', '-still-picture', '1',
        '-bsf:v', 'extract_extradata', str(destination),
    ], check=True)


def social_image(source, destination):
    with Image.open(source) as image:
        content = ImageOps.contain(image.convert('RGB'), (1200, 630), Image.Resampling.LANCZOS)
        canvas = Image.new('RGB', (1200, 630), '#181818')
        canvas.paste(content, ((1200 - content.width) // 2, (630 - content.height) // 2))
        canvas.save(destination, quality=86, optimize=True)


def main():
    source = ASSETS / 'ivy.jpg'
    for width in (720, 1440, 1920):
        encode_avif(source, ASSETS / f'ivy-{width}.avif', width, crf=29)

    # Open Graph cards use a dedicated JPEG for social crawlers.
    with Image.open(source) as image:
        preview = ImageOps.fit(image.convert('RGB'), (1200, 630), Image.Resampling.LANCZOS)
        preview.save(ASSETS / 'og-image.jpg', quality=85, optimize=True)


if __name__ == '__main__':
    main()
