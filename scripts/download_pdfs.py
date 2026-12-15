"""Download the source PDFs for the IT Helpdesk corpus into data/raw_pdfs/.

Run from the repo root:  python scripts/download_pdfs.py
"""
import csv
import pathlib
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw_pdfs"
SOURCES = ROOT / "data" / "sources.csv"


def is_pdf(path):
    try:
        with open(path, "rb") as f:
            return f.read(5) == b"%PDF-"
    except OSError:
        return False


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with open(SOURCES, newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        dest = OUT / row["file"]
        if dest.exists() and is_pdf(dest):
            print(f"skip  {row['file']}")
            continue
        print(f"get   {row['file']}")
        tmp = dest.with_suffix(".part")
        req = urllib.request.Request(row["url"], headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=180) as r:
            tmp.write_bytes(r.read())
        if not is_pdf(tmp):
            tmp.unlink()
            raise RuntimeError(f"{row['url']} did not return a PDF")
        tmp.replace(dest)  # only a complete, valid file gets the final name
    print(f"{len(rows)} PDFs in {OUT}")


if __name__ == "__main__":
    main()
