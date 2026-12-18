# IT Helpdesk LLM: continual pre-training + QLoRA

Assignment 1A, Variant 5 (IT Helpdesk & Incident Resolution).

I took `Qwen/Qwen2.5-0.5B` (base), continued pre-training it on about 1,800 pages of Red Hat and NIST documentation, then trained a QLoRA adapter so it answers helpdesk questions in a short, assistant-style way.

## Results

| | Result |
|---|---|
| Corpus | 12 PDFs, 1,817 pages → 1,631 clean pages (734K tokens) |
| CPT loss | 2.37 → 2.00 on fixed probe blocks (1 epoch, ~21 min on an M4 Pro) |
| Domain perplexity | 10.64 → 8.49 (−20.2%) on a decontaminated held-out set |
| General knowledge | 3/3 probe facts retained |
| Instruction data | 120 pairs, 96 train / 24 eval |
| QLoRA (Adapter B, r=16) | held-out ROUGE-L 0.094 → 0.131; answers end on EOS 24/24 (was 0/24) |

The model now writes in the style of the RHEL docs and answers like an assistant. It still gets details wrong sometimes, which is expected at 0.5B parameters. The notebook covers this in more detail.

## Data

- 6 RHEL 9 guides: basic settings, file systems, networking, security hardening, DNF, monitoring.
- 6 NIST SPs: 800-61r2, 800-61r3, 800-40r4, 800-123, 800-34r1, 800-92.

Links are in `data/sources.csv`. I didn't commit the PDFs themselves; `scripts/download_pdfs.py` downloads them.

## Repo layout

```
notebooks/Assignment_1A_CPT_QLoRA.ipynb   main notebook, executed with outputs
notebooks/Assignment_1A_CPT_QLoRA.html    HTML export of the notebook
domain_corpus/*.txt                       cleaned text, one file per PDF (Step 1)
instruction_dataset.jsonl                 120 instruction/response pairs (B1)
data/instruction_prompt_template.txt      prompt used to generate the pairs
data/sft_train.jsonl, sft_eval.jsonl      80/20 split
data/cpt_*_packed.parquet                 packed 1,024-token blocks (Step 2)
outputs/                                  loss curves, cleaning report, eval tables
scripts/download_pdfs.py                  fetch the source PDFs
scripts/validate_instructions.py          quality checks on the instruction set
```

## Running it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/download_pdfs.py
jupyter notebook notebooks/Assignment_1A_CPT_QLoRA.ipynb
```

It picks CUDA, MPS or CPU automatically. On a T4 it falls back to fp16 because the T4 doesn't support bf16. Model checkpoints go to `checkpoints/`, which is git-ignored because of its size.

## Notes on a few choices

- I pack into 1,024-token blocks, not the full 32k context. With Qwen's 152k vocabulary, the logits alone for one 32k sequence take about 10 GB in bf16 (20 GB in fp32), before activations, gradients and optimizer state. That doesn't fit in 24 GB.
- Qwen2.5 has no BOS token, so I use `<|endoftext|>` at both ends of each document.
- The RHEL guides repeat a lot of procedure text. I drop any eval line where at least half the words are covered by a 13-word sequence from the training pages. Before that step, 13.9% of eval tokens sat in a 64-token run that also appears in training; after it, 0%.
- My first adapter never learned to stop. `<|im_end|>` has the same small embedding norm as `<|im_start|>` in the base model, so it looks undertrained. Ending answers with `<|endoftext|>` fixed it.

## Team

Add your name and what you worked on here.

| Name | Contribution |
|---|---|
| Mohammed Ateequddin (@TPAteeq) | data pipeline, CPT, instruction set, QLoRA |
| Gloria Thomas (@2025ab05159) | block size write-up in Step 2 (PR #1) |
| Arathi K (@Arathi-bits) | separate CPT + QLoRA run on Colab (Ubuntu helpdesk docs) |
| Vignesh K (@vignesh24feb) | reviewed the final notebook and results |
