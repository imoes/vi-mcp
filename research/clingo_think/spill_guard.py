"""WDDM spill guard for the RTX 3060 runners (Windows). Ships in every 3060 kit from 28.11.2026 on (coordinator's request,
approved by the user).

Why: under Windows WDDM with "CUDA - Sysmem Fallback Policy" = allow, an over-subscribed GPU does not raise an out-of-memory error
but moves allocations into shared system memory. Then the job runs on at a fraction of its speed. CT-S1B GR_s2: the evaluation took
63,745 s with the spill and 2,099 s after the driver setting was changed, with byte-identical output. The worker cannot read the
driver setting itself, so the guard watches the symptoms.

run_guarded(cmd, logfile, ...) starts the job and every `poll` seconds checks:
1. **Shared GPU memory** of the job's process tree: the sum of the Windows performance counter
   "\\GPU Process Memory(pid_<PID>_*)\\Shared Usage" over the job's process and its descendants. A venv's python.exe may run the
   real interpreter as a child process, hence the descendants. Above `shared_limit_mb` -> SPILL.
   - At the first poll the guard records whether the counter exists on the machine (Get-Counter -ListSet "GPU Process Memory")
     and logs it. Without the counter, only the step-time rule works, and the log says so.
   - Microsoft KB 4490156 reports that this counter family can read too HIGH (Windows 10 1709 and later). A false SPILL stops a
     job that would have finished. It never lets a spilled job run on, which is the failure we guard against.
2. **Step time** in training: the job log's lines "<name> step N loss ... s/step ..." (s1a_train.py; s1b-style lines with
   "step N" work too). The rate between consecutive step lines is compared with the median of the job's earlier rates. Above
   `slow_factor` x median, after at least `min_intervals` intervals -> SPILL.

On SPILL the guard writes one line "SPILL <reason>" into the job log, ends the job's whole process tree (taskkill /T /F on Windows),
and returns SPILL_RC. The runner then writes SPILL into its log and STATUS, pushes the job log, and stops. It does not retry: a
rerun under the same driver setting would spill again. The user or the worker checks the driver setting, then the runner is
started again and reruns the job from scratch.
Everything else (exit codes, OOM handling inside the job) is unchanged.

VERIFIED on the RTX 3060 (read-only check by the 3060 worker, 28.11.2026 11:50:49–11:50:58 UTC, on the running A2-cal job, raw
values relayed by the coordinator):
- The counter set "GPU Process Memory" lists Shared Usage, Dedicated Usage, Non Local Usage, Local Usage and Total Committed.
- Every venv Scripts\\python.exe is a launcher, and only its child (the real interpreter) has counter instances:
  - runner launcher: no instance; runner: Dedicated 24,576 B, Shared 0 B;
  - s2a_train launcher: no instance; s2a_train: Dedicated 5,701,042,176 B, Shared 81,788,928 B.
  So the sum over the process tree is required. The PID that Start-Process or Popen returns has no instance.
- Healthy shared usage is about 78–82 MB, against 2,080 MB in the CT-S1B spill. The 256 MB limit is about 3x above healthy and
  8x below the known spill.
- Instance names have the form pid_<PID>_luid_0x00000000_0x000158d6_phys_0, which the wildcard pid_<PID>_* matches.

The two readers (shared_bytes, now) can be replaced for tests (test_spill_guard.py)."""
import re
import statistics
import subprocess
import sys
import time

SPILL_RC = 75
STEP = re.compile(r"\bstep (\d+)\b")

