# Image Manager

Local image inventory and tagging tool. Scans folders of images, deduplicates them
via hashing, generates thumbnails, and (in progress) tags/describes images with a
local vision model — nothing leaves the machine.

## How it works

1. **Scan** — `src/scanner.py` walks a target directory, and for every image:
   - computes a **SHA-256** hash (exact duplicates)
   - computes a **perceptual hash** (`imagehash.phash`, near-duplicates)
   - generates a **256×256 thumbnail** into `data/thumbnails/`
   - inserts the record into SQLite with `INSERT OR IGNORE` (safe to re-scan)
2. **Database** — `src/db.py` creates/opens `data/inventory.db`:

   | column | purpose |
   |---|---|
   | `path` | absolute path to the image (unique) |
   | `sha256` | exact-file hash |
   | `phash` | perceptual hash for near-duplicate detection |
   | `thumb_path` | path to the generated thumbnail |
   | `description` | AI-generated image description |
   | `category` | AI-assigned category |
   | `tags` | AI-generated tags |
   | `confidence` | model confidence score (0–1) |

3. **AI tagging** (in progress) — `app.py` drives the pipeline end to end using
   **Qwen2.5-VL (3B)** via Ollama to describe/tag images locally. The model is
   already pulled and verified.

## Project layout

```
app.py              # entry point (WIP)
src/scanner.py      # directory scanning, hashing, thumbnails
src/db.py           # SQLite schema/connection
assets/             # sample images
data/inventory.db   # scan results
data/thumbnails/    # generated thumbnails
```

## Setup

Requires Python 3.10+. From the project root:

```bash
python3 -m venv venv
source venv/bin/activate
pip install pillow imagehash ollama pydantic pillow-heif cairosvg
```

Supported formats: jpg, jpeg, png, webp, gif, bmp, tiff, avif, heic (iPhone
photos), and svg (rasterized at scan time). Nested folder structures are
scanned recursively; thumbnails are keyed by full path so same-named files in
different folders don't collide.

### Ollama (WSL2 service)

Ollama runs natively in WSL2 as an auto-starting user service (v0.40.26+, Flash
Attention enabled via `OLLAMA_FLASH_ATTENTION=1`), listening on `localhost:11434`.

```python
import ollama

client = ollama.Client(host="http://localhost:11434")
response = client.chat(model="qwen2.5vl:3b", messages=[...])
```

- Pull the model: `ollama pull qwen2.5vl:3b` (note the tag is `qwen2.5vl`, not
  `qwen2.5-vl`)
- **Speed on CPU** (i5-8350U): text generation is fast (~8 tok/s), but the vision
  prefill dominates — **~100s per fresh image** regardless of Flash Attention
  (which is enabled anyway; it helps KV memory, not CPU prefill). Downscaling
  to 512px (`ai_analyzer.py` does this) doesn't help much either: Ollama encodes
  ~1,100 image tokens per request for this model.
- **Repeat requests are cached**: llama.cpp prompt caching makes re-analyzing an
  identical image+prompt take ~10s. Useful for development; don't use it as a
  throughput estimate — measure with fresh images.
- The server logs per-request timings: `journalctl --user -u ollama | grep print_timing`

## Usage

```bash
python app.py scan /path/to/dataset   # inventory any folder tree
python app.py analyze                 # AI-tag unanalyzed images (~100s each on CPU)
python app.py dedup                   # drop byte-identical / visually identical copies
python app.py sort                    # move analyzed images into data/sorted/<Category>/
python app.py rename                  # rename images to slugs of their AI descriptions
```

Or in Python:

```python
from src.scanner import scan_directory
from src.ai_analyzer import process_batch
from src.sorter import remove_duplicates, sort_analyzed, rename_by_description

scan_directory("assets")
process_batch(50)
remove_duplicates()
sort_analyzed()
rename_by_description()
```

Results land in `data/inventory.db`; thumbnails in `data/thumbnails/`.
