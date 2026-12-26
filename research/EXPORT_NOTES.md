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

## Export 2026-12-22: clingo-think (source branch tip 1975b5b0)

323 files, byte copies of the strand's own paths; 8 files left out (blind sets or item-level gold).

| File | original sha256 | exported sha256 | original cited in the tree |
|---|---|---|---|
| research/clingo_think/DIARY.md | 62a53794a344295032385bc1e4d1817643d9a56cd04d263c6445d66757dcbf11 | b982b1bd52ba853fa233c1e984b1d3ba16fa7dede8fd1df8a75f4e66dc3c481f | no |
| research/clingo_think/PLAN_CT.md | 18c4ef394a97df0cc5e3dde7b40b0613531f0119a55fbc0b4b4203b50d8ad001 | bb21d06bc1e10a7aa360306540b126a44ea81e3e211596b2a42349234e7c1fca | no |
| research/clingo_think/build_examiner_ct.sh | 5c33e7b83fefc35123194704348b0be91c0476508b2613260371f456c7c0f57f | 5f5c428c701d032315c16736c297e24709d753ae4a6cfc5123931531c2e0dddd | no |
| research/clingo_think/ct_s1b_amend3_rerun.sh | c3e0c24287cf1639f007dc7ac752b2c0c3acf1beef51382721f9052a950668bd | c23cc85ae862ff3b601b2dd306a46e8edf62fca4db10f5e7b16b1948f530ddf8 | no |
| research/clingo_think/reeval_ct_s2_3070.sh | 314207798d1b52be27b1b44b2dd54148a8db1eb7dbb7943fad85d2b082bea76c | 23d29d736e28185fb76b99f68405e6e81d2a3fb47eafb5491fe3cc716fe77137 | no |
| research/clingo_think/results_ei/ei_mutants_amend1.json | bc69ad08d1ff04e1bf8b881982453520c2e40393bf824bfa59bfd2288f4a3ef9 | 008e1ac90d9419f064b2670c93642970779c8f1bbdf7322c3c92eec28acdca1e | yes |
| research/clingo_think/run_ct_s1b_3070.sh | 8173771dd797bdd7f928bc0675896a82dfd94a25178ade1408af857dabbda34e | 638791397eb0280ef98e6b9c772a09a838e0e10d4f834bca79a7bd7c99529791 | no |
| research/clingo_think/run_ct_s2_3070.sh | 53ce0c27ad95ae3256483a2f47582142c08d572fc2b86dda267d882d8a87be34 | bf3312a9bd0bcd4c09ffdc54badb8847ae1336832a60f8d94a680c68e2a24c9e | yes |
| research/clingo_think/run_ct_s2_pilot2_3070.sh | 8108d4e61960e71d8ac9228845929d6deca6d1f2ffdb5099ab08ff40959bfff3 | 167cde8c41a815ff3aed294037664c73706a85d7638ddf7e4b21332871675130 | no |
| research/clingo_think/run_ct_s2_pilot_3070.sh | 33d75cb27ce297a578cbec707cb51a67eca65b6d33e7914401a3438f7c4e4973 | 17eedf2ed8e6513304e5b3c8989ed12bee798b512219c2cf47982fdc3581a9bc | yes |
| research/clingo_think/run_ei_p3b_3070.sh | fd501394845236387d8962541c0816c2fa862daab15fe0fadcc88fa53178c928 | 68ccc2ea6b6da9e8936583a599bd147916d293c42028dbdc174969acdc67c472 | no |
| research/clingo_think/run_rlvr_measure_3070.sh | a3c4726acdfa47eac93ff25b9466e0fd5f2ee98c238ada5faabeae8209e4470c | c6002a4298e5ef3605408c811614e63e381ffff9b628b121db8d6814b430c9c5 | no |
| research/clingo_think/run_rlvr_signal_3070.sh | 0592d4940e02e2fa931b52c687f78951885ad2a2253fec5df9360d47a1a96f93 | bdc7e1fe6f85d051e33644602cf7b6d67a699d28c5125f3d17f6a4b408fbc8c8 | no |
| research/clingo_think/run_rlvr_smoke_3070.sh | 95d03042af84584a3a21a81a1c789c74a83523ee51dbd53cf0da103ab3229b4b | 02c104127d9185b48d073130186d59d7024749c1d184da3359d9f9a10c37f3ec | yes |
| research/clingo_think/run_z12_l1_3070.sh | 2742ad65826acd43724a5b45db72eddcd00e27116d9e394667157ac91e0925d3 | 8996a7a5f8268f4e32e51996d3e5d6dd5186879239f6460e97db59e83b45c14d | yes |
| research/clingo_think/run_z12_l1_a2_3070.sh | 594efabe81f84fca097bd0a5d09eaebdefde982db4f957021aed2d414f263835 | bf0a8e607bb06083228481ee9198482b58ffad2206957feebefbec42d655766f | yes |
| research/clingo_think/run_z12_l1b_3070.sh | 7a4d5c38be8314e24077b2123d4cec6c0a1b9070eacf664ec98215ca91fd7dbc | 7fbe94d353fbdde9870bef353aec7b664c359a1a98180f8e67a17aa17d3b52f5 | yes |
| research/clingo_think/run_z12_l1b_author_3070.sh | 9516d8ad054244e4dbef073958ad2ff918210e0316c9e7620d6981618754fb75 | ab312d1ef919bed6237b379d9ddd6debf7fc34b4e60c7666d5ab97a2844f5423 | yes |
| research/clingo_think/run_z12_l1b_balance_3070.sh | f2c3dea1020bac21cd25b4976098d1ebbd5b8ea5ae3194f5dd069e58c682eb09 | 8de704e05d255c01ab2ec4c92781b2cb55832393ae4d4c1744302ce735fa1a80 | yes |
| research/clingo_think/run_z12_l1b_probe_3070.sh | 10a05e4aa1199ba5b421a83e9dd9965146366010d0e86af397bb2f9d05fc22d0 | 6f9f1fe3fbb80c4494141e0cbd83409607c975085d2cb1d86653a3a2797a270c | yes |
| research/clingo_think/run_z12_l1br_3070.sh | 5494c3e9bf05f09d528998185914dddf6da542849af0f638659d20420badfc02 | 03b98c4b2c8f23b4cbd4cc6d9b44800723fb14081f8ec5800777696991661592 | yes |
| research/clingo_think/run_z12_l1br_stress_3070.sh | 95ec7dba98704f90c38778ae3b81b2658a420d72ee60025da166ec5873e1a053 | ae2b3403b0c0970c5daedc20b4209b3c5b5fb96199c2c21413c06345866c8704 | yes |
| research/clingo_think/run_z12_l2_3070.sh | 1648e72f051bfb7164705aca13887b71f0dc4b68dc0865a33da426a441a00844 | e2da16143e963e0c2e6e93f38b221551815dcef36efd9bede9b0be5e70820f15 | yes |
| research/clingo_think/stop_before_F.sh | 7447defdb303efedd9da650db48dab4483b10f0b87521900ffea662a9cf24872 | 6186b01eab38fcd03d519cf0473d52b1770cf149452716dc1f4743ddbee459de | no |

