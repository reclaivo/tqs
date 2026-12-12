# The Quran Sounds: scheduled run (Buffer). START_HERE.md holds the owner's rules and wins over this file.

Runs: Sunday and Wednesday evening. Posting: Buffer connector **BufferTQS** only (never any other Buffer or Zapier
connector: those belong to other channels). Organization 6b1c8e77eea4e7ad834031d5, account tqs@reclaivo.com.
Channel ids are in config.json under "buffer".

1. Get the repo reclaivo/tqs with push access, clone it, set git user "The Quran Sounds" <tqs@reclaivo.com>.
2. BufferTQS get_account must show tqs@reclaivo.com. list_posts (status scheduled and error). If a post shows error,
   report it. Never create a second post for a channel + time that already has one.
3. `python3 engine/run.py plan` (needs ffmpeg with libass, numpy, Pillow). It fills empty 13:00 / 19:00 slots up to
   Buffer's limit of 10 queued per channel. It takes about 20 minutes: run it in the background and wait for it.
   No items = queue full: stop.
4. `python3 engine/run.py sheet`, then look at /tmp/tqs_out/sheet.png. Surah and verse numbers match the unit, Arabic
   and English present and readable, nothing cut off, no person/face or un-Islamic image. ANY doubt:
   `python3 engine/run.py failed "<unit>" "<reason>"` and do not post it.
5. For each approved item: upload_asset (organizationId, url = video_url), then three create_post calls with that
   asset id, mode customScheduled, schedulingType automatic, dueAt = scheduled_at, text = caption:
   - YouTube: metadata.youtube {type: short, title: first caption line, categoryId: "27", madeForKids: false,
     privacy: public}. SKIP YouTube if 6af8e6b029e54cb125a68757 is not in publer_account_ids (Short over 40 s).
   - Instagram: metadata.instagram {type: reel, shouldShareToFeed: true}
   - TikTok: no metadata.
   A timed-out call may have succeeded: check list_posts before retrying.
6. `python3 engine/run.py posted "<unit>" "<buffer post ids>" --at "<scheduled_at>"` for each.
7. Commit state/ and push main (also after failures). Report briefly: what was queued, what was skipped, any errors.

Never: repeat verses, add any sound but the recitation + echo, make long or 16:9 videos, put keys in this public repo,
or change settings the owner did not ask to change. Captions: no emojis, no em dashes, max 5 hashtags.
