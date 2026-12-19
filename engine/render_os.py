"""Open-source reciter style (owner 18 Dec 2026): NO verse text and NO subtitles. Screen shows only:
surah name, reciter name, channel name, and Bismillah with its English translation (all static).
Audio is cut ONLY after a finished verse. Same background clips, grade, echo, lead, outro and fades as render.py."""
import os, subprocess, tempfile
from PIL import Image, ImageFilter
import numpy as np
from qlib import FONTS, NAMES, ARABIC_NAMES as _OLD, BISM_AR, BISM_EN, write_ass
from render import GRADE, ECHO, XF, plan_background

AR_ALL = ['سورة الفاتحة', 'سورة البقرة', 'سورة آل عمران', 'سورة النساء', 'سورة المائدة', 'سورة الأنعام', 'سورة الأعراف', 'سورة الأنفال', 'سورة التوبة', 'سورة يونس', 'سورة هود', 'سورة يوسف', 'سورة الرعد', 'سورة إبراهيم', 'سورة الحجر', 'سورة النحل', 'سورة الإسراء', 'سورة الكهف', 'سورة مريم', 'سورة طه', 'سورة الأنبياء', 'سورة الحج', 'سورة المؤمنون', 'سورة النور', 'سورة الفرقان', 'سورة الشعراء', 'سورة النمل', 'سورة القصص', 'سورة العنكبوت', 'سورة الروم', 'سورة لقمان', 'سورة السجدة', 'سورة الأحزاب', 'سورة سبأ', 'سورة فاطر', 'سورة يس', 'سورة الصافات', 'سورة ص', 'سورة الزمر', 'سورة غافر', 'سورة فصلت', 'سورة الشورى', 'سورة الزخرف', 'سورة الدخان', 'سورة الجاثية', 'سورة الأحقاف', 'سورة محمد', 'سورة الفتح', 'سورة الحجرات', 'سورة ق', 'سورة الذاريات', 'سورة الطور', 'سورة النجم', 'سورة القمر', 'سورة الرحمن', 'سورة الواقعة', 'سورة الحديد', 'سورة المجادلة', 'سورة الحشر', 'سورة الممتحنة', 'سورة الصف', 'سورة الجمعة', 'سورة المنافقون', 'سورة التغابن', 'سورة الطلاق', 'سورة التحريم', 'سورة الملك', 'سورة القلم', 'سورة الحاقة', 'سورة المعارج', 'سورة نوح', 'سورة الجن', 'سورة المزمل', 'سورة المدثر', 'سورة القيامة', 'سورة الإنسان', 'سورة المرسلات', 'سورة النبأ', 'سورة النازعات', 'سورة عبس', 'سورة التكوير', 'سورة الانفطار', 'سورة المطففين', 'سورة الانشقاق', 'سورة البروج', 'سورة الطارق', 'سورة الأعلى', 'سورة الغاشية', 'سورة الفجر', 'سورة البلد', 'سورة الشمس', 'سورة الليل', 'سورة الضحى', 'سورة الشرح', 'سورة التين', 'سورة العلق', 'سورة القدر', 'سورة البينة', 'سورة الزلزلة', 'سورة العاديات', 'سورة القارعة', 'سورة التكاثر', 'سورة العصر', 'سورة الهمزة', 'سورة الفيل', 'سورة قريش', 'سورة الماعون', 'سورة الكوثر', 'سورة الكافرون', 'سورة النصر', 'سورة المسد', 'سورة الإخلاص', 'سورة الفلق', 'سورة الناس']
ARABIC_NAMES = {i + 1: n for i, n in enumerate(AR_ALL)}
ARABIC_NAMES.update(_OLD)   # keep the already approved spellings


def render_os(kind, S, audio, a0, a1, out, reciter_name, pick_clip, channel="The Quran Sounds", crf=17, maxrate=None):
    vertical = kind == "short"
    W, H = (1080, 1920) if vertical else (1920, 1080)
    LEAD, OUTRO = 0.6, (1.8 if vertical else 6.0)
    end_audio = LEAD + (a1 - a0); total = end_audio + OUTRO
    cx = W // 2
    # owner 18 Dec 2026: Bismillah (Arabic only, no translation) small at the TOP; surah name slightly big in the MIDDLE
    if vertical: y_bi, y_ar, y_ref, y_re, y_ch = 400, 930, 1040, 1250, 1302
    else:        y_bi, y_ar, y_ref, y_re, y_ch = 170, 480, 600, 800, 852
    ev = [(0, total, "Arabic", BISM_AR, cx, y_bi, 2, 78 if vertical else 80)]
    if S in ARABIC_NAMES: ev.append((0, total, "Arabic", ARABIC_NAMES[S], cx, y_ar, 2, 170 if vertical else 170))
    ev.append((0, total, "Ref", f"SURAH {NAMES[S-1].upper()}", cx, y_ref, 2, 72 if vertical else 66))
    ev.append((0, total, "Brand", reciter_name.upper(), cx, y_re, 8, 38 if vertical else 36))
    if channel: ev.append((0, total, "Brand", channel.upper(), cx, y_ch, 8, 28 if vertical else 26))
    work = tempfile.mkdtemp(); ass = os.path.join(work, "s.ass"); write_ass(ass, (W, H), ev, vertical)
    band = os.path.join(work, "band.png")
    m = np.zeros((H, W), np.float32)
    m[y_bi - 140:y_bi + 90, :] = 0.45
    m[y_ar - 200:y_ch + 90, :] = 0.50
    al = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(110))
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); im.putalpha(al); im.save(band)
    segs = plan_background(total, pick_clip)
    base = ("crop=ih*9/16:ih,scale=1080:1920:flags=lanczos" if vertical
            else "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080")
    FOUT = 1.0 if vertical else 2.5
    audio_f = (f"atrim={a0:.3f}:{a1:.3f},asetpts=PTS-STARTPTS,{ECHO},adelay={int(LEAD * 1000)}:all=1,asetpts=N/SR/TB,apad,"
               f"atrim=0:{total:.3f},afade=out:st={end_audio + 0.3:.3f}:d=1.2")
    inp, fl = [], []
    for i, (s0, s1, path, dur) in enumerate(segs):
        L = s1 - s0 + XF + 0.2; inp += ["-i", path]
        fl.append(f"[{i}:v]trim=0:{L:.3f},setpts=PTS-STARTPTS,{base},{GRADE},setsar=1[v{i}]")
    last = "v0"
    for i in range(1, len(segs)):
        fl.append(f"[{last}][v{i}]xfade=transition=fade:duration={XF}:offset={segs[i][0] - XF / 2:.3f}[x{i}]"); last = f"x{i}"
    n = len(segs)
    fl.append(f"[{n}:v]format=rgba[band]")
    fl.append(f"[{last}]trim=0:{total:.3f}[bg];[bg][band]overlay=0:0,ass={ass}:fontsdir={FONTS},"
              f"fade=out:st={total - FOUT - 0.2:.3f}:d={FOUT},format=yuv420p[v]")
    fl.append(f"[{n+1}:a]{audio_f}[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inp, "-loop", "1", "-i", band, "-i", audio,
                    "-filter_complex", ";".join(fl), "-map", "[v]", "-map", "[a]", "-t", f"{total:.3f}",
                    "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), *(["-maxrate", maxrate, "-bufsize", "2800k"] if maxrate else []), "-r", "30",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)], check=True)
    return round(total, 1)
