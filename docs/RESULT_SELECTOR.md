# Evidence for the VI object selection experiments

Counts from 26 December 2026. Each entry counts exact assigned objects unless specified.
The source names below are relative to the local experiment archive. Hashes identify the files used.
The archive includes private inference data and is excluded from Git. These aggregate counts allow
arithmetic checks but do not constitute an independent replication.

## §4.17

- Original 80, unchanged / cosine / projection, Qwen3 24/27/30, rotated 24/31/32, Qwen4 73/73/73.
  Further 64, unchanged / fixed / adaptive, Qwen3 33/33/32 and Qwen4 61/60/60.
- Exact and revised readout and deletion control each passed 64/64. Semantic retrieval cosine 43,
  projection 40. Qwen4 blind / memory / four / eight scored 8/43/57/59 out of 64.
- Pooled first/within-four pairs for single, centroid, maximum, top-two mean and fitted mixture
  were 70/108, 63/99, 72/106, 71/108 and 77/114 out of 144. Three detailed questions on the
  restricted catalog gave 50/63 versus 43/61 out of 64.

## §4.18

Of 144 targets, 108 were visible. Mixed, gold, teacher, linear, first, direct and reversed
scored 70, 73, 69, 73, 70, 97 and 96. Mixed minus first by topic in groups of eight
was [4,0,0,-1,-2,-1,0,-1,0,0,0,2,1,0,1,-1,-1,-1]. Readout matched 144 selections.

## §4.19

Natural, nearest, random, combined and decline scored 74, 57, 67, 57 and 60 out of 144.
Nearest minus natural by topic was [1,-2,-1,-3,-3,0,-1,0,-1,-2,0,-1,0,-2,-1,0,0,-1].
Of 38 declines, 12 were correct. Pair penalties changed 73 to 73 with two gains and two losses.
For a topic difference vector, enumerate all sign assignments and count the fraction whose
absolute sum reaches or exceeds the observed absolute sum.

## §4.20

Linear first/within-four was 68/106. Across seeds 0–2 the word GPT scored 23/33, 15/29, 20/32
and the projected GPT 27/56, 27/62, 27/53. Each GPT fitted all 720 training rows.

## SHA-256 of local evidence

```text
ecbd7eb7aaae0f0d22021dd51645ed3bb2d3e248c12f0311efda99fe9bbd3f63  result.json
3288d451b4d47d0055ac3f0537bae8ff9ced637379183d29d69c98b1343dea83  robustness.sha256
bc2caff630916dae626f9f34c3397968d3f78423444b7d4eba0884612acfd2d8  gate/q3scores.json
6669cd8d2d71dc848f31ea3a0dd3f474e92da8a430d80a3d9745bea0306b846b  gate/q4scores.json
9fea1f7328d32927c2230d9b91860b1b377bedcad5b5a6d15a213908ae84cd01  gate/evidence.sha256
2f490440108dca130acd91688e868da355e378b0cad647b92b231f814aa7fde5  memory/summary.json
ac0a8a1c5e0b87ac91e423fc3aa8e7168866bc4a1d1f79ae1017dd0d983e82e4  memory/evidence.sha256
861f9abeb5bbdd574908a6216f386f55dd20401309f02002a21fe435efa381d8  multi/results144.json
26ee2e348c0c0c9151eebc675eefd7de97888868f82a25c1fcdbafa9f860fca6  multi/fusion.json
24b8f8c2494c7a8e1ef419fb360ee0e235d829f2903e31a2bf84abb7cfae58e7  multi/long-result.json
0b361b1b5780560f8dd54276405641cf67bdfc6c61fdd73f9ee6d655c1feb62e  multi/evidence.sha256
6340db2305fa10c828d785a7bb64bb81bd0e59168003d2388d8fc2a033ea77fc  selector/result.json
7fe3ee1f5bc6a9e31c2b36209b4eec8744bee79e32c0663a2b87119c7f1df07f  selector/oof.npz
3c7b4a5fcf911455653b1a4439c00b4c7980ced8c5d9e186a3ac8f19c87f0a11  selector/decoded.json
3ed77d31e62dbd840c06434fb4ee4ebcf9f1c2ff96db14727f6c84f485e8b7e3  selector/evidence.sha256
577d1167d0a8fa5faa6433ae091d3bb667665347ca753c64f9f71d9e6c2f0a37  negatives/results.json
4d6ded5a695ab08032d4af1f9c53ba09527de4158afaa6c323c78c5639652aeb  negatives/pairs.log
57b06e376d2e361766a8727ccc2edb2f5db083103f9a5aa0731f95aec951a463  negatives/evidence.sha256
3f6d6aee2a1c5323ad7352fe2abe1f25b51e1fe2fc233253a0aef5c3a7b11878  symbols/log
dd6265d968a978c1861ca47c63ffe8ee741116caee881e583b24955f51a1c40a  symbols/evidence.sha256
```
