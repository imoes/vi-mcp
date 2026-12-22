"""PREREG_CT_EI_DRAFT P9: temperature sampling for the from-scratch CT S1A model (its kit's gpt.py has greedy decoding only,
gpt.py:108). Same batching, padding, KV cache and stop rule as gpt.greedy; the only change is how the next token is chosen:
temperature 0 takes the argmax (the greedy path, token for token), temperature T > 0 draws from softmax(logits / T) with a seeded
torch.Generator. It also returns, per generation, the mean entropy (nats) of the distribution it drew from, the quantity the RLVR
pilot's signal check reported (at most about 0.014 at T = 1 for the CT-S2 GR adapter).
`model` is any object with gpt.GPT's interface: next(parameters()), n_cache(), and model(idx, pos, keymask, caches) -> logits.
sample_k() draws K samples per prompt by repeating each prompt K times in the batch."""
import torch


@torch.no_grad()
def sample(model, prompts, eos, max_new, temperature=1.0, seed=0):
    """-> (generated id lists without eos, budget-hit flags, mean entropy per generation)"""
    B = len(prompts)
    dev = next(model.parameters()).device
    gen = torch.Generator(device=dev)
    gen.manual_seed(seed)
    L = max(len(p) for p in prompts)
    idx = torch.zeros(B, L, dtype=torch.long, device=dev)
    keymask = torch.zeros(B, L + max_new, dtype=torch.bool, device=dev)
    for i, p in enumerate(prompts):
        idx[i, L - len(p):] = torch.tensor(p, device=dev)
        keymask[i, L - len(p):L] = True
    pos = (keymask[:, :L].long().cumsum(1) - 1).clamp(min=0)
    caches = [{} for _ in range(model.n_cache())]
    ent_sum = torch.zeros(B, dtype=torch.float64, device=dev)
    ent_n = torch.zeros(B, dtype=torch.long, device=dev)

    def pick(logits):
        if temperature == 0:
            lp = torch.log_softmax(logits.float(), -1)
            return logits.argmax(-1), -(lp.exp() * lp).sum(-1)
        lp = torch.log_softmax(logits.float() / temperature, -1)
        return torch.multinomial(lp.exp(), 1, generator=gen).squeeze(-1), -(lp.exp() * lp).sum(-1)

    logits = model(idx, pos, keymask, caches)
    nxt, ent = pick(logits[:, -1])
    lastpos = pos[:, -1]
    out = [[] for _ in range(B)]
    done = torch.zeros(B, dtype=torch.bool, device=dev)
    for t in range(max_new):
        live = ~done
        ent_sum += torch.where(live, ent.double(), torch.zeros_like(ent_sum))
        ent_n += live.long()
        for i in range(B):
            if not done[i]:
                if nxt[i].item() == eos:
                    done[i] = True
                else:
                    out[i].append(nxt[i].item())
        if done.all():
            break
        keymask[:, L + t] = True
        lastpos = lastpos + 1
        logits = model(nxt[:, None], lastpos[:, None], keymask, caches)
        nxt, ent = pick(logits[:, -1])
    hit = [len(o) >= max_new for o in out]
    mean_ent = [(ent_sum[i] / ent_n[i]).item() if ent_n[i] else 0.0 for i in range(B)]
    return out, hit, mean_ent


def sample_k(model, prompts, eos, max_new, k=8, temperature=1.0, seed=0, batch=32):
    """K samples per prompt -> list (per prompt) of K tuples (ids, budget_hit, mean_entropy); batches of `batch` rows"""
    rows = [(i, p) for i, p in enumerate(prompts) for _ in range(k)]
    res = [[] for _ in prompts]
    for b in range(0, len(rows), batch):
        chunk = rows[b:b + batch]
        ids, hit, ent = sample(model, [p for _, p in chunk], eos, max_new, temperature, seed=seed * 1_000_003 + b)
        for (i, _), g, h, e in zip(chunk, ids, hit, ent):
            res[i].append((g, h, e))
    return res
