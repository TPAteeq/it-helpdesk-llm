"""Quality checks for instruction_dataset.jsonl.

Checks:
  - every row has instruction/response, response >= 30 words, <= 3 sentences
  - no instruction template (first 3 words) used in more than 20% of rows
  - no response copies 8+ consecutive words from its source document (verbatim check)
  - no duplicate instructions
  - coverage: pairs per source document and per question type

Run from the repo root:  python scripts/validate_instructions.py [path]
Exit code is 1 if any hard check fails.
"""
import collections
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
MIN_WORDS = 30
MAX_SENTENCES = 3
MAX_TEMPLATE_SHARE = 0.20
NGRAM = 8


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def sentences(text):
    # split on . ! ? followed by a space and a capital letter, ignoring common abbreviations
    text = re.sub(r"\b(e\.g|i\.e|etc|vs|Rev|Sec|No|Fig)\.", r"\1<dot>", text)
    return [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", text.strip()) if s]


def ngrams(tokens, n):
    return {" ".join(tokens[i:i + n]) for i in range(len(tokens) - n + 1)}


def main(path):
    rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    corpus = {p.stem: ngrams(words(p.read_text(encoding="utf-8")), NGRAM)
              for p in (ROOT / "domain_corpus").glob("*.txt")}
    problems = []

    for i, r in enumerate(rows):
        if not r.get("instruction") or not r.get("response"):
            problems.append((i, "missing instruction/response"))
            continue
        n_w = len(r["response"].split())
        n_s = len(sentences(r["response"]))
        if n_w < MIN_WORDS:
            problems.append((i, f"response too short ({n_w} words)"))
        if n_s > MAX_SENTENCES:
            problems.append((i, f"response has {n_s} sentences"))
        src = corpus.get(r.get("source"), set())
        # file paths and --options may match the source exactly; check prose only
        prose = re.sub(r"\S*[/=_<>]\S*|(?<!\S)-\S+", " ", r["response"])
        copied = [g for g in ngrams(words(prose), NGRAM) if g in src]
        if copied:
            problems.append((i, f"copies source text: '{copied[0]}'"))

    dupes = [k for k, v in collections.Counter(r["instruction"].strip().lower() for r in rows).items() if v > 1]
    for d in dupes:
        problems.append((-1, f"duplicate instruction: {d[:60]}"))

    templates = collections.Counter(" ".join(r["instruction"].split()[:3]).lower() for r in rows)
    top_t, top_n = templates.most_common(1)[0]
    flagged = {t: n for t, n in templates.items() if n / len(rows) > MAX_TEMPLATE_SHARE}

    lengths = [len(r["response"].split()) for r in rows]
    print(f"rows: {len(rows)}")
    print(f"response words: min {min(lengths)}, mean {sum(lengths) / len(lengths):.1f}, max {max(lengths)}")
    print(f"distinct instruction openings (first 3 words): {len(templates)}")
    print(f"most common opening: '{top_t}' x{top_n} ({100 * top_n / len(rows):.1f}%)")
    print(f"templates over {int(MAX_TEMPLATE_SHARE * 100)}%: {flagged or 'none'}")
    print("by type:", dict(collections.Counter(r.get("type") for r in rows)))
    print("by source:", dict(collections.Counter(r.get("source") for r in rows)))

    if flagged:
        problems.append((-1, f"template over limit: {flagged}"))
    if problems:
        print(f"\n{len(problems)} problem(s):")
        for i, p in problems:
            print(f"  row {i}: {p}")
        return 1
    print("\nall checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else ROOT / "instruction_dataset.jsonl"))
