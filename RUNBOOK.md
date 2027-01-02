# The Quran Sounds: scheduled run (Buffer). START_HERE.md holds the owner's rules and wins over this file.

Runs: Saturday afternoon (main, 15:41 UK) and Sunday (backup, 11:29 UK; if something is missing it does the whole main job again). Posting: Buffer connector **BufferTQS** only (never any other Buffer or Zapier
connector: those belong to other channels). Organization 6b1c8e77eea4e7ad834031d5, account tqs@reclaivo.com.
Channel ids are in config.json under "buffer".

## How it stays full (12 Dec 2026)
- **Buffer queue**: 10 per channel (5 days).
- **Stock**: bank/queue.json, checked videos hosted on GitHub Pages. Target 30 (15 days).
- **Feeder**: .github/workflows/feeder.yml runs 3 times a day, no AI, and moves stock into Buffer. It only works once
  the owner has added the repo secret BUFFER_API_KEY. Never ask him to paste that key in chat.
- **Claude main run** (Saturday afternoon, weekly): feed if needed, then refill the stock (step 4).
- **Claude backup run** (Sunday): cheap check first (BufferTQS: posts scheduled at least 5 days ahead, no error posts, stock at least 14).
  If anything is missing: do the whole main job again (including rendering).

## OPEN SOURCE ONLY (owner 2 Jan 2027, overrides every older plan line below)
Instagram showed "not eligible for recommendations" (unoriginal content, rolling 30 days) because of Mishary, Abdul Basit and Yasser videos.
The owner ordered: only the copyright free reciter Aaqib Azeez. NEVER render, schedule or post Mishary, Abdul Basit or Yasser again (categories mab, yasser).
Old licensed stock sits in bank/removed_licensed.json (never used). week_pattern is `os` every day except Wednesday `os90`. Feeder picks only os/os90.
Any older text below about Yasser, Mishary, Abdul Basit, `bank.py render` for them, or "alerts for missing Yasser/mab" is void.
Refill = open source only: `python3 engine/mix.py make os N`, `make os90 N`, and `mix_long.py` for the weekly long video, then `bank.py publish`, push.

## Weekly plan (owner 18 Dec 2026), config.json `week_pattern` (Mon=0), category on every stock item (`cat`)
- Mon open source (`os`), Tue Yasser (`yasser`), Wed open source over 1:30 (`os90`, NEVER on YouTube, Instagram and TikTok only),
  Thu Mishary / Abdul Basit (`mab`, alternate, Abdul Basit as little as possible), Fri `os`, Sat `yasser`, Sun `os`.
- YOUTUBE (owner 31 Dec 2026, replaces the old long-video-day rule): Buffer Free refuses new YouTube posts, so YouTube is NOT scheduled
  in Buffer any more (config `youtube_via_buffer` false). Buffer = Instagram and TikTok only. YouTube gets its Short EVERY day at 13:00 UTC
  except Wednesday (os90), Sunday included, and the weekly long video is a SEPARATE YouTube post once a week (Sunday, a different time, e.g. 17:00 UTC).
  Split: Metricool connector **MetricoolTQS** (Free, 20 posts a month, blogId 9461770, tqs@reclaivo.com; createScheduledPost with info providers
  youtube, youtubeData type short or video, publicationDate Europe/London) takes the first days, the Zapier connector **ZapierTQS** (YouTube app,
  action upload_video with Publish At; about 2 tasks at most per post, never trial and error, stop after one failure) takes the rest.
  OWNER LEFT THE SPLIT TO CLAUDE (31 Dec 2026). Decision: ALL daily YouTube Shorts go to Metricool (cap 20 a month; count with getScheduledPosts), the weekly
  long video goes to Zapier, and any Short beyond Metricool's 20 that month goes to Zapier. Zapier upload_video cannot schedule (Publish At needs a YouTube
  Partner channel and forces private), so a Zapier post needs a hosted Zapier workflow that waits until the slot and then uploads (ZapierTQS, skill
  build-workflows); never run a test upload, it would publish at once. If that is not built or fails, report it to Abyan, do not post early.
  The feeder writes every day that needs a YouTube Short into state/youtube_todo.json (unit, slot, title, caption, url). The Claude run schedules
  those days (oldest first), then removes them from the file and pushes. Never schedule the same unit twice; check getScheduledPosts first.