## Export 2026-12-22: z13 (source branch tip e9dedfcf)

117 files, byte copies of the strand's own paths; 0 files left out (blind sets or item-level gold).

| File | original sha256 | exported sha256 | original cited in the tree |
|---|---|---|---|
| docs/PREREG_Z13_4.md | 6518453966a37609cb264105318204c77851e263c7dad42c9afceafa4bbbd4cf | 2bf13092d8ec879652f26b7f975eed00cff77424380c343dc8d4f8359f6acf22 | yes |
| docs/PREREG_Z13_4_A1.md | 4ac8cb3a5ea92cc0b73364f6115d80db41bc78ed6094c8d92439e8cafba882c0 | 17f6f877529d16bb5d8da867717c0391d91c25b47250ce1039d50b6ececb8224 | yes |
| docs/PREREG_Z13_4_stage2.md | 79711debb4f9e5228f1fc5742ecb60db1908510cfcc86ebf4953b945a7ac1d58 | 2ffbe4550f9f5b506221736e0569d41bf6b8ff21a122ec99a9797916d7eaf7e6 | no |
| docs/PREREG_Z13_5_DRAFT.md | 81a2fcda261abe881e40fde14af2fc29dd9fe9b6b496b1b132b9af0d1e3bb91a | 963d1d1c42c569d22c5148bb65ddc944beec384a9c4f6f3fd8a7315ed94ab12d | no |
| docs/PREREG_Z13_8_stage2.md | 159d7f91f8a0de81db41fcf5472b55981432296061576cdbe3e4fffdbbb599c9 | 0f5777380a95bc06204f7da4c1cbeda378356d760212540639ca82cd318db3f6 | yes |
| docs/RESULT_Z13.md | f0b1f8e186b0a57dff076a0871b61faeae77866cf7ab793f13d373fa03bcc954 | abd15c6ff2b08881e932a1adb7df1aaa3f55c9146df87334631d48f99bf4085f | no |

