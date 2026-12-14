# Run record — qread3 stage 2: texts, audit and call files

Prereg: `docs/PREREG_qread3_stage2.md`, FROZEN 2026-12-10T18:44Z (commit dcbceff7, sha256 55548667…). This record is written after the
texts, the audit and the call files exist and **before the first reader call** (prereg, "Run order", steps 1–7). All times are UTC from
`date -u` or from the program logs.

## Steps and outcome

| Step | When | Outcome |
|---|---|---|
| 1. `make_worlds_s2.py` | 18:47:33Z | reproduced the pinned files: worlds fa133b54…, texts_T cb5275d1…, prompts 9a319a79… |
| 2. W writes (`write_w_s2.py`, 4 calls at a time) | 18:47:39Z – 19:05:32Z, exit 0 | 240 of 240 worlds passed the code check; `failed_W` empty |
| 3. K writes (8 Claude subagents, 30 worlds each) | about 18:48Z – 18:55Z | 240 of 240 passed the code check at the first attempt; `failed_K` empty, no retry |
| 4. Audit (8 Claude subagents, 60 texts each) | about 19:06Z – 19:09Z | 480 decided, 0 unreadable, 0 retries: K 240 pass; W 239 pass, 1 fail |
| 5. `make_calls_s2.py` | 19:09:54Z | calls_qwen4 724 lines (4 pilot + 240 W + 240 T + 240 K), calls_small 484 lines (4 pilot + 240 W + 240 T) |

**Exclusions.** One W world fails the audit: `s2:L20:14`. Sentence 2, "For s2, x supplies evidence from fam_c, while v supplies evidence from
fam_b.", is meant to state `line(s2, pos, fam_c, x); line(s2, pos, fam_b, v)` and does not say that the evidence is *for* s2. The
audit's reason, quoted: "the polarity is missing — the sentence does not say that the evidence of x (fam_c) and v (fam_b) is for s2". I
read the sentence and agree. The world is read anyway and reported apart (prereg). Excluded per writer and rung: W L20 1 of 80 (1.25 %),
all others 0 of 80. No writer–rung cell is near the 20 % bar for "not measurable".

## Who wrote and who checked

- **W:** OpenAI `gpt-6.1-sol` through `codex-cli 0.169.0`, the exact command of the prereg
  (`codex exec --ignore-user-config --ignore-rules --ephemeral --skip-git-repo-check -s read-only -m gpt-6.1-sol --json -C <empty dir> -o <file> -`),
  each call in its own new empty directory; the event files of every call are kept.
- **K and the audit:** Claude subagents (agent type general-purpose) on the model of this session, **Claude Opus 5.5
  (`claude-opus-5-5`)**. No Fable model was used (coordinator condition). Each subagent had its own empty directory, read only its
  `batch.jsonl`, wrote only `replies/<n>.txt`, and ran no scripts.
- **The audit was blind to the writer.** The batches from `texts_s2.py audit-batches` carry keys like `W|s1:L10:3`; the subagents got
  only the prompts (`assemble_replies_s2.py hand`), so an auditor could not see whether a text came from W or K. The keys stayed with me
  and the replies were mapped back by line number (`assemble_replies_s2.py key`). The prereg did not require this; it is an addition, not
  a change of any rule.
- The K audit is still a self-review by the same model family (prereg, "What stage 2 cannot show").

## Deviations from the draft (recorded as the coordinator asked)

1. **W's model.** The draft named `gpt-5.5`. The CLI refused it with the message: "The 'gpt-5.5' model is not supported when using Codex
   with a ChatGPT account." W uses `gpt-6.1-sol`, the model of the user's own Codex configuration. This was settled before the freeze and
   is in the frozen prereg; it is recorded here because the coordinator asked for it in the run record.
2. **New helper, not in the frozen hash list:** `research/philosophy/qread3s2/assemble_replies_s2.py`. It does two mechanical things:
   it hands a batch to a subagent without ids or keys, and it maps reply files back to their ids by line number. It reports every line
   without a reply; none was missing (K 240 of 240, audit 480 of 480). Check: re-assembling the K replies with the final version gave
   the same file (sha256 8433cd90… both times).
