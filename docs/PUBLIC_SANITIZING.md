# Public sanitizing of the research branch (25.11.2026, 05.12.2026)

This branch is public. Before the push of 25.11.2026 the research history (175 local commits) was squashed into one commit, and
internal names were replaced by placeholders: the user name and session names (`<user>`, `session-NN`), scratchpad paths
(`<scratchpad>`, `<scratchpad-path>`), the admin account (`<admin>`), GPU hosts (`gpu-host-N`), VM host names (`vmhostNNNN`) and the
workstation's short name (`workstation`). Public data (2Wiki answers such as "Marvin Miller") was left unchanged.

The files below differ from the versions that frozen hash lists (prereg `.sha256` files, RAW lists) name. The original bytes and the full
commit history are kept locally (branch `sr-full-history-2511`, not pushed); a check against a frozen hash uses that copy.

| file | sha256 original (local) | sha256 public |
|---|---|---|
| `docs/GOALS.md` | 8fb44cb27652bc42… | 249156ef5aaa326a… |
| `docs/PLAN_R2.md` | 7bc96aac2ee8d358… | aa44f99268425b2e… |
| `docs/PREREG_G8d1.md` | f19c4382cb323c48… | 1919c3692003fb5d… |
| `docs/SYMBOLIC_REGRESSION.md` | 2788d1f59e31ea68… | 0c5252de0181eb9c… |
| `research/philosophy/kit35/build_kit35.py` | 1356a1833742c0e2… | bd5057b3128efaff… |
| `research/philosophy/kit35/rule_prose.py` | c1cd0a755f9be3e8… | 68408f8929494411… |
| `research/symbolic_regression/a2/PROTOCOL_A2_amendment1.md` | d4acbe6ef0588fe4… | 6279b925349a4bdd… |
| `research/symbolic_regression/g8d/d1_collect.json` | a7f9b618e63fce49… | b4d9e0dffb7e8c45… |
| `research/symbolic_regression/g8d/d1_collect_final.json` | 7ab270be8f79b37c… | 258815043b39cf01… |
| `research/symbolic_regression/q1/results_levers_fresh.json` | 52582e4585e66f49… | b8cbf7d81d539b18… |
| `research/symbolic_regression/q1/stated_recall_dev400.json` | 42c37f719ec5d534… | 54607f9a3b9a871f… |
| `research/z6/z6_hop.py` | 3526d8b2189535e8… | f125094a125164dd… |

## Update of 05.12.2026 (research 26.11.–05.12.2026)

The 163 local commits since the push of 25.11.2026 were squashed into one commit on top of the previous public commit (e3c03fb).
The same placeholders as above were used, with the same numbering: `gpu-host-2` and `gpu-host-3` for the two GPU hosts,
`vmhost0001` and `vmhost0002` as before. New in this update: `vmhost0003` (an Ansible control node) and `vmhost0004` (a managed
host named in the Z14 rollout check); one session name derived from a host name became `session-NN` like the other session
names. Public data (author names in references, benchmark answers) was left unchanged.

The original bytes and the full commit history are kept locally (branch `sr-full-history-0512`, not pushed). The table lists every
file of this update whose bytes were changed by sanitizing, with full sha256 values. Ten of the 13 rows repeat files of the table
above: their public bytes are identical to the 25.11 version, so they do not appear in this update's diff.

