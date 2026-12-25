"""Shared image loading for any supported format (raster + SVG + HEIC)."""
import io
from pathlib import Path
from PIL import Image

try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass  # HEIC support unavailable; .heic/.heif files will fail per-file with a logged error

def load_image(img_path):
    """Open any supported format as a PIL image (SVG is rasterized first)."""
    if Path(img_path).suffix.lower() == '.svg':
        import cairosvg
        png_bytes = cairosvg.svg2png(url=str(img_path), output_width=512)
        return Image.open(io.BytesIO(png_bytes))
    return Image.open(img_path)

def flatten_rgb(img):
    """Composite transparency onto white so JPEG output doesn't turn black."""
    if img.mode in ('RGBA', 'LA', 'PA') or (img.mode == 'P' and 'transparency' in img.info):
        rgba = img.convert('RGBA')
        bg = Image.new('RGB', rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.split()[-1])
        return bg
    return img.convert('RGB')
