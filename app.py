"""Framefolio — CLI for the design-frame inventory pipeline.

Usage:
    python app.py scan <directory>   # inventory a dataset (any subfolders, many formats)
    python app.py analyze [--limit N]  # AI-tag unanalyzed images (~100s each on CPU)
    python app.py dedup              # remove byte-identical / visually identical copies
    python app.py sort               # move analyzed images into data/sorted/<Category>/
    python app.py rename             # rename images to slugs of their AI descriptions

Typical flow for a new dataset:
    python app.py scan /path/to/dataset && python app.py analyze && \
    python app.py dedup && python app.py sort && python app.py rename
"""
import argparse


def main():
    parser = argparse.ArgumentParser(description="Framefolio — design-frame inventory & AI tagging pipeline")
    sub = parser.add_subparsers(dest="cmd", required=True)

    scan = sub.add_parser("scan", help="scan a directory tree into the inventory")
    scan.add_argument("directory", help="dataset root (scanned recursively)")

    analyze = sub.add_parser("analyze", help="AI-analyze unanalyzed images")
    analyze.add_argument("--limit", type=int, default=50)

    sub.add_parser("dedup", help="remove duplicate images (sha256 + phash)")
    sub.add_parser("sort", help="move analyzed images into category folders")
    sub.add_parser("rename", help="rename images by AI description slugs")

    args = parser.parse_args()

    if args.cmd == "scan":
        from src.scanner import scan_directory
        scan_directory(args.directory)
    elif args.cmd == "analyze":
        from src.ai_analyzer import process_batch
        process_batch(args.limit)
    elif args.cmd == "dedup":
        from src.sorter import remove_duplicates
        remove_duplicates()
    elif args.cmd == "sort":
        from src.sorter import sort_analyzed
        sort_analyzed()
    elif args.cmd == "rename":
        from src.sorter import rename_by_description
        rename_by_description()


if __name__ == "__main__":
    main()
