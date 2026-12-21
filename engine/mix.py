"""New reciters (owner 18 Dec 2026): Yasser Al-Dosari (EveryAyah per-verse files) and the open source reciter Aaqib Azeez
(whole-surah files on the 'audio' branch). Builds checked Shorts into bank/queue.json with a category:
  yasser  Shorts under 50 s            os   open source Shorts under 50 s
  os90    open source Short over 90 s (never on YouTube)      mab  Mishary / Abdul Basit (old stock)
Rules: a Short is only ever cut in the silence AFTER a finished verse; every verse is checked by speech recognition
against the Quran text; a verse already used by any reciter is never used again (run.posted_verses).
  mix.py status                      stock per category
  mix.py make CAT [N]                render N videos of a category into the pending batch (then: bank.py publish)
"""
import difflib, json, os, re, subprocess, sys, urllib.request
import numpy as np
import run, qlib
from qlib import ROOT, OUT, STATE, CACHE, NAMES, BISM_AR, REPO
from render_os import render_os

POS = STATE / "os_pos.json"
Q, P = ROOT / "bank" / "queue.json", OUT / "bank_pending.json"
YT_MAX = 60
_asr = None


def norm(s):
    s = re.sub(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640\u06DD\u06DE]", "", s)
    s = s.replace("ٱ", "ا").replace("آ", "ا").replace("أ", "ا").replace("إ", "ا").replace("ى", "ي").replace("ة", "ه")
    return re.sub(r"[^\u0621-\u064A ]", "", s)


def asr():
    global _asr
    if _asr is None:
        from faster_whisper import WhisperModel
        _asr = WhisperModel("small", device="cpu", compute_type="int8")
    return _asr


def pcm(path, ss=0.0, t=None):
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{ss:.3f}"] + (["-t", f"{t:.3f}"] if t else []) + ["-i", str(path), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"]
    return np.frombuffer(subprocess.check_output(cmd), np.float32)


def transcribe(a, words=False):
    segs, _ = asr().transcribe(a, language="ar", word_timestamps=words, beam_size=5, condition_on_previous_text=False)
    return list(segs)


def sim(heard, expected):
    return difflib.SequenceMatcher(None, norm(heard).replace(" ", ""), norm(expected).replace(" ", "")).ratio()


def load_q():
    return json.loads(Q.read_text())["items"] if Q.exists() else []


def load_p():
    return json.loads(P.read_text())["items"] if P.exists() else []


def save_p(items):
    P.parent.mkdir(exist_ok=True)
    P.write_text(json.dumps({"items": items}, indent=1, ensure_ascii=False) + "\n")


def used_verses():
    return run.posted_verses(run.load_log())      # posted + stock + pending, every reciter


def nverses(S):
    return max(v for (s, v) in qlib.AR if s == S)


# ---------------------------------------------------------------- open source reciter
STREAMS = [(78, "Mujawwad"), (76, "Mujawwad"), (19, "Murattal"), (32, "Murattal"), (77, "Mujawwad"), (13, "Murattal"),
           (68, "Mujawwad"), (18, "Mujawwad"), (12, "Murattal"), (71, "Murattal"), (72, "Murattal"), (73, "Murattal"),
           (74, "Murattal"), (79, "Murattal"), (83, "Murattal"), (69, "Murattal"), (70, "Murattal"), (31, "Murattal"),
           (14, "Murattal"), (15, "Murattal"), (20, "Murattal"), (21, "Murattal"), (25, "Murattal"), (57, "Murattal"),
           (58, "Murattal"), (59, "Murattal"), (60, "Murattal"), (61, "Murattal"), (62, "Mujawwad"), (63, "Mujawwad"),
           (64, "Murattal"), (65, "Murattal"), (66, "Murattal")]


def os_file(S, style):
    n = f"{S}_{style}" + ("_v2" if S in (4, 5, 6, 7) else "") + ".mp3"
    p = CACHE / ("os_" + n)
    if not p.exists():
        local = f"/mnt/user-data/uploads/Downloads/qos_small/{n}"
        if os.path.exists(local):
            p.write_bytes(open(local, "rb").read())
        else:
            url = f"https://raw.githubusercontent.com/{REPO}/audio/opensource/{n}"
            urllib.request.urlretrieve(url, p)
    return p


