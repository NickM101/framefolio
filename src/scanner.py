import os
import hashlib
from pathlib import Path
from PIL import Image
import imagehash
from src.db import init_db

def get_hashes(img_path):
    with open(img_path, 'rb') as f:
        sha256 = hashlib.sha256(f.read()).hexdigest()
    phash = str(imagehash.phash(Image.open(img_path)))
    return sha256, phash

def generate_thumbnail(img_path, thumb_dir="data/thumbnails", size=(256, 256)):
    os.makedirs(thumb_dir, exist_ok=True)
    thumb_name = f"{Path(img_path).stem}.jpg"
    thumb_path = os.path.join(thumb_dir, thumb_name)
    
    if not os.path.exists(thumb_path):
        with Image.open(img_path) as img:
            img.thumbnail(size)
            img.convert('RGB').save(thumb_path, "JPEG")
    return thumb_path

def scan_directory(target_dir):
    conn = init_db()
    c = conn.cursor()
    valid_exts = {'.jpg', '.jpeg', '.png', '.webp'}
    
    for root, _, files in os.walk(target_dir):
        for file in files:
            if Path(file).suffix.lower() in valid_exts:
                full_path = os.path.join(root, file)
                try:
                    sha256, phash = get_hashes(full_path)
                    thumb_path = generate_thumbnail(full_path)
                    c.execute("INSERT OR IGNORE INTO images (path, sha256, phash, thumb_path) VALUES (?, ?, ?, ?)",
                              (full_path, sha256, phash, thumb_path))
                except Exception as e:
                    print(f"Error processing {full_path}: {e}")
                    
    conn.commit()
    conn.close()
    print(f"Scan complete. Check data/inventory.db.")