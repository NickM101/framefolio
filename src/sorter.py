import os
import re
import shutil
from src.db import init_db
from src.ai_analyzer import normalize_category

SORTED_ROOT = "data/sorted"

# Filler words stripped before slugging, so descriptions like
# "The image is a screenshot of a website..." produce "screenshot-website-..."
_STOPWORDS = {
    "the", "a", "an", "this", "that", "it", "its", "is", "are", "was",
    "of", "and", "with", "for", "on", "in", "to", "which", "image",
    "photo", "picture", "shows", "showing", "displaying", "displays",
    "featuring", "various", "appears", "appear", "screenshot", "webpage",
}

def _slug_from_description(description, max_words=5):
    words = re.findall(r"[a-z0-9]+", description.lower())
    keep = [w for w in words if w not in _STOPWORDS and len(w) > 1][:max_words]
    return "-".join(keep) if keep else "image"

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

def rename_by_description():
    """Rename images to slugs of their AI descriptions; thumbnails follow.

    Idempotent: files already named after their description are skipped.
    """
    conn = init_db()
    c = conn.cursor()
    rows = c.execute(
        "SELECT id, path, thumb_path, description FROM images WHERE description IS NOT NULL"
    ).fetchall()

    renamed = 0
    for img_id, path, thumb_path, desc in rows:
        directory, filename = os.path.split(path)
        stem, ext = os.path.splitext(filename)
        new_stem = _slug_from_description(desc)
        new_filename = new_stem + ext
        if filename == new_filename:
            continue
        candidate, i = new_filename, 1
        while os.path.exists(os.path.join(directory, candidate)):
            i += 1
            candidate = f"{new_stem}-{i}{ext}"
        new_path = os.path.join(directory, candidate)
        os.rename(path, new_path)
        if thumb_path and os.path.exists(thumb_path):
            tdir = os.path.dirname(thumb_path)
            new_thumb = os.path.join(tdir, os.path.splitext(candidate)[0] + ".jpg")
            if new_thumb != thumb_path and not os.path.exists(new_thumb):
                os.rename(thumb_path, new_thumb)
                thumb_path = new_thumb
        c.execute("UPDATE images SET path=?, thumb_path=? WHERE id=?", (new_path, thumb_path, img_id))
        renamed += 1

    conn.commit()
    conn.close()
    print(f"Renamed {renamed} images")

def remove_duplicates():
    """Delete duplicate images, keeping the first-scanned of each group.

    Two images are duplicates when their sha256 matches (byte-identical) or
    their phash matches (visually identical — e.g. re-encoded copies).
    Deletes the file and its DB row; the first row always survives.
    """
    conn = init_db()
    c = conn.cursor()
    rows = c.execute("SELECT id, path, sha256, phash FROM images ORDER BY id").fetchall()

    seen_sha, seen_phash, removed_ids, removed = {}, {}, [], []
    for img_id, path, sha, phash in rows:
        dup_reason = None
        if sha in seen_sha:
            dup_reason = f"byte-identical copy of {seen_sha[sha]}"
        elif phash and phash in seen_phash:
            dup_reason = f"visually identical to {seen_phash[phash]}"
        if dup_reason:
            if os.path.exists(path):
                os.remove(path)
            removed_ids.append(img_id)
            removed.append((path, dup_reason))
            continue
        seen_sha[sha] = path
        if phash:
            seen_phash[phash] = path

    if removed_ids:
        c.executemany("DELETE FROM images WHERE id=?", [(i,) for i in removed_ids])
    conn.commit()
    conn.close()
    print(f"Removed {len(removed)} duplicates:")
    for path, reason in removed:
        print(f"  - {path} ({reason})")
    return removed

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