3. **A wrong call that changed nothing.** I first ran `texts_s2.py audit-read` with the texts directory instead of the batch directory.
   It found no batches and wrote an empty `audit.jsonl` and `audit_retry.txt` (0 bytes each) into `texts/`. I deleted both and reran it
   with the batch directory. No verdict was read twice and none was lost.

## sha256 of every file (data directory `qread3s2/`, outside the repository)

```
fa133b54483c59b52f5aa7d03ef1ad39a97da36a23ac32435f7b453e9c6dd3b2  texts/worlds.jsonl
cb5275d12cc0bfc31a44e27d0e25460c2dafb71c989c863d997cc6df777c0284  texts/texts_T.jsonl
9a319a79fe5d7e869ff4e57b7e14da66e2ae0be2922a29874bd2013614a9835f  texts/prompts.jsonl
00bd38aa53c6a39fc94e47d3ecafcce3125ef0520bdde3b32eea48ab11d0345f  texts/replies_W.jsonl
060632db1cf6592b0d1a53668b36ae6baba326c976d827ec445406b609cfb939  texts/texts_W.jsonl
9a6131f64f9bc3bd4360b5f2dea0f1e459196e24bc1e5c5a000e114226485ea9  texts/texts_K.jsonl
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  texts/failed_K.jsonl
8433cd90fc572a9582d90679cf48f9de737e44a9680b6270c46a1bda7f419645  k_replies_1.jsonl
62aba2b0f6f1c028c6b5e27cf9798a4523ece2032c0f740cbd7579a318c53bd2  k_batches/k_batch_0.jsonl
c76697f4e86df0546eac1fa853cae8cf945ef26dad597e513ca7db8f0be58abf  k_batches/k_batch_1.jsonl
56aff3a7a071443cb299a03a58e90cd0c6fc04f9118e96fa4a7aff94d10a01bc  k_batches/k_batch_2.jsonl
3a7124ae8b525fe913db85ceb08f41ae19fb82f2fb34c5a1d3a2b68d13276e52  k_batches/k_batch_3.jsonl
4dc17436a4d06244f822b30a9e3376b1fa92e7d785566f6d4cec682602edc574  k_batches/k_batch_4.jsonl
d5ee24c832c7f8f7d641b5cc61c7a68d37c748aed0f8b5534c44dd51bc7179e0  k_batches/k_batch_5.jsonl
37bfbf4f7a8dfb2139ebe4f97ab35bc982feeb4965982932b8de1c5570d61025  k_batches/k_batch_6.jsonl
729671c097c771ce3832097250643c24427873db018c5a6168fb844b9c675129  k_batches/k_batch_7.jsonl
4d7e3741d01fc662a42b13b0ed90879feb107a708d99d0b25b3c5681657c419d  audit_batches/audit_batch_0.jsonl
4116464aa134f33d794e56b058e0b4f1e19149863df0f3d7f8d3016569f318b6  audit_batches/audit_batch_1.jsonl
ea41b83add50ce05db5841ff7c8a7e8596504cc57fb8f4daa3182159d439ea08  audit_batches/audit_batch_2.jsonl
0512ac8a080e76d7858b5261aa14ea19ded99ae2068a3b622cb72dc48bd762a0  audit_batches/audit_batch_3.jsonl
dcb64a2fc222e5cb30a5bfb90be8ecf0c868ecbc89ffef2a5e8d72a84fafc97b  audit_batches/audit_batch_4.jsonl
6ec88bdbffd501dc0e09c90d7e8e2edb770997a72b06a15b76194e4e2338aaaa  audit_batches/audit_batch_5.jsonl
09d473963c27d2796af03f3443426f4232db953b7fc6e9a3ca5bf61cb4ae1317  audit_batches/audit_batch_6.jsonl
76890eaf51fbde45d888aea17d4c91c24e896a1913aff36deb89ab6cbb0dc316  audit_batches/audit_batch_7.jsonl
09f777aac6632f8fd14a8391ef10e51d7ce1cfb2be96c62ff7383e57eb713262  audit_replies_1.jsonl
10e352c6acf2da34f7429aefe44be49b74cd2a43376ca53dffc1b16551463c33  audit_batches/audit.jsonl
1c15d4ae895356e4b56b9b010efae62b2c5561298807e64120147de1e84f0de8  calls/calls_qwen4.jsonl
765b2c8177484501ce046f7df5659604d0c253844265d58e54bd2256dd33c0eb  calls/calls_small.jsonl
8430d318c90313d9cbc64450f5472384e5c9681ed3c6bb4345df042cd7c4a643  stage-1 calls (input of make_calls, pinned)
```

