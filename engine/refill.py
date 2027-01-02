"""Automatic stock refill, open source only (owner 2 Jan 2027: "Automate it").
Runs inside GitHub Actions (refill.yml), no Claude needed. Renders Aaqib Azeez Shorts (os), the 1:30 Wednesday version (os90)
and the weekly long video into bank/queue.json until the targets below are met, then the workflow hosts and commits them.
  python3 engine/refill.py            render what is missing (pending batch in OUT), exit 0 if nothing was missing
  python3 engine/refill.py need       print what is missing and exit 0 (1 if nothing is missing)"""
import json, os, subprocess, sys, time
from pathlib import Path
import mix, run, qlib

TARGET = {"os": 18, "os90": 3, "long": 1}
BUDGET = float(os.environ.get("REFILL_SECONDS", 4.5 * 3600))   # stop starting new renders after this many seconds
MAX_PER_RUN = {"os": 8, "os90": 2, "long": 1}
if os.environ.get("REFILL_TEST"): MAX_PER_RUN = {"os": 0, "os90": 1, "long": 0}   # quick test of the whole chain


def counts():
    q = mix.load_q() + mix.load_p()
    c = {k: 0 for k in TARGET}
    for i in q:
        if i.get("cat") in c: c[i["cat"]] += 1
    return c


def missing():
    c = counts()
    return {k: TARGET[k] - c[k] for k in TARGET if c[k] < TARGET[k]}


def long_candidates():
    used = {s for (s, v) in mix.used_verses()}
    streams = {s for s, _ in mix.STREAMS}
    out = []
    for S in range(2, 115):
        try:
            n = mix.nverses(S)
        except Exception:
            continue
        if S in used or S in streams or n > 60 or n < 15: continue
        out += [(S, "Murattal"), (S, "Mujawwad")]
    return out


def make_long():
    tries = 0
    for S, style in long_candidates():
        try:
            f = mix.os_file(S, style)
        except Exception:
            continue                                   # no such file
        d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)]))
        if not 480 <= d <= 840: continue
        tries += 1
        print("long candidate", S, style, round(d), "s", flush=True)
        r = subprocess.run([sys.executable, str(Path(__file__).parent / "mix_long.py"), str(S), style])
        if r.returncode == 0: return True
        if tries >= 3: break
    return False


def main():
    need = missing()
    print("missing", need, flush=True)
    if len(sys.argv) > 1 and sys.argv[1] == "need":
        sys.exit(0 if need else 1)
    if not need: return
    t0 = time.time(); made = 0
    for cat in ("os90", "os", "long"):
        for _ in range(min(need.get(cat, 0), MAX_PER_RUN[cat])):
            if time.time() - t0 > BUDGET: print("time budget reached"); return
            try:
                ok = make_long() if cat == "long" else bool(mix.make(cat))
            except Exception as e:
                print("could not make", cat, e, flush=True); break
            if not ok: print("nothing more to make for", cat); break
            made += 1
    print("made", made, flush=True)


main()
