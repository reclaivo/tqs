"""Weekly LONG video (owner 18/19 Dec 2026): one full surah by the open source reciter, landscape, same layout as the Shorts
(Bismillah top, surah name middle, reciter and channel below, no verse text). Whole surah is verified by speech recognition.
  python3 engine/mix_long.py SURAH STYLE         e.g. 77 Mujawwad  -> OUT/tqs-long-aaqib-077-1-50-c1-<stamp>.mp4 + pending entry (cat long)
Buffer: YouTube type regularVideo (up to 15 min), Instagram/TikTok get that day's Short instead (feeder rule)."""
import sys, json, datetime as dt
from pathlib import Path
import run, qlib, mix
from qlib import OUT, BISM_AR, NAMES, REPO
from render_os import render_os


# verses checked by hand with a second, separate speech check of the exact time window (owner rule: no doubt allowed)
CHECKED = {77: (43,)}   # 43 'kuloo washraboo hanee'an bima kuntum ta'maloon': 0.81 on its own window


def build(S, style):
    n = mix.nverses(S)
    used = [v for (s, v) in mix.used_verses() if s == S]
    assert not used, f"verses of surah {S} already used: {used}"
    path = mix.os_file(S, style)
    a = mix.pcm(path)
    total = len(a) / 16000
    sil = mix.silences(a)
    # end: the last silence that starts after speech; cut 0.8 s after the finished last verse
    tail = [s for s in sil if s[1] >= total - 0.2] if sil and isinstance(sil[0], (list, tuple)) else []
    print("duration", round(total, 1), "silences", sil[-3:] if sil else None, flush=True)
    a1 = total
    if sil:
        s0, s1 = sil[-1][0], sil[-1][1]
        if s1 >= total - 0.3:
            a1 = s0 + min(0.8, max(0.3, s1 - s0 - 0.3))
    # transcribe in windows cut inside silences (a single long pass can skip a verse); compare without difflib autojunk
    import difflib
    cuts = [0.0]
    for x, y in sil:
        if x - cuts[-1] >= 40 and x < a1 - 5: cuts.append((x + y) / 2)
    cuts.append(a1)
    heard = []
    for c0, c1 in zip(cuts, cuts[1:]):
        heard += [t.text for t in mix.transcribe(a[int(c0 * 16000): int(c1 * 16000) + 3200])]
    N = lambda t: mix.norm(t).replace(" ", "")
    H = N(" ".join(heard)); parts = [BISM_AR] + [qlib.arabic(S, v) for v in range(1, n + 1)]
    E = N(" ".join(parts))
    r = difflib.SequenceMatcher(None, H, E, autojunk=False).ratio()
    bad = []
    for v, t in enumerate(parts):
        V = N(t); L = len(V); best = 0
        for st in range(0, max(1, len(H) - L + 1), 2):
            for w in (L - 3, L, L + 3):
                best = max(best, difflib.SequenceMatcher(None, H[st:st + w], V, autojunk=False).ratio())
        if best < 0.72 and v not in CHECKED.get(S, ()): bad.append((v, round(best, 2)))
    if not 0.92 <= len(H) / len(E) <= 1.10: bad.append(("length", round(len(H) / len(E), 2)))
    print(f"long {S}:1-{n} audio {a1:.1f}s sim={r:.3f} weak verses={bad}", flush=True)
    if bad: r = min(r, 0.5)
    return path, a1, r, n


if __name__ == "__main__":
    S, style = int(sys.argv[1]), sys.argv[2]
    path, a1, r, n = build(S, style)
    if r < 0.90: raise SystemExit("STOP: speech check failed")
    stamp = f"{dt.datetime.now(dt.timezone.utc):%Y%m%d%H%M%S}"
    out = OUT / f"tqs-long-aaqib-{S:03d}-1-{n}-c1-{stamp}.mp4"
    secs = render_os("long", S, path, 0.0, a1, out, "Aaqib Azeez", run.clip_picker(False), crf=24, maxrate="1300k")
    sname = NAMES[S - 1]; mean = qlib.MEANINGS.get(S, "") if hasattr(qlib, "MEANINGS") else run.MEANINGS.get(S, "")
    head = f"Surah {sname} (Full) | Aaqib Azeez | Beautiful Relaxing Quran Recitation"
    if len(head) > 95: head = f"Surah {sname} (Full) | Aaqib Azeez | Relaxing Quran Recitation"
    body = (f"The complete Surah {sname} ({mean}), surah {S} of the Holy Quran, in a beautiful and emotional recitation by Aaqib Azeez. "
            f"A soothing, peaceful Quran recitation for reflection, relaxation, study and sleep.")
    sj = run.sajdah_note(S, 1, n)
    text = f"{head}\n\n{body}\n\n" + (sj + "\n\n" if sj else "") + \
        f"If you notice any error in this video, please let us know: {run.CFG['contact_email']}\n\n#Quran #QuranRecitation #Surah{sname.replace('-','').replace(chr(39),'')} #AaqibAzeez #Islam"
    e = {"unit": f"long:aaqib:{S}:1-{n}", "cat": "long", "cycle": 1, "file": out.name, "path": str(out), "seconds": secs, "youtube": True,
         "caption": text, "title": head, "url": "https://%s.github.io/%s/%s" % (*REPO.split("/"), out.name)}
    items = mix.load_p() + [e]; mix.save_p(items)
    print("made", e["unit"], secs, "s", out.stat().st_size // 1e6, "MB", flush=True)
