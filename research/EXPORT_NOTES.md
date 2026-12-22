# Export notes

This branch is a sanitised export of research branches: one commit per strand and export date (the sections below). The source branches stay unchanged. Internal host, user and session
names were replaced by placeholders (`cpu-host`, `gpu-host`, `llm-host`, `session-NN`, `<user>`, `<scratchpad>`; since 2026-12-22 also `workstation`, `<data root>` and `~`).
Files rewritten this way no longer match hashes recorded for them in the original records.

Each rewritten file is listed with its original sha256 (the one the records cite) and its exported sha256.

| File | original sha256 | exported sha256 | original cited in the tree |
|---|---|---|---|
| docs/GOALS.md | 878a0020d14281db9d1be06438463e6571f8076f2eacb498ff5d703f77ad9a57 | 070e80382c49c99fcbe388f31bce1e17621d01e81d57a6c06269e68e63cb9fd2 | no |
| docs/PLAN_R2.md | 7bc96aac2ee8d358cea2359329fdf77fd55e084ea63aaed3e2be2376e471abd9 | 3a8f4c2686894035f0ca40039ea5463723cb312b67c4b10dbefe09cbde21ab7d | no |
| docs/PREREG_G8d1.md | f19c4382cb323c48b4e4b1ae6d0783ca85b4c091ac1d3cc1afaff67795db0ecb | 8622beae9eeb246b9dae3dfc1b80cf81017276dc3ae319b8be762dc688ad5b03 | no |
| docs/SYMBOLIC_REGRESSION.md | 3b0cd26c05d0a8822e3c308fd2d89a1dda0f5e9b82571ddd67c83657b86491a4 | ce80d8c16fbb901f4ef5ee463fbaa93974a9976332c7ce6f3c2c7cb669700176 | no |
| docs/UEBERBLICK.de.md | b9e18a5dfa15ebe10fed1c01a0ba23a4c99bde43358ce8f55ea23c6cff783fbb | 9021ac6c5132dac4ca65cb1798a5a3e1155c3b93473f187e5838ec6e4bece189 | no |
| research/philosophy/kit35/build_kit35.py | 1356a1833742c0e2df04cbe89c5f944f0062c6492a0b10d704810e35934eeaf0 | c146b369cd77a8ff975f859b453e4a99db737db26eba76af70c32a06f069982a | yes |
| research/philosophy/kit35/rule_prose.py | c1cd0a755f9be3e875e796271a4054569d9bba43b627ef3fb1a03d3bd2d86f52 | c6db10d7a4d183ae8e88a3549acb3bbab46d34f64d120337d3f575c786560e3a | yes |
| research/symbolic_regression/a2/PROTOCOL_A2_amendment1.md | d4acbe6ef0588fe4b1e4abbb11ba973d1d27a92c2731148a5e51a9e8ac66a60e | 94510acdf16b94c4c71c8ab1e4a724317497e24d893c44d37256d5c802b6fd0b | no |
| research/symbolic_regression/g8d/d1_collect.json | a7f9b618e63fce49a0c31f44bc2f261ca0e9ca600db3b4e19eff8161a328cd71 | 4b32bf1236f420bcb347f909fe8bd85d23b1817a06efa05426a7d1cd5f6661ad | no |
| research/symbolic_regression/g8d/d1_collect_final.json | 7ab270be8f79b37ce7918b7fe0756f6cbca744c62736a22eff0587758fd041c1 | d30269c77bd294b79f18a97ce926c559ec4fa4a56d76340f9760919f94d968f1 | no |
| research/symbolic_regression/q1/results_levers_fresh.json | 52582e4585e66f49f7a69acbec6db7c72cce9aaf8807180bb084516e10fa1f0b | b8cbf7d81d539b1833aabc48cb01597d62d6335e4a76022667e8086cce952e48 | no |
| research/symbolic_regression/q1/stated_recall_dev400.json | 42c37f719ec5d5347e67c57c1bf229edd415f376eb05258e90d207eb0c5384c6 | 54607f9a3b9a871f71ec6b8b96de1b6c86180b16a49e6eb00ccde3f66bd7b480 | no |
| research/z6/z6_hop.py | 3526d8b2189535e8f624f4db6b76c2b218b4634a3ea0c2cc76c4511ba39f99f2 | 73fc970ad741bd0136393f7c0d706d6dd80c094b97bab196792f43d67fcef354 | yes |

## Export 2026-12-22: sr-z2-w2n (source branch tip cd2a64e7)

112 files, byte copies of the strand's own paths; 0 files left out (blind sets or item-level gold).

No file needed sanitising.
