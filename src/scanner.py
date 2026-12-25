import hashlib
import os
from pathlib import Path
import imagehash
from src.db import init_db
from src.imaging import load_image, flatten_rgb

VALID_EXTS = {'.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp',
              '.tif', '.tiff', '.avif', '.heic', '.heif', '.svg'}
THUMB_SIZE = (256, 256)

def get_hashes(img_path):
    with open(img_path, 'rb') as f:
        sha256 = hashlib.sha256(f.read()).hexdigest()
    phash = str(imagehash.phash(load_image(img_path)))
    return sha256, phash

def generate_thumbnail(img_path, thumb_dir="data/thumbnails", size=THUMB_SIZE):
    os.makedirs(thumb_dir, exist_ok=True)
    # Subfolders can hold files with identical stems; tag in a hash of the
    # full path so thumbnails never overwrite each other.
    path_tag = hashlib.sha1(str(img_path).encode()).hexdigest()[:8]
    thumb_name = f"{Path(img_path).stem}_{path_tag}.jpg"
    thumb_path = os.path.join(thumb_dir, thumb_name)

    if not os.path.exists(thumb_path):
        with load_image(img_path) as img:
            img.thumbnail(size)
            flatten_rgb(img).save(thumb_path, "JPEG", quality=85)
    return thumb_path

def scan_directory(target_dir):
    conn = init_db()
    c = conn.cursor()

    scanned, skipped = 0, 0
    for root, _, files in os.walk(target_dir):
        for file in files:
            if Path(file).suffix.lower() not in VALID_EXTS:
                skipped += 1
                continue
            full_path = os.path.join(root, file)
            try:
                sha256, phash = get_hashes(full_path)
                thumb_path = generate_thumbnail(full_path)
                c.execute("INSERT OR IGNORE INTO images (path, sha256, phash, thumb_path) VALUES (?, ?, ?, ?)",
                          (full_path, sha256, phash, thumb_path))
                scanned += 1
            except Exception as e:
                skipped += 1
                print(f"Error processing {full_path}: {e}")

    conn.commit()
    conn.close()
    print(f"Scan complete: {scanned} images processed, {skipped} files skipped. Check data/inventory.db.")