## Export 2026-12-22: z13-paper (source branch tip 5c700239)

1 files, byte copies of the strand's own paths; 0 files left out (blind sets or item-level gold).

No file needed sanitising.

## Export 2026-12-22: z17 (source branch tip 245641fc)

53 files, byte copies of the strand's own paths; 0 files left out (blind sets or item-level gold).

| File | original sha256 | exported sha256 | original cited in the tree |
|---|---|---|---|
| docs/Z17_STAGE1.md | 0695afd432406787ae8ca0fe33927a748d28553f0c6d40f905da9bad2740b770 | 2004047a86e5e4fbea0a90a90327b86d8a33f46b09685d9f5c709018e1087873 | no |

## Export 2026-12-24: z18 (source branch tip 32234ac4)

153 files, byte copies of the strand's own paths; 0 files left out (blind sets or item-level gold).

| File | original sha256 | exported sha256 | original cited in the tree |
|---|---|---|---|
| research/z18/z18_explore.py | 78993af7691ddabb29cb53da35b0309e24baa251917b79f42dc1aa601dbebe08 | d413b9802a5db469f42972163669e36d55d9863f359ce54d6e5f4bb870ef0429 | no |

## Export 2026-12-24: z2-w2n-hard (source branch tip 6d3bb915)

17 files, byte copies of the strand's own paths; 0 files left out (blind sets or item-level gold).

No file needed sanitising.

## Export 2026-12-24: z2-w2n-memtime (source branch tip b0ec7c46)

12 files, byte copies of the strand's own paths; 0 files left out (blind sets or item-level gold).

No file needed sanitising.

## Export 2026-12-24: z13-small (source branch concept-small-vi, tip d92d0bcf)

49 files, byte copies of the strand's own paths (every changed path naming Z13 small since the merge base with main); 0 files left out (blind sets or item-level gold: the sealed gate part of attempt 2 and all writer outputs stay off the repository). docs/README.md index rows and two files of other strands on the source branch are not part of this export.