- Every Short under 60 s (aim under 50 s); only the `os90` one is over 90 s. NEVER cut inside a verse: cut only in the
  silence after a finished verse. Never repeat verses, across ALL reciters (run.posted_verses).
- If the Yasser, Mishary or Abdul Basit stock is empty the feeder uses an `os` video instead and writes
  `state/alerts.json`. The Claude main/backup run MUST email abyanhammad@gmail.com (Gmail connector, send_message) for each alert
  with `"emailed": false` ("Yasser has run out of verses, open source used instead"), then set `"emailed": true`.
  If the open source reciter also runs out, start again from the beginning (reset `state/os_pos.json`, new background clips).

## New reciters (built by engine/mix.py)
- **Aaqib Azeez** (open source, `cat` os / os90): whole-surah audio on branch `audio` (`opensource/<surah>_<Murattal|Mujawwad>.mp3`,
  88 files, 64 kbps mono). Style = `engine/render_os.py`: Bismillah (Arabic only) small at the TOP, surah name (Arabic + English)
  slightly big in the MIDDLE, reciter and channel name below. NO verse text, NO subtitles, NO translation.
  `python3 engine/mix.py make os N` / `make os90 N`. Owner rule 21 Dec 2026: open source Shorts from the next batch on are longer than 40 s (audio 40 to 52 s, still cut only after a finished verse, final video under 1 min). Verse ends come from speech recognition plus a silence search; the cut
  audio is checked against the Quran text (similarity at least 0.90) before it is used. Position per surah: `state/os_pos.json`.
- **Yasser Al-Dosari** (`cat` yasser): EveryAyah per-verse files (Quran.com timings are NOT accurate), each verse checked by
  speech recognition, joined with 0.35 s gaps, normal style (Arabic + English). Al-Baqarah from 2:20 onwards.
  `python3 engine/mix.py make yasser N`.
- Make, then `python3 engine/bank.py publish` (it adds the pending items, with their `cat`, to bank/queue.json).
- Sajdah verses are named in every caption/description automatically (run.sajdah_note).
- LONG video (weekly, Sunday): one FULL surah by the open source reciter, landscape, same layout. Owner 19 Dec 2026: about 10 minutes
  is fine, the biggest surah is NOT needed. Build: `python3 engine/mix_long.py SURAH STYLE` (e.g. 77 Mujawwad; picks only a surah whose
  verses are all unused; whole surah checked by speech recognition in windows; about 20 min to render, kept under about 85 MB for hosting),
  then `bank.py publish`. Stock cat `long`. Buffer YouTube type `regularVideo` (max 15 min, so surahs up to about 14 min of audio).
  The long video is scheduled by the Claude run on YouTube only (Metricool type video or Zapier), Sunday at a different time from that day's Short;
  the Short still goes out as normal (owner 31 Dec 2026). Keep one long video in stock for the next Sunday. First one: Surah Al-Mursalat (77), Sun 20 Dec.
  Sajdah surahs are allowed (the caption names the verse automatically) but check the caption.

