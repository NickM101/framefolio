<div align="center">

# Framefolio

**Organize design wireframes and UI screens with a local AI vision model — no cloud, no API keys, nothing leaves your machine.**

[![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-16A34A)](LICENSE)
[![AI Model](https://img.shields.io/badge/vision%20model-Qwen2.5--VL%203B-4F46E5)](https://ollama.com/library/qwen2.5vl)
[![Runtime](https://img.shields.io/badge/runtime-Ollama-000000?logo=ollama&logoColor=white)](https://ollama.com/)
[![Storage](https://img.shields.io/badge/storage-SQLite-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)

<img src="docs/pipeline.svg" alt="Image Manager pipeline: Scan → Analyze → Dedup → Sort → Rename" width="720"/>

</div>

---

## ✨ Features

Framefolio turns a messy folder of website and mobile-app design captures into
a tagged, deduplicated, categorized library:

- **Recursive scanning** — point it at any folder tree; design images are inventoried in SQLite with SHA-256 and perceptual hashes (pHash) plus generated thumbnails.
- **9 image formats** — jpg, jpeg, png, webp, gif, bmp, tiff, avif, heic (iPhone photos), and svg (rasterized automatically).
- **Local AI tagging** — Qwen2.5-VL (3B) via Ollama writes a description, category, tags, and a confidence score for every image. 100% offline.
- **Smart deduplication** — removes byte-identical copies (sha256) and visually identical re-encodes (perceptual hash), keeping one copy of each.
- **Category sorting** — frames are moved into clean category folders (`E-commerce`, `Real Estate`, `Health & Wellness`…). The model's verbose output is normalized through a keyword layer so you get ~10 tidy folders, not 50 near-duplicates.
- **Readable renames** — `724559915_4535594383…n.jpg` becomes `logistics-company-website-showcasing-services.jpeg`, derived from the AI description.
- **Idempotent pipeline** — every stage is safe to re-run: re-scans are ignored via `INSERT OR IGNORE`, dedup keeps one copy, renames skip already-renamed files.

## 🚀 Quick Start

```bash
git clone <repo-url> && cd image_manager
python3 -m venv venv && source venv/bin/activate
pip install pillow imagehash ollama pydantic pillow-heif cairosvg
ollama pull qwen2.5vl:3b
```

Then run the pipeline on any dataset:

```bash
python app.py scan ~/Pictures/vacation    # inventory any folder tree
python app.py analyze                     # AI-tag unanalyzed images
python app.py dedup                       # drop duplicate images
python app.py sort                        # move into data/sorted/<Category>/
python app.py rename                      # rename to description slugs
```

> **Tip:** each stage is independent and resumable. If `analyze` is interrupted,
> just run it again — only images with no description yet are processed.

## ⚙️ How It Works

| Stage | What happens | Key module |
|---|---|---|
| **1 · Scan** | Walks the directory tree, hashes each image (sha256 + pHash), generates a 256×256 thumbnail, inserts into SQLite | `src/scanner.py` |
| **2 · Analyze** | Sends a downscaled image (~512px) to Qwen2.5-VL with a JSON schema; stores description, category, tags, confidence | `src/ai_analyzer.py` |
| **3 · Dedup** | Groups by sha256 (byte-identical) and phash (visually identical); deletes the later copies | `src/sorter.py` |
| **4 · Sort** | Normalizes the category through keyword rules, moves the file into `data/sorted/<Category>/`, updates the DB | `src/sorter.py` |
| **5 · Rename** | Slugs the AI description (stop-words and filler stripped) into the filename; renames thumbnails to match | `src/sorter.py` |

**Example transformation:**

```
data/sorted/E-commerce/725319546_1726224032157889_8409027985147594444_n (1).jpeg
                                                    ↓
data/sorted/E-commerce/mobile-shopping-app-interface-fashion.jpeg
```

## 🤖 AI Model & Performance

The vision model runs on [Ollama](https://ollama.com/) — entirely on CPU in the
current setup (no discrete GPU). Honest numbers on an Intel i5-8350U:

| Operation | Time |
|---|---|
| Scan + thumbnail | < 1 s per image |
| **Fresh** AI analysis | **~100 s** per image (vision prefill dominates) |
| Re-analysis of the same image+prompt | ~10 s (llama.cpp prompt cache) |

Practical notes:

- **Measure throughput with fresh images only** — the prompt cache makes repeat
  requests ~10× faster and will mislead any benchmark.
- The DB commits after every image, so long batches are interrupt-safe.
- Text generation is fast (~8 tok/s); the vision encoder is the bottleneck. A
  CUDA GPU would reduce per-image time to seconds.
- Per-request timings are visible in the Ollama log:
  `journalctl --user -u ollama | grep print_timing`

### Running Ollama in WSL2

If you're on Windows + WSL2, run Ollama as a WSL2 service (auto-starts with
`systemctl --user enable --now ollama`), then `localhost:11434` just works from
WSL-side Python. Note the model tag is **`qwen2.5vl:3b`** — not `qwen2.5-vl`.
Flash Attention (`OLLAMA_FLASH_ATTENTION=1`) is worth enabling for KV-memory
savings, though CPU vision-prefill speed barely changes.

## 🗄️ Database Schema

`data/inventory.db` — one table:

| column | purpose |
|---|---|
| `path` | current file path (unique — updated as files are sorted/renamed) |
| `sha256` | exact-content hash (dedup) |
| `phash` | perceptual hash (visual dedup) |
| `thumb_path` | generated 256×256 thumbnail |
| `description` | AI-generated one-sentence description |
| `category` | normalized category (folder name) |
| `tags` | JSON array of AI tags |
| `confidence` | model confidence, 0.0–1.0 |

## 📁 Project Structure

```
app.py              # CLI: scan · analyze · dedup · sort · rename
src/
├── scanner.py      # directory scanning, hashing, thumbnails
├── ai_analyzer.py  # Ollama vision analysis + category normalization
├── sorter.py       # dedup, category sorting, description-slug renames
├── imaging.py      # shared loaders (SVG rasterization, HEIC, transparency)
├── db.py           # SQLite schema + auto-migrations
scripts/
└── find_similar_images.py  # companion: standalone similarity checker (imagehash demo,
                             # supports ahash/phash/dhash/whash/colorhash/crop-resistant)
data/
├── inventory.db    # the inventory
├── thumbnails/     # generated previews
└── sorted/         # output: data/sorted/<Category>/
```

## 🛣️ Roadmap

- [ ] Parallel analysis (multiple Ollama slots)
- [ ] Near-duplicate detection with configurable pHash distance
- [ ] Simple web UI over the inventory
- [ ] Export sorted collections as ZIP

## 📄 License

Distributed under the [MIT License](LICENSE).