| File | original sha256 | exported sha256 | original cited in the tree |
|---|---|---|---|
| docs/AMEND_Z13_SMALL_2_1.md | 4d61282b31f9811ef05e3909bd3b39f5eeb472fe098137494d44fb758b254a1e | 400a47448d7c368b73b93f75fcb9e4f2c9fb36c5dfd63e61fd46135ec9c88e28 | no |
| docs/D4_DRAFT_Z13_SMALL.md | 5577f56597123d6dfd02cd7ca85e5b75a44b8beb81269b85fea354c668d12616 | 70789cd18620882ec4cf9075913646dec820297e65b144374bc6aa96d3c9b8df | no |
| docs/DEVIATIONS_Z13_SMALL.md | b7c4530418e8596b424140c6512291efbf3f5f46478510a432b7c6278d414d39 | a7d3f1d6b1a777440193d8b3f6335099cdd109dea34eb51a8fdf4b2bd978d17b | no |
| docs/RESULT_Z13_SMALL_D4.md | 01df86f4244c5b8c713fcc2c5ba362467a5fda617a03574782f2536885b3fafd | b7413d8e7112914df5b255433040da229e861fc8aa5eb63d00a841d1cb89697d | no |
| docs/RESULT_Z13_SMALL_D5.md | 879fcdf1a9201b48df8afb38da249c9830442afba5b967a124fb113cc6ad0659 | da9a3aa06c0b3a4d4342901948ad5a8412200116510cca71f97ce56a16c0f1a3 | no |
| scripts/z13small_a2_runs/w1_codex_run.sh | afde45262d804d8807d89b87d30460304b51f95e17ced814ea3d87f33fb45341 | c9a4524e75154baf0d5339718b5ae4957bc14201af2f0ecc9e7d4c91cc0d2154 | no |
| scripts/z13small_a2_runs/w3_step2_run.sh | c6d85caf97f940fd1704cdcf1ff70d274a5913a447a27d96cedab85ed653bb98 | 12c1385929df58057d73df30c773a9fcf88c867e81f6a6a6f24e38b919a82de4 | no |
| scripts/z13small_a2_runs/w3_topup_run.sh | 357cc904f5043b651bd926d7750b7132319848a5140851faa3502a2469dcd786 | 41748193558ea4b8ac09017b3cbbfc725a24177027db7781e6853a5e0862fb51 | no |
| scripts/z13small_a2_runs/x_run_a2.sh | 7f02320490a2695545c2d2cb19a81f333e3fe0dd1691b8ce8c9286295d3f5243 | 3bace07cf69b44e583b56f9ff9812b788b7205cc52c8fc7d70be9018ab057746 | no |
| scripts/z13small_a2_runs/x_seq_a2.sh | d325665c379c728e5737e50e8b27ee7ad15b6ff36f6ee90f5a9bd7bf150646ee | 89ed78e804a9bb0a6bfa53902f5378521417e61871051213d97a3f5f753d38f1 | no |
| scripts/z13small_dev_models.py | 8ee869ce6db5024476afe5b01427dc990a773b811936199d29c8f4006fe7d533 | 73463a78c068360a4c58e97d6d299560656be21dbf64532e3e647910b99b8820 | yes |
| tests/test_z13small_d5.py | 6fa9430d5b356f1292363172c590eaa86d231882fbe7a6738b1cabffa081ac1f | b996f693d77908147b55aa60d5abf12c96dad250f2d4386c4df55b44aae1c4e0 | no |
| tests/test_z13small_dev.py | 21dabc16015a304c47fb8c2d9bb76086cb9169e0a8ec70d777eeecbbd7521b8a | db75382c88e494f40aeb9b9d092238c7ae2553e500f0600ca0734ec71efe098d | no |

## Export 2026-12-25: clingo-think (source branch tip 38562b0a)

326 files, byte copies of the strand's own paths; 9 files left out (blind sets or item-level gold).