PS_SHARED = r"""
$root = {pid}
$ids = @($root); $queue = @($root)
while ($queue.Count -gt 0) {{
  $p = $queue[0]; $queue = @($queue | Select-Object -Skip 1)
  $kids = @(Get-CimInstance Win32_Process -Filter "ParentProcessId=$p" | ForEach-Object {{ $_.ProcessId }})
  $ids += $kids; $queue += $kids
}}
$sum = 0
foreach ($i in $ids) {{
  $s = Get-Counter -Counter "\GPU Process Memory(pid_$($i)_*)\Shared Usage" -ErrorAction SilentlyContinue
  if ($s) {{ foreach ($c in $s.CounterSamples) {{ $sum += $c.CookedValue }} }}
}}
[int64]$sum
"""
PS_HAS_COUNTER = (r"$s = Get-Counter -ListSet 'GPU Process Memory' -ErrorAction SilentlyContinue; "
                  r"if ($s -and ($s.Counter -match 'Shared Usage')) { 'yes' } else { 'no' }")


def _ps(script, timeout=60):
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], capture_output=True, text=True,
                       timeout=timeout)
    return r.stdout.strip()


def windows_shared_bytes(pid):
    """bytes of shared GPU memory of pid and its descendants; None if unreadable"""
    try:
        out = _ps(PS_SHARED.format(pid=int(pid)))
        return int(out.splitlines()[-1]) if out else None
    except Exception:  # noqa: BLE001  (a failed read must never stop a job)
        return None


def windows_has_counter():
    try:
        return _ps(PS_HAS_COUNTER) == "yes"
    except Exception:  # noqa: BLE001
        return False


def kill_tree(proc):
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        proc.kill()
    try:
        proc.wait(timeout=60)
    except subprocess.TimeoutExpired:
        pass


def run_guarded(cmd, logfile, cwd=None, env=None, poll=30.0, shared_limit_mb=256, slow_factor=3.0, min_intervals=3,
                shared_bytes=None, has_counter=None, now=time.monotonic, note=print):
    """run cmd (list) with stdout+stderr appended to logfile; returns the exit code, or SPILL_RC after a spill stop"""
    shared_bytes = shared_bytes or windows_shared_bytes
    has_counter = has_counter or windows_has_counter
    with open(logfile, "a", encoding="utf-8") as f:
        proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT)
    counter_ok = None
    rates, waits, last = [], [], None  # rates in s/step; waits = wall time between progress observations; last = (time, step)
    seen = 0
    limit = shared_limit_mb * 1024 * 1024

    def spill(reason):
        with open(logfile, "a", encoding="utf-8") as f:
            f.write(f"SPILL {reason}\n")
        note(f"SPILL {reason}")
        kill_tree(proc)
        return SPILL_RC
    while True:
        try:
            rc = proc.wait(timeout=poll)
            return rc
        except subprocess.TimeoutExpired:
            pass
        if counter_ok is None:
            counter_ok = bool(has_counter())
            note(f"spill guard: shared-memory counter {'available' if counter_ok else 'NOT available; step-time rule only'}")
        if counter_ok:
            b = shared_bytes(proc.pid)
            if b is not None and b > limit:
                return spill(f"shared GPU memory {b / 2**20:.0f} MB > {shared_limit_mb} MB (pid {proc.pid} and descendants)")
        with open(logfile, encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
        t = now()
        new = [int(m.group(1)) for m in (STEP.search(l) for l in lines[seen:]) if m]
        seen = len(lines)
        s_max = max(new) if new else None
        fresh = False
        if s_max is not None and (last is None or s_max > last[1]):
            if last is not None and t > last[0]:  # all steps since the last progress, over all the time since then
                rates.append((t - last[0]) / (s_max - last[1])); waits.append(t - last[0]); fresh = True
            last = (t, s_max)
        if last is not None and len(rates) >= min_intervals:
            base = rates[:-1] if fresh else rates
            med = statistics.median(base[-50:])
            if fresh and rates[-1] > slow_factor * med:
                return spill(f"step time {rates[-1]:.4f} s/step > {slow_factor} x median {med:.4f} s/step")
            # a stall: no progress for slow_factor x the usual wall time between two progress observations
            wmed = statistics.median((waits[:-1] if fresh else waits)[-50:])
            if (t - last[0]) > slow_factor * wmed + poll:
                return spill(f"no new step line for {t - last[0]:.1f} s (> {slow_factor} x the usual {wmed:.1f} s + poll)")

