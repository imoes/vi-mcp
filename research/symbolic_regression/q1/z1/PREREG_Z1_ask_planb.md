# PREREG Z1 ask probe, plan B's reader on the same items (08.12.2026)

Frozen by commit before any item is given to this model and before this session has read any output of the R3r run (PREREG_Z1_ask.md, running since
11:44 UTC). Asked for by the coordinator. **It decides nothing.** It shows, on our own items, what a small reader that was trained to be asked can do.

- **Model:** sjrhuschlee/deberta-v3-base-squad2, revision 958684b5396a32ef9e770dc072f0452578f66e8f, MIT licence, trained on SQuAD 2.0, so it knows
  "no answer". model.safetensors e93679f7885c7041d87f…. Not trained by us. On the CPU, float32.
- **Items:** items_ask.json as frozen (cb54b566): 52 missed, 44 unstated, 200 harm, and the 52 wrong-paragraph controls. No plumbing items.
- **Question:** one fixed English sentence per relation (ASK in probe_qa.py), with the title without its parenthetical. Text: the paragraph.
- **Answer:** the best span of at most 30 tokens, in windows of 384 tokens with stride 128. **No answer** when the no-answer score is at least as high, the
  model's own threshold (0).
- **Right value:** probe_match.match, as in PREREG_Z1_ask.md.
- **Reported:** with the no-answer option: found of 52, answered of the 44 unstated, lost of 200, answered with the wrong paragraph. Beside it, forced
  to answer, which is what R3r's forced beginning does: found of 52, lost of 200. The 27 and 25 parts as for R3r.
- **For orientation only,** the report's bars for a trained reader: at least 31 of 52 found, at most 4 of 44 invented.

**Prediction (estimate):** 28 of 52 found (22 to 34), 12 of 44 unstated answered (7 to 18), 16 of 200 lost (8 to 26). Forced: 33 of 52.

**Limits:** it can only mark text, so it cannot write "France" for "French"; a nationality question may draw the demonym, which the rule counts only if
gold has it. One phrasing per relation, not tuned. SQuAD is Wikipedia too, so a paragraph could occur in its training data. Everything in
PREREG_Z1_ask.md §8 applies.

**Tested before the freeze:** one run on the invented paragraph.
