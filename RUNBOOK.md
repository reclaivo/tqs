# The Quran Sounds: scheduled run (Buffer). START_HERE.md holds the owner's rules and wins over this file.

Runs: Friday night (main) and Saturday (backup). Posting: Buffer connector **BufferTQS** only (never any other Buffer or Zapier
connector: those belong to other channels). Organization 6b1c8e77eea4e7ad834031d5, account tqs@reclaivo.com.
Channel ids are in config.json under "buffer".

## How it stays full (12 Dec 2026)
- **Buffer queue**: 10 per channel (5 days).
- **Stock**: bank/queue.json, checked videos hosted on GitHub Pages. Target 30 (15 days).
- **Feeder**: .github/workflows/feeder.yml runs 3 times a day, no AI, and moves stock into Buffer. It only works once
  the owner has added the repo secret BUFFER_API_KEY. Never ask him to paste that key in chat.
- **Claude main run** (Friday night, weekly): feed if needed, then refill the stock.
- **Claude backup run** (Saturday, only if the Friday run failed): cheap check, feed from stock only, no rendering.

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
4. Refill (main run only): `python3 engine/bank.py status`. N = 30 minus stock. If N > 0, run
   `python3 engine/bank.py render N` in the background (about 2 minutes per video; wait for it), LOOK at
   /tmp/tqs_out/sheet.png (labels match, text readable and complete, no person/face or un-Islamic image; split the
   sheet if too small to read). ANY doubt: `python3 engine/bank.py drop "<unit>" "<reason>"`. Then
   `python3 engine/bank.py publish`, commit state/ and bank/, `git pull --rebase`, push.
5. If `bank.py status` shows fewer than 10 unused abdulbasit_mujawwad units, WARN the owner: reciters can soon no
   longer alternate and more verified Abdul Basit surahs (or a new owner rule) are needed.
6. Report briefly.

Never: repeat verses, add any sound but the recitation + echo, make long or 16:9 videos, put keys in this public repo,
or change settings the owner did not ask to change. Captions: no emojis, no em dashes, max 5 hashtags.