| file | sha256 original (local) | sha256 public | in this update's diff |
|---|---|---|---|
| `docs/GOALS.md` | 9b47452a6a0d503a76440ab3635ddb4513607737a4c12a36179f6d34f564cb1e | 75021b7ffadb374eeb0a58b8463594687733c8392ba012d0c58d7b09eb7fd5d2 | yes |
| `docs/PLAN_R2.md` | 7bc96aac2ee8d358cea2359329fdf77fd55e084ea63aaed3e2be2376e471abd9 | aa44f99268425b2e8d812799f019914c720e1186770968495a973ebb9f723973 | no (identical to 25.11) |
| `docs/PREREG_G8d1.md` | f19c4382cb323c48b4e4b1ae6d0783ca85b4c091ac1d3cc1afaff67795db0ecb | 1919c3692003fb5d0a8d959e0993a18f6aaff7769f0e2b64c30a62eecfdb2c8c | no (identical to 25.11) |
| `docs/SYMBOLIC_REGRESSION.md` | 3b0cd26c05d0a8822e3c308fd2d89a1dda0f5e9b82571ddd67c83657b86491a4 | 7d5e0b663abae6448476cb3312df400b1e3f71340924092efccdea60508900f1 | yes |
| `docs/UEBERBLICK.de.md` | 81f24528dcb22beebbcee55323c6a715f3a30b68dbdf48a6783f9e95bdc563a4 | 2f9db8b7f5e4cd4820c05314afdac801640110c6ce09805bdd8650d32f4b134f | yes |
| `research/philosophy/kit35/build_kit35.py` | 1356a1833742c0e2df04cbe89c5f944f0062c6492a0b10d704810e35934eeaf0 | bd5057b3128efaff7b6f2477697ca85006ef17c404aa66f7a04b2a3e2c999abb | no (identical to 25.11) |
| `research/philosophy/kit35/rule_prose.py` | c1cd0a755f9be3e875e796271a4054569d9bba43b627ef3fb1a03d3bd2d86f52 | 68408f8929494411629f340d66048f1ef56920b4e5a72ecb1c98f45ff5aa1bf6 | no (identical to 25.11) |
| `research/symbolic_regression/a2/PROTOCOL_A2_amendment1.md` | d4acbe6ef0588fe4b1e4abbb11ba973d1d27a92c2731148a5e51a9e8ac66a60e | 6279b925349a4bdd6664ae3a33bc9a01fdbeca5a8b9fb2520eccad8214460204 | no (identical to 25.11) |
| `research/symbolic_regression/g8d/d1_collect.json` | a7f9b618e63fce49a0c31f44bc2f261ca0e9ca600db3b4e19eff8161a328cd71 | b4d9e0dffb7e8c45f36261346deae6fcc14f84ec08304e500f6a3154d6f4978c | no (identical to 25.11) |
| `research/symbolic_regression/g8d/d1_collect_final.json` | 7ab270be8f79b37ce7918b7fe0756f6cbca744c62736a22eff0587758fd041c1 | 258815043b39cf010d28e4cc2d58344ebb6240b6a661506f05eb634a1c9d8d90 | no (identical to 25.11) |
| `research/symbolic_regression/q1/results_levers_fresh.json` | 52582e4585e66f49f7a69acbec6db7c72cce9aaf8807180bb084516e10fa1f0b | b8cbf7d81d539b1833aabc48cb01597d62d6335e4a76022667e8086cce952e48 | no (identical to 25.11) |
| `research/symbolic_regression/q1/stated_recall_dev400.json` | 42c37f719ec5d5347e67c57c1bf229edd415f376eb05258e90d207eb0c5384c6 | 54607f9a3b9a871f71ec6b8b96de1b6c86180b16a49e6eb00ccde3f66bd7b480 | no (identical to 25.11) |
| `research/z6/z6_hop.py` | 3526d8b2189535e8f624f4db6b76c2b218b4634a3ea0c2cc76c4511ba39f99f2 | f125094a125164ddbe1764838ebcd6a5f479aff3f2cd68b370d895413185c7c3 | no (identical to 25.11) |

## Update of 12.12.2026 (research 05.12.–12.12.2026)

Two local branches go into this update as one commit: the research branch (qread2, qread3 stages 1 and 2, kit41, kit42, hera stage 1,
the division-of-labour paper with Z1's levers, goals and overview) and the Z1 lever branch (research/symbolic_regression/q1/z1 and its
entries in docs/SYMBOLIC_REGRESSION.md). The original bytes and full histories are kept locally, not pushed. The leak scan of all added
lines found internal names only in the two files below; every other file is byte-identical to its local original.

| file | sha256 original (local) | sha256 public | in this update's diff |
|---|---|---|---|
| `docs/GOALS.md` | 3814ba91d90987123516482ed7cfdb4a98f6b554017b578e42670a678beeb3c1 | c8c606111f48021316d88dff349aa257739256856d96ccafb27faecaed635f58 | yes |
| `docs/UEBERBLICK.de.md` | 76d4dbd80b7f1bad100f005ec4c830995bd3d2fd0cc36c628f50786709dee89b | 48138a2fc1f5ef8586ce233793370d750755b22d72a4b11a25375a6fed636c31 | yes |

## Update of 13.12.2026 (research 12.12.–13.12.2026)

This update brings qread3 stage 3 (prereg, amendment 1, text record, code, results), the overview, the division-of-labour paper's §2.16
(the Z2 W2N window test) and the Z2 window result `docs/RESULT_Z2_W2N_WINDOW.md`. The Z2 W2N prereg, its amendments and the window code
live on a local branch that is not public; the result document names their commits. The leak scan of all added lines was clean. Every
file is byte-identical to its local original except the overview, whose earlier public bytes were already sanitized; only this update's
lines were applied to it.

| file | sha256 original (local) | sha256 public | in this update's diff |
|---|---|---|---|
| `docs/UEBERBLICK.de.md` | aae517b97c7d90719446b82cc54d27a16f8c10854e964c1603ad4895e16b0dff | 1c2f172ef4b73a7ca85a606fdd6560e4ca5bcaf5d7ed1e2e39bf61683468518e | yes |

## Update of 16.12.2026 (Z19 Phase 0)

The local branch `z19-prereg` (10 commits, 9afdefe8..eaae540a) goes into this update as one commit. The original bytes and the full
history are kept locally, not pushed. The leak scan of all added lines found one internal name, the workstation's short name, twice in
one file; it was replaced by the placeholder `workstation` as before. Every other file is byte-identical to its local original. The
freeze marker `docs/PREREG_Z19.FROZEN` names the original sha256; a check against it uses the local copy.

| file | sha256 original (local) | sha256 public |
|---|---|---|
| `docs/PREREG_Z19_DRAFT.md` | 03d3f02469a12bd1819038478be525db2354b4f6fa37a6d3f73f8221a9f7ea01 | f33bbf87c3e7b76d0468a2f7a7fea425f8296ab70a0cdaf4708315f9abc71e6d |