def silences(a, sr=16000, thr=0.02, min_len=0.35):
    """(start, end) seconds of quiet stretches."""
    fr = sr // 100
    rms = np.sqrt(np.convolve(a[: len(a) // fr * fr] ** 2, np.ones(fr) / fr, "valid")[::fr])
    q = rms < thr; out = []; i = 0
    while i < len(q):
        if q[i]:
            j = i
            while j < len(q) and q[j]: j += 1
            if (j - i) / 100 >= min_len: out.append((i / 100, j / 100))
            i = j
        else:
            i += 1
    return out


def pos_state():
    return json.loads(POS.read_text()) if POS.exists() else {}


def os_next_start(S, st):
    """next unused verse of surah S for the open source reciter, and its start time in the file."""
    used = used_verses(); p = st.get(str(S))
    if p is None: p = {"verse": 1, "t": 0.0}
    v = p["verse"]
    if v > nverses(S): return None
    if (S, v) in used: return None            # something else already took this verse: leave this surah alone
    return p


def os_cut(S, style, mode):
    """mode 'os' (40 s to 52 s of audio, owner 21 Dec 2026: longer than 40 s) or 'os90' (92 s to 130 s). Returns dict or None."""
    st = pos_state(); p = os_next_start(S, st)
    if not p: return None
    A, t0 = p["verse"], p["t"]
    path = os_file(S, style); total = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]))
    lo, hi = (40.0, 52.0) if mode == "os" else (92.0, 130.0)
    win = hi + 45
    a = pcm(path, t0, win)
    segs = transcribe(a, words=True)
    words = [(norm(w.word).strip(), w.start, w.end) for s in segs for w in s.words if norm(w.word).strip()]
    exp, nmax = [], min(nverses(S), A + 14)
    if A == 1 and t0 == 0: exp += [(0, norm(w)) for w in BISM_AR.split() if norm(w)]
    for v in range(A, nmax + 1):
        exp += [(v, norm(w)) for w in qlib.arabic(S, v).split() if norm(w)]
    sm = difflib.SequenceMatcher(None, [w for w, _, _ in words], [w for _, w in exp], autojunk=False)
    mp = {}
    for b in sm.get_matching_blocks():
        for k in range(b.size): mp[b.b + k] = b.a + k
    first, last, cov = {}, {}, {}
    for v in range(A, nmax + 1):
        idx = [i for i, (vv, _) in enumerate(exp) if vv == v]
        hit = [mp[i] for i in idx if i in mp]
        cov[v] = len(hit) / len(idx)
        if hit: first[v], last[v] = words[min(hit)][1], words[max(hit)][2]
    sil = silences(a)
    ends = {}                                   # verse -> (cut time, next start) relative to window start
    for v in range(A, nmax + 1):
        if v not in last or cov[v] < 0.5: break
        lo_t = last[v] - 1.0
        hi_t = first.get(v + 1, last[v] + 4.0) + 1.0
        runs = [(s, e) for s, e in sil if e > lo_t and s < hi_t and s >= last[v] - 1.5]
        if not runs: continue
        s, e = max(runs, key=lambda r: r[1] - r[0])
        cut = s + min(0.8, (e - s) - 0.3)
        ends[v] = (cut, max(cut, e - 0.3))
    if nmax == nverses(S) and total - t0 < win - 1:   # last verse of the file
        ends[nmax] = (min(total - t0, last.get(nmax, 0) + 1.2), None)
    best = None
    for v, (cut, nxt) in sorted(ends.items()):
        d = cut
        if v == A and d > hi: break
        if lo <= d <= hi and (mode == "os" and (best is None or d > best[1]) or mode == "os90" and best is None):
            best = (v, d, cut, nxt)
    if not best: return None
    B, d, cut, nxt = best
    return {"S": S, "style": style, "A": A, "B": B, "a0": t0, "a1": t0 + cut, "path": path,
            "next": None if nxt is None else {"verse": B + 1, "t": round(t0 + nxt, 2)},
            "bism": A == 1 and t0 == 0}


def os_make(mode):
    used = used_verses()
    order = list(STREAMS)
    last = [u for u in (i["unit"] for i in load_q() + load_p()) if u.startswith("short:aaqib:")]
    last_S = int(last[-1].split(":")[2]) if last else None
    order.sort(key=lambda s: s[0] == last_S)
    for S, style in order:
        try:
            c = os_cut(S, style, mode)
        except Exception as e:
            print("skip", S, e); continue
        if not c: continue
        # last check: speech recognition of exactly the audio that will be used must match the verses
        a = pcm(c["path"], c["a0"], c["a1"] - c["a0"] + 0.3)
        heard = " ".join(s.text for s in transcribe(a))
        exp = ((BISM_AR + " ") if c["bism"] else "") + " ".join(qlib.arabic(S, v) for v in range(c["A"], c["B"] + 1))
        r = sim(heard, exp)
        print(f"os {S}:{c['A']}-{c['B']} {c['a1']-c['a0']:.1f}s sim={r:.3f}", flush=True)
        if r < 0.90:
            print("  rejected (speech check)"); continue
        return c
    return None