| File | original sha256 | exported sha256 | original cited in the tree |
|---|---|---|---|
| research/clingo_think/DIARY.md | 10bc0bc24305df2e5f6d599a3e54aca4c72acae1dcfe7294e3d6e1e4cdaa2af1 | 837871fe56ea31aee068ac5fd2a8486b31d64f176dc2cbf0595d4b53481d2b01 | no |
| research/clingo_think/PLAN_CT.md | 18c4ef394a97df0cc5e3dde7b40b0613531f0119a55fbc0b4b4203b50d8ad001 | bb21d06bc1e10a7aa360306540b126a44ea81e3e211596b2a42349234e7c1fca | no |
| research/clingo_think/build_examiner_ct.sh | 5c33e7b83fefc35123194704348b0be91c0476508b2613260371f456c7c0f57f | 5f5c428c701d032315c16736c297e24709d753ae4a6cfc5123931531c2e0dddd | no |
| research/clingo_think/ct_s1b_amend3_rerun.sh | c3e0c24287cf1639f007dc7ac752b2c0c3acf1beef51382721f9052a950668bd | c23cc85ae862ff3b601b2dd306a46e8edf62fca4db10f5e7b16b1948f530ddf8 | no |
| research/clingo_think/reeval_ct_s2_3070.sh | 314207798d1b52be27b1b44b2dd54148a8db1eb7dbb7943fad85d2b082bea76c | 23d29d736e28185fb76b99f68405e6e81d2a3fb47eafb5491fe3cc716fe77137 | no |
| research/clingo_think/results_ei/ei_mutants_amend1.json | bc69ad08d1ff04e1bf8b881982453520c2e40393bf824bfa59bfd2288f4a3ef9 | 008e1ac90d9419f064b2670c93642970779c8f1bbdf7322c3c92eec28acdca1e | yes |
| research/clingo_think/run_ct_s1b_3070.sh | 8173771dd797bdd7f928bc0675896a82dfd94a25178ade1408af857dabbda34e | 638791397eb0280ef98e6b9c772a09a838e0e10d4f834bca79a7bd7c99529791 | no |
| research/clingo_think/run_ct_s2_3070.sh | 53ce0c27ad95ae3256483a2f47582142c08d572fc2b86dda267d882d8a87be34 | bf3312a9bd0bcd4c09ffdc54badb8847ae1336832a60f8d94a680c68e2a24c9e | yes |
| research/clingo_think/run_ct_s2_pilot2_3070.sh | 8108d4e61960e71d8ac9228845929d6deca6d1f2ffdb5099ab08ff40959bfff3 | 167cde8c41a815ff3aed294037664c73706a85d7638ddf7e4b21332871675130 | no |
| research/clingo_think/run_ct_s2_pilot_3070.sh | 33d75cb27ce297a578cbec707cb51a67eca65b6d33e7914401a3438f7c4e4973 | 17eedf2ed8e6513304e5b3c8989ed12bee798b512219c2cf47982fdc3581a9bc | yes |
| research/clingo_think/run_ei_p3b_3070.sh | fd501394845236387d8962541c0816c2fa862daab15fe0fadcc88fa53178c928 | 68ccc2ea6b6da9e8936583a599bd147916d293c42028dbdc174969acdc67c472 | no |
| research/clingo_think/run_rlvr_measure_3070.sh | a3c4726acdfa47eac93ff25b9466e0fd5f2ee98c238ada5faabeae8209e4470c | c6002a4298e5ef3605408c811614e63e381ffff9b628b121db8d6814b430c9c5 | no |
| research/clingo_think/run_rlvr_signal_3070.sh | 0592d4940e02e2fa931b52c687f78951885ad2a2253fec5df9360d47a1a96f93 | bdc7e1fe6f85d051e33644602cf7b6d67a699d28c5125f3d17f6a4b408fbc8c8 | no |
| research/clingo_think/run_rlvr_smoke_3070.sh | 95d03042af84584a3a21a81a1c789c74a83523ee51dbd53cf0da103ab3229b4b | 02c104127d9185b48d073130186d59d7024749c1d184da3359d9f9a10c37f3ec | yes |
| research/clingo_think/run_z12_l1_3070.sh | 2742ad65826acd43724a5b45db72eddcd00e27116d9e394667157ac91e0925d3 | 8996a7a5f8268f4e32e51996d3e5d6dd5186879239f6460e97db59e83b45c14d | yes |
| research/clingo_think/run_z12_l1_a2_3070.sh | 594efabe81f84fca097bd0a5d09eaebdefde982db4f957021aed2d414f263835 | bf0a8e607bb06083228481ee9198482b58ffad2206957feebefbec42d655766f | yes |
| research/clingo_think/run_z12_l1b_3070.sh | 7a4d5c38be8314e24077b2123d4cec6c0a1b9070eacf664ec98215ca91fd7dbc | 7fbe94d353fbdde9870bef353aec7b664c359a1a98180f8e67a17aa17d3b52f5 | yes |
| research/clingo_think/run_z12_l1b_author_3070.sh | 9516d8ad054244e4dbef073958ad2ff918210e0316c9e7620d6981618754fb75 | ab312d1ef919bed6237b379d9ddd6debf7fc34b4e60c7666d5ab97a2844f5423 | yes |
| research/clingo_think/run_z12_l1b_balance_3070.sh | f2c3dea1020bac21cd25b4976098d1ebbd5b8ea5ae3194f5dd069e58c682eb09 | 8de704e05d255c01ab2ec4c92781b2cb55832393ae4d4c1744302ce735fa1a80 | yes |
| research/clingo_think/run_z12_l1b_probe_3070.sh | 10a05e4aa1199ba5b421a83e9dd9965146366010d0e86af397bb2f9d05fc22d0 | 6f9f1fe3fbb80c4494141e0cbd83409607c975085d2cb1d86653a3a2797a270c | yes |
| research/clingo_think/run_z12_l1br_3070.sh | 5494c3e9bf05f09d528998185914dddf6da542849af0f638659d20420badfc02 | 03b98c4b2c8f23b4cbd4cc6d9b44800723fb14081f8ec5800777696991661592 | yes |
| research/clingo_think/run_z12_l1br_stress_3070.sh | 95ec7dba98704f90c38778ae3b81b2658a420d72ee60025da166ec5873e1a053 | ae2b3403b0c0970c5daedc20b4209b3c5b5fb96199c2c21413c06345866c8704 | yes |
| research/clingo_think/run_z12_l2_3070.sh | 1648e72f051bfb7164705aca13887b71f0dc4b68dc0865a33da426a441a00844 | e2da16143e963e0c2e6e93f38b221551815dcef36efd9bede9b0be5e70820f15 | yes |
| research/clingo_think/stop_before_F.sh | 7447defdb303efedd9da650db48dab4483b10f0b87521900ffea662a9cf24872 | 6186b01eab38fcd03d519cf0473d52b1770cf149452716dc1f4743ddbee459de | no |