## Steps
1. Get reclaivo/tqs with push access, clone, set git user "The Quran Sounds" <tqs@reclaivo.com>, git pull.
2. BufferTQS get_account must show tqs@reclaivo.com. list_posts (status scheduled and error). Report any error post.
3. Fill empty slots: only if a channel has fewer than 8 scheduled posts (the feeder normally keeps 10).
   `python3 engine/feeder.py plan` prints the next items (also /tmp/tqs_out/plan.json). Skip any slot that
   list_posts already shows. For each: upload_asset (url = video_url), then create_post per channel, mode
   customScheduled, schedulingType automatic, dueAt = scheduled_at, text = caption:
   YouTube metadata.youtube {type: short, title, categoryId "27", madeForKids false, privacy public}, SKIP YouTube
   when youtube is false; Instagram metadata.instagram {type: reel, shouldShareToFeed: true}; TikTok none.
   A timed-out call may have worked: check list_posts before retrying.
   Then `python3 engine/feeder.py took "<unit>" "buffer <ids>" "<scheduled_at>"`. Commit state/ and bank/, push.
4. Refill (main run and backup): `python3 engine/bank.py status`. Keep the stock covering at least 14 days AND at least
   14 days of each category of the weekly plan (4 os, 1 os90, 2 yasser, 1 mab per week). Make what is missing with
   `python3 engine/mix.py make <cat> N` (open source and Yasser) or `bank.py render` (mab). Old rule: N = 30 minus stock. If N > 0, run
   `python3 engine/bank.py render N` in the background (about 2 minutes per video; wait for it), LOOK at
   /tmp/tqs_out/sheet.png (labels match, text readable and complete, no person/face or un-Islamic image; split the
   sheet if too small to read). ANY doubt: `python3 engine/bank.py drop "<unit>" "<reason>"`. Then
   `python3 engine/bank.py publish`, commit state/ and bank/, `git pull --rebase`, push.
5. If `bank.py status` shows fewer than 10 unused abdulbasit_mujawwad units, WARN the owner: reciters can soon no
   longer alternate and more verified Abdul Basit surahs (or a new owner rule) are needed.
6. Report briefly.

Never: repeat verses, add any sound but the recitation + echo, make long or 16:9 videos, put keys in this public repo,
or change settings the owner did not ask to change. Captions: no emojis, no em dashes, max 5 hashtags.

## ZAPIER YOUTUBE (FULLY AUTOMATIC, built 31 Dec 2026, replaces every earlier YouTube scheduling rule above)
YouTube needs no Claude run, no Metricool and no manual Zapier calls. Do NOT schedule YouTube by hand (it would post twice).
- GitHub feeder (3 times a day): for every Buffer slot it fills, a YouTube day (Mon to Sun except Wednesday) is written to state/youtube_todo.json (title, caption, public mp4 url, slot 13:00 UTC). A long video in stock (cat long) gets the next Sunday 17:00 UTC slot automatically. Entries older than 2 days are dropped.
- Zapier workflow "TQS YouTube scheduled upload" (ZapierTQS, id 01a2c9b2-b22f-7a1a-92e5-3aad1bfcce39, schedule trigger every Saturday 01:00 UTC): reads https://raw.githubusercontent.com/reclaivo/tqs/main/state/youtube_todo.json, takes every entry whose slot is in the next 7 days, waits until each exact slot and uploads it public (category Education, not made for kids) to The Quran Sounds. Cost: 1 task for the read plus 1 per upload (about 8 a week).
- The feeder keeps entries about 10 days ahead, so every weekly window is always filled.
- Already scheduled by hand before this (do not repeat): Buffer 31 Dec to 7 Jan, Metricool 8 and 9 Jan.
- Claude's weekly runs only CHECK the todo file and keep the stock and the long video filled.
- Never run a real test upload. The workflow has a dryRun input for tests.

## AUTOMATIC REFILL (owner 2 Jan 2027, "Automate it")
.github/workflows/refill.yml (daily 04:40 UTC, also when that file changes) runs engine/refill.py in GitHub Actions: if fewer than 18 os, 3 os90 or 1 long
video are in stock it renders them (open source only, speech checked), hosts them (bank.py publish) and commits, then runs the feeder once.
It shares the concurrency group tqs-state with the feeder. Claude runs only check it (Actions log) and never need to render unless Actions is down.
