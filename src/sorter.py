import os
import shutil
from src.db import init_db
from src.ai_analyzer import normalize_category

SORTED_ROOT = "data/sorted"

def _unique_dest(dest_dir, filename):
    """Return a destination path that doesn't collide with existing files."""
    dest = os.path.join(dest_dir, filename)
    if not os.path.exists(dest):
        return dest
    stem, ext = os.path.splitext(filename)
    i = 1
    while os.path.exists(os.path.join(dest_dir, f"{stem} ({i}){ext}")):
        i += 1
    return os.path.join(dest_dir, f"{stem} ({i}){ext}")

def sort_analyzed():
    """Move analyzed images into data/sorted/<Category>/ and update the DB.

    Idempotent: rows whose file is already gone from its recorded path are
    treated as moved and only get their category normalized.
    """
    conn = init_db()
    c = conn.cursor()
    rows = c.execute(
        "SELECT id, path, category FROM images WHERE description IS NOT NULL AND category IS NOT NULL"
    ).fetchall()

    moved = 0
    for img_id, path, raw_cat in rows:
        category = normalize_category(raw_cat)
        if os.path.exists(path):
            dest_dir = os.path.join(SORTED_ROOT, category)
            os.makedirs(dest_dir, exist_ok=True)
            dest = _unique_dest(dest_dir, os.path.basename(path))
            shutil.move(path, dest)
            c.execute("UPDATE images SET path=?, category=? WHERE id=?", (dest, category, img_id))
            moved += 1
        else:
            # File not where the DB says (probably moved already); still normalize.
            c.execute("UPDATE images SET category=? WHERE id=?", (category, img_id))

    conn.commit()
    conn.close()
    print(f"Sorted {moved} images into {SORTED_ROOT}/")