## Export 2026-12-26: papers of the finished Z blocks

Byte copies of the paper files (and the V6 result the main paper cites) from their research branches; placeholders replace internal names where marked. Results cited by these papers that live in strands not yet exported are not part of this commit.

| File | source branch tip | original sha256 | exported sha256 | sanitised |
|---|---|---|---|---|
| docs/PAPER.md | 8e0abaf8 | 56ee6a59803e7cc7562861fdaa179064c6971f1edfc145ae7591730243c9c063 | 56ee6a59803e7cc7562861fdaa179064c6971f1edfc145ae7591730243c9c063 | no |
| docs/DIVISION_OF_LABOUR_PAPER.md | fe0b0656 | 4e4980a70c56c66d7b7df48810f8866d9aed61a8dca50da0cbfde7ed398210fe | 4e4980a70c56c66d7b7df48810f8866d9aed61a8dca50da0cbfde7ed398210fe | no |
| docs/PAPER_Z2_W2N_HARD_SECTION.md | e4517903 | 2b8a17cdbd4cc5a04026970a6a07005f89ec43159d3e31aa871f228695374637 | 2b8a17cdbd4cc5a04026970a6a07005f89ec43159d3e31aa871f228695374637 | no |
| docs/PAPER_Z13_SMALL_SECTION.md | 5996d3e1 | a9630cc198c3db636c25ea5cdc3cad58151afbd23fa53c6cb2c7b60273915299 | a9630cc198c3db636c25ea5cdc3cad58151afbd23fa53c6cb2c7b60273915299 | no |
| docs/PAPER_Z19_SECTION.md | 7a536616 | 0c04f62b2981724d24afee88b697ee69e3e4cd7bbe4f6713317c7ef5d3f57760 | 0c04f62b2981724d24afee88b697ee69e3e4cd7bbe4f6713317c7ef5d3f57760 | no |
| research/hybrid_followup/RESULT_V6.md | 42db2d4c | 8ac6e704cf31bae735fba3efef4b05e08b2b75b69ed5932fa55ea1b3d3eb9c57 | 8ac6e704cf31bae735fba3efef4b05e08b2b75b69ed5932fa55ea1b3d3eb9c57 | no |
| research/hybrid_followup/RESULT_V6.result.json | 42db2d4c | 70c4db639171b9c162b13e030f5f78b65cbe354f867f82e6ff47b1824f18a643 | 70c4db639171b9c162b13e030f5f78b65cbe354f867f82e6ff47b1824f18a643 | no |
| research/hybrid_followup/RESULT_V6.seal_counts.json | 42db2d4c | d181930ee4fdba6610e143c8f66043fc3fe68ad2fc7665b8b067cc6a461b6615 | d181930ee4fdba6610e143c8f66043fc3fe68ad2fc7665b8b067cc6a461b6615 | no |

Cited sources and where they are:
- PAPER §4.14 cites `research/z7r/RESULT_Z7RS.md` and `.json` (commit 3f14847f). They are public on the branch `z7r-direction`.
- PAPER §4.15 cites the V6 pre-registration files `CLAUDE_V6.md`, `AMEND_V6_1.md` and `AMEND_V6_2.md` (hybrid-followup 0bd11389). They are **not** public yet.
  - `CLAUDE_V6.md` contains internal names, so a byte copy is not possible.
  - A sanitised copy can follow in a later export.
- PAPER §4.16 and §6.5 point to the Z19 and Z13-small sections, which are in this commit.
- PAPER §7.1 points to FINETUNING_PAPER §5.47, which is public on `built-for`.

Update 2026-12-26: docs/DIVISION_OF_LABOUR_PAPER.md from clingo-think ffadefef (sha256 9e97d234…). It restores two qualifiers in the §P.4 sentence ("on the development sets", "solved pairs of"); no number changed.