## D4 preparation (no reader call yet)

- The two GGUF files were downloaded at the pinned revisions and match their pinned sha256 (061b54da…, 8c2f07f2…), 19:07:45Z.
- Server image: `ghcr.io/ggml-org/llama.cpp:server-cuda-b12973`, image id sha256 aeea46f3…, `llama-server --version`: build 12973, commit
  59b716523. Qwen4 runs build 12977 (commit 1579b0254), for which no CUDA image is published. The GitHub compare b12973…b12977 lists four
  commits: a Hexagon-backend change (CONV_2D/3D, files under `ggml/src/ggml-hexagon/`), a ggml sync and two version bumps. None touches the
  CUDA backend, the sampler or the grammar, so the small readers run the same code path as Qwen4 except for the backend.
- Build, model id and slot count are read from the running server and pinned in the run command before the first call (prereg).

## D4 runs (added after the runs, 2026-12-10)

Before the first container: the GPU host ran no other model container (`docker ps`: two non-GPU service containers), and the GPU showed
1 MiB in use at 0 % (19:11:18Z). Each reader ran in its own container from the image above, with all layers on the GPU, `--jinja`, and
6144 tokens of context per slot. The pins were read from `/props` and `/v1/models` and passed to `run_s2.py`, which checks them at the
start and end of every block.

| Reader | Server | Pins read | Pilot | Main (W, then T) | Outcome |
|---|---|---|---|---|---|
| Qwen3-1.7B Q8_0 | `-c 24576 -np 4` | b12973-59b716523, `qwen3-1.7b-q8_0`, 4 slots | 4/4, 19:11:46Z | 19:12Z – 19:29:45Z | 480 of 480 answered, exit 0 |
| Qwen3-4B Q8_0 | `-c 12288 -np 2` (4 slots would not fit in 8 GB beside the weights) | b12973-59b716523, `qwen3-4b-q8_0`, 2 slots | 4/4, 19:30:26Z | 19:30Z – 20:04:18Z | 480 of 480 answered, exit 0 |

Neither container's log has an error or out-of-memory line, only prompt-cache warnings. Both containers were stopped and removed. The
GPU was free again at 20:04:27Z and was handed back to the coordinator. The slot count only sets how many requests the server could
take at once; `run_s2.py` sends one request at a time.

```
a2567d4123bef0fb681dbcc4e3a22d3831d9b27fd30125004784b20c1cf766c9  d4_1p7b/pilot.1.jsonl
84673b25f8f6b3701cb4e13a4c4fa47a025a2670882ddcac40ea27186f2154bc  d4_1p7b/W.1.jsonl
1a1b054c524ae5cc04ab9a8070e0526439beb5531a9746360006a0408f528d0e  d4_1p7b/T.1.jsonl
5d71a2a7fb40b9551f0e36b2f9f2c49060d57e637806846247b486826a2a2f73  d4_4b/pilot.1.jsonl
77357b2b212987cc53f991d2867138ae6f6b8819f64ef966b9e685fae72e20e8  d4_4b/W.1.jsonl
88e0bdc505636b3ae50626eeb2d98ef4b1d1a6c0f09dc51850da2bc3c4d6379c  d4_4b/T.1.jsonl
```

D4 is not scored yet. `score_s2.py` scores it together with the Qwen4 run after Friday's window.
