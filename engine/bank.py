"""Stock of checked videos (bank/queue.json), so posting goes on when no rendering is possible.
  bank.py status            stock size, days covered, unused verses left per reciter
  bank.py render N          render N new videos into the pending batch + contact sheet (LOOK at it)
  bank.py drop UNIT REASON  remove a doubtful video from the pending batch
  bank.py publish           host the checked pending batch and add it to the stock (then commit + push)
"""
import json, subprocess, sys
from collections import Counter
import run
from qlib import ROOT, OUT, REPO

Q, P = ROOT / "bank" / "queue.json", OUT / "bank_pending.json"


def load(p):
    return json.loads(p.read_text())["items"] if p.exists() else []


def save(p, items):
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps({"items": items}, indent=1, ensure_ascii=False) + "\n")


def render(n):
    items, bad, new = load(P), set(), []
    while len(new) < n:
        unit = None
        try:
            unit, cyc = run.next_unit("short", skip=bad, mode=30)
            it = run.make("short", unit, cyc)
        except Exception as e:
            run.failed(unit or "bank-render", str(e))
            if unit is None or len(bad) > 5:
                break
            bad.add(unit); continue
        secs = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", it["file"]]).decode())
        entry = {"unit": unit, "cycle": cyc, "file": it["file"].rsplit("/", 1)[1], "path": it["file"], "seconds": round(secs, 1),
                 "youtube": secs <= run.CFG.get("youtube_max_seconds", 40), "caption": it["caption"],
                 "title": it["caption"].split("\n")[0]}
        entry["url"] = "https://%s.github.io/%s/%s" % (*REPO.split("/"), entry["file"])
        items.append(entry); new.append(entry); save(P, items)
    (OUT / "plan.json").write_text(json.dumps({"items": [{"unit": i["unit"], "file": i["path"]} for i in new]}))
    if new:
        run.sheet()
    print("rendered", len(new), "pending", len(items))


def publish():
    items = load(P)
    if not items:
        return print("nothing pending")
    stock = load(Q) + [{k: v for k, v in i.items() if k != "path"} for i in items]
    save(Q, stock)                                   # before hosting, so the old stock files are kept
    run.publish_batch([i["path"] for i in items])
    P.unlink(); print("stock now", len(stock))


def status():
    stock = load(Q)
    used = run.posted_verses(run.load_log())
    left = Counter(u.split(":")[1] for u in run.short_sequence(30) if not run.unit_verses(u) & used)
    print(json.dumps({"stock": len(stock), "days_of_stock": len(stock) / 2, "unused_units_after_stock": left}, indent=1))


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "render": render(int(sys.argv[2]))
    elif c == "publish": publish()
    elif c == "status": status()
    elif c == "drop":
        save(P, [i for i in load(P) if i["unit"] != sys.argv[2]]); run.failed(sys.argv[2], " ".join(sys.argv[3:]))