# ---------------------------------------------------------------- Yasser
def yasser_range(maxsec=46.0):
    used = used_verses(); S = 2; v = 20
    while v <= nverses(S) and (S, v) in used: v += 1
    return S, v


def yasser_make():
    S, A = yasser_range(); D = CACHE / "yasser"; D.mkdir(exist_ok=True); used = used_verses()
    GAP = 0.35; parts, ts, t, B = [], [], 0.0, A
    for v in range(A, nverses(S) + 1):
        if (S, v) in used: break
        f = D / f"{S:03d}{v:03d}.mp3"
        if not f.exists():
            urllib.request.urlretrieve(f"https://everyayah.com/data/Yasser_Ad-Dussary_128kbps/{S:03d}{v:03d}.mp3", f)
        d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]))
        if parts and t + GAP + d > 47.0: break
        if not parts and d > 56.0: raise RuntimeError(f"{S}:{v} alone is {d:.0f}s")
        heard = " ".join(s.text for s in transcribe(pcm(f)))
        r = sim(heard, qlib.arabic(S, v)); print(f"yasser {S}:{v} sim={r:.2f} {d:.1f}s", flush=True)
        if r < 0.90: raise RuntimeError(f"verse {S}:{v} does not match the Quran text ({r:.2f})")
        ts.append({"verse_key": f"{S}:{v}", "timestamp_from": int(t * 1000), "timestamp_to": int((t + d) * 1000)})
        parts.append(f); t += d + GAP; B = v
    sil = D / "sil.mp3"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", str(GAP), "-q:a", "9", str(sil)], check=True)
    lst = D / f"l_{S}_{A}_{B}.txt"
    lst.write_text("".join(f"file '{p}'\n" + (f"file '{sil}'\n" if i < len(parts) - 1 else "") for i, p in enumerate(parts)))
    aud = D / f"y_{S}_{A}_{B}.mp3"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-ar", "44100", "-ac", "1", "-b:a", "128k", str(aud)], check=True)
    tj = D / f"y_{S}_{A}_{B}.json"; tj.write_text(json.dumps({"audio_file": {"timestamps": ts}}))
    return S, A, B, aud, tj


# ---------------------------------------------------------------- build
def secs(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]))


def entry(unit, cat, out, S, A, B, rk, youtube):
    import datetime as dt
    s = secs(out)
    cap = run.caption("short", rk, S, A, B)
    e = {"unit": unit, "cat": cat, "cycle": 1, "file": Path(out).name, "path": str(out), "seconds": round(s, 1), "youtube": youtube,
         "caption": cap, "title": cap.split("\n")[0]}
    e["url"] = "https://%s.github.io/%s/%s" % (*REPO.split("/"), e["file"])
    return e


from pathlib import Path


def make(cat):
    import datetime as dt
    stamp = f"{dt.datetime.now(dt.timezone.utc):%Y%m%d%H%M%S}"
    if cat == "yasser":
        S, A, B, aud, tj = yasser_make()
        out = OUT / f"tqs-short-yasser-{S:03d}-{A}-{B}-c1-{stamp}.mp4"
        run_ = __import__("render").render("short", S, A, B, tj, aud, out, "Yasser Al-Dosari", run.clip_picker(True))
        e = entry(f"short:yasser:{S}:{A}-{B}", "yasser", out, S, A, B, "yasser", True)
    else:
        c = os_make(cat)
        if not c: raise RuntimeError(f"no open source unit available for {cat}")
        S, A, B = c["S"], c["A"], c["B"]
        out = OUT / f"tqs-short-aaqib-{S:03d}-{A}-{B}-c1-{stamp}.mp4"
        render_os("short", S, c["path"], c["a0"], c["a1"], out, "Aaqib Azeez", run.clip_picker(True))
        e = entry(f"short:aaqib:{S}:{A}-{B}", cat, out, S, A, B, "aaqib", cat == "os" and secs(out) <= YT_MAX)
        st = pos_state()
        if c["next"]: st[str(S)] = c["next"]
        else: st[str(S)] = {"verse": nverses(S) + 1, "t": 0}
        POS.write_text(json.dumps(st, indent=1))
    items = load_p() + [e]; save_p(items)
    print("made", e["unit"], e["seconds"], "s youtube", e["youtube"], flush=True)
    return e


def status():
    from collections import Counter
    print(Counter(i.get("cat", "mab") for i in load_q()), "pending", Counter(i.get("cat") for i in load_p()))


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "status": status()
    elif c == "make":
        for _ in range(int(sys.argv[3]) if len(sys.argv) > 3 else 1): make(sys.argv[2])
