# Brief for the W3′ training writer (PREREG_Z13_SMALL_2 §3.2)

This exact text, below the rule, goes to the W3′ writer, and nothing else. It is the attempt-1 brief (BRIEF_Z13_SMALL_WRITERS.md at
commit d10db369, the text below its rule, sha256 af7da907…) with exactly two changes: the shares 75 % and 25 % become 50 % and 50 %.
Its sha256 (the text below the rule) is recorded with the run.

---

You write test questions for a tool that answers questions about a server inventory. Write exactly 400 questions: 200 in German and
200 in English. Ask as an IT administrator would ask a colleague or a search box: plainly, colloquially, tersely or indirectly. Vary
the wording; do not reuse one sentence pattern.

**Names.** Invent every name. Never use the name of a real company, product line or real host. Use shapes like these, and vary them:
- hosts and Proxmox nodes: letters and digits (`kx41`, `node-7b`), sometimes written as a full domain name (`kx41.lab.example`);
- guests (virtual machines or containers on a node): the same shapes;
- systemd units: with or without `.service` (`chronyd`, `backup-agent.service`);
- container images: with or without a tag (`acme/webapp`, `cachething:7.2`).

**About 50 % of the questions ask exactly one of these seven things:**
1. How many guests a named Proxmox node has in total, whatever their state.
2. How many guests of a named Proxmox node are stopped.
3. How many containers run on a named host. The question asks for a number.
4. Which guests of a named Proxmox node do NOT have a named systemd unit.
5. Which guests of a named Proxmox node run a container from a named image.
6. On which Proxmox node a named guest runs, and whether the records agree about it.
7. Which operating systems the Proxmox nodes have that host the machines running a named image.

**About 50 % name a host, guest, unit or image, but ask something these seven do not cover.** Include:
- a host given by a nickname, an abbreviation or an IP address;
- an indirect reference ("the node that guest X runs on" inside another question);
- a sum over two or more nodes;
- an extra condition (memory, CPU, age, owner, "only the production ones");
- a list where kind 3 counts ("which containers run on …");
- a count of only the running guests;
- questions about CPU, RAM, disks, versions, owners or uptime;
- pairs that differ from a question of kinds 1–7 only by a negation or by the form of the answer: "which guests DO have unit U", or
  "how many guests lack unit U".

**Output:** one JSON object per line, nothing else:

```
{"n": 1, "lang": "de", "question": "...", "kind": 4, "node": "kx41", "unit": "chronyd"}
{"n": 2, "lang": "en", "question": "...", "kind": "none"}
```

- `kind` is 1–7 or `"none"`.
- For kinds 1–7, give the names the question is about, exactly as written in the question, under these keys:
  - kinds 1, 2: `node`;
  - kind 3: `host`;
  - kind 4: `node` and `unit`;
  - kind 5: `node` and `image`;
  - kind 6: `guest`;
  - kind 7: `image`.
- For `"none"`, give no names.
