"""Fills Buffer from the checked stock. Standard library only: runs on GitHub Actions without any AI.
  BUFFER_API_KEY=... python3 engine/feeder.py          schedule into empty daily slots (config slots_utc, 13:00 UTC)
  python3 engine/feeder.py plan                        print what would go next as /tmp/tqs_out/plan.json
                                                       (for scheduling by hand through the BufferTQS connector)
  python3 engine/feeder.py took UNIT "IDS" SLOT        record one scheduled by hand
Exit code 1 = something needs attention (GitHub marks the run as failed)."""
import datetime as dt, json, os, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "config.json").read_text())
Q, LOG = ROOT / "bank" / "queue.json", ROOT / "state" / "posted.json"
ALERTS = ROOT / "state" / "alerts.json"
TODO = ROOT / "state" / "youtube_todo.json"      # days whose YouTube copy goes through Metricool or Zapier (Buffer refuses new YouTube posts on the Free plan)
B = CFG["buffer"]
CHANNELS = {"youtube": B["youtube_channel_id"], "instagram": B["instagram_channel_id"], "tiktok": B["tiktok_channel_id"]}
LIMIT, LOW_STOCK, UTC = CFG.get("publer_max_scheduled", 10), 14, dt.timezone.utc
FMT = "%Y-%m-%dT%H:%M"

read = lambda p: json.loads(p.read_text())
write = lambda p, d: p.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")


def api(query, variables):
    req = urllib.request.Request("https://api.buffer.com", json.dumps({"query": query, "variables": variables}).encode(),
                                 {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ["BUFFER_API_KEY"],
                                  "User-Agent": "tqs-feeder"})
    with urllib.request.urlopen(req, timeout=120) as r:
        out = json.load(r)
    if out.get("errors"):
        raise RuntimeError(json.dumps(out["errors"])[:600])
    return out["data"]


def queued():
    q = """query($input: PostsInput!) { posts(first: 100, input: $input) { edges { node { id channelId status dueAt } } pageInfo { hasNextPage } } }"""
    d = api(q, {"input": {"organizationId": B["organization_id"],
                          "filter": {"channelIds": list(CHANNELS.values()), "status": ["scheduled", "error"]}}})["posts"]
    if d["pageInfo"]["hasNextPage"]:
        raise RuntimeError("more than 100 queued/failed posts: clear old failed posts in Buffer")
    return [e["node"] for e in d["edges"]]


def slots(taken):
    now = dt.datetime.now(UTC) + dt.timedelta(minutes=30)
    first = dt.datetime.fromisoformat(CFG.get("first_buffer_day", "2000-01-01")).replace(tzinfo=UTC)
    d = max(now, first).date()
    for n in range(12):
        for hm in CFG["slots_utc"]:
            t = dt.datetime.combine(d + dt.timedelta(days=n), dt.time.fromisoformat(hm), UTC)
            if t >= now and t.strftime(FMT) not in taken:
                yield t


FALLBACK = {"os90": ["os"], "os": []}
ALLOWED = ("os", "os90", "long")   # owner 2 Jan 2027: open source only, never Mishary, Abdul Basit or Yasser


def pick(stock, log, t=None):
    """Weekly plan (owner 18 Dec 2026): the category for each weekday comes from config week_pattern
    (open source 4 days, Yasser 2 days, Mishary/Abdul Basit 1 day). If a category has run out, use the open
    source reciter instead and write an alert for the weekly run to email (state/alerts.json)."""
    t = t or dt.datetime.now(UTC)
    stock = [i for i in stock if i.get("cat") in ("os", "os90")]      # open source only; the weekly long video is scheduled separately
    want = CFG.get("week_pattern", {}).get(str(t.weekday()))
    cat = lambda i: i.get("cat", "mab")
    if want:
        for i in stock:
            if cat(i) == want:
                return i
        for alt in FALLBACK.get(want, []):
            for i in stock:
                if cat(i) == alt:
                    try:
                        a = read(ALERTS) if ALERTS.exists() else []
                        if not any(x["date"] == t.date().isoformat() and x["missing"] == want for x in a):
                            a.append({"date": t.date().isoformat(), "missing": want, "used": alt, "emailed": False}); write(ALERTS, a)
                    except Exception:
                        pass
                    print(f"::warning::no {want} video left for {t.date()}: using {alt}")
                    return i
    return stock[0]


def record(item, ref, slot):
    log, q = read(LOG), read(Q)
    now = dt.datetime.now(UTC)
    log["posts"].append({"unit": item["unit"], "mode": 30, "cycle": item["cycle"], "date": now.date().isoformat(),
                         "time_utc": now.strftime("%H:%M"), "ref": ref, "scheduled_at": slot, "file": item["file"],
                         "title": item.get("title"), "url": item.get("url")})
    q["items"] = [i for i in q["items"] if i["unit"] != item["unit"]]
    write(LOG, log); write(Q, q)


def create(channel, service, item, slot):
    m = """mutation($input: CreatePostInput!) { createPost(input: $input) { __typename
             ... on PostActionSuccess { post { id } } ... on MutationError { message } } }"""
    inp = {"channelId": channel, "schedulingType": "automatic", "mode": "customScheduled", "dueAt": slot,
           "needsApproval": False, "text": item["caption"], "assets": [{"video": {"url": item["url"]}}]}
    if service == "youtube":
        inp["metadata"] = {"youtube": {"type": "regularVideo" if item.get("cat") == "long" else "short", "title": item["title"], "categoryId": "27",
                                       "madeForKids": False, "privacy": "public"}}
    if service == "instagram":
        inp["metadata"] = {"instagram": {"type": "reel", "shouldShareToFeed": True}}
    r = api(m, {"input": inp})["createPost"]
    if r["__typename"] != "PostActionSuccess":
        raise RuntimeError(f"{service}: {r.get('message') or r['__typename']}")
    return r["post"]["id"]


def todo_add(item, slot):
    """Owner 31 Dec 2026: YouTube no longer goes through Buffer. Write the day down; the weekly Claude run schedules it
    in Metricool (MetricoolTQS) or Zapier (ZapierTQS) and removes the entry."""
    if slot in CFG.get("youtube_skip_slots", []):   # YouTube for this slot is already scheduled in Metricool
        return
    t = read(TODO) if TODO.exists() else []
    if not any(x["unit"] == item["unit"] for x in t):
        t.append({"unit": item["unit"], "slot": slot, "title": item.get("title"), "caption": item.get("caption"),
                  "url": item.get("url"), "seconds": item.get("seconds"), "cat": item.get("cat")})
        write(TODO, sorted(t, key=lambda x: x["slot"]))


def todo_long_and_prune():
    """Owner 31 Dec 2026: the weekly long video is its own YouTube post (Sunday 17:00 UTC). Any long video in stock gets the
    next free Sunday slot and is written to the todo list; entries whose time has passed are dropped."""
    now = dt.datetime.now(UTC)
    t = read(TODO) if TODO.exists() else []
    keep = [x for x in t if x["slot"] >= (now - dt.timedelta(days=2)).strftime(FMT + ":00Z")]
    if len(keep) != len(t):
        write(TODO, keep)
    used = {x["slot"] for x in keep} | {(p.get("scheduled_at") or "") for p in read(LOG)["posts"]}
    for item in [i for i in read(Q)["items"] if i.get("cat") == "long"]:
        d = (now + dt.timedelta(minutes=30)).date()
        while True:
            c = dt.datetime.combine(d, dt.time(17, 0), UTC)
            if c.weekday() == CFG.get("long_weekday", 6) and c > now and c.strftime(FMT + ":00Z") not in used:
                break
            d += dt.timedelta(days=1)
        slot = c.strftime(FMT + ":00Z")
        todo_add(item, slot); record(item, "zapier-todo", slot); used.add(slot)
        print("long video queued for Zapier", item["unit"], slot)


def long_for(stock, t):
    """Owner 19 Dec 2026: the weekly long video goes to YouTube on config long_weekday (Sunday). YouTube allows ONE upload a
    day, so that day's Short skips YouTube; Instagram and TikTok still get the Short."""
    if not CFG.get("youtube_via_buffer", False) or t.weekday() != CFG.get("long_weekday", 6):
        return None     # owner 31 Dec 2026: the long video is separate (own time, once a week), scheduled by the Claude run
    return next((i for i in stock if i.get("cat") == "long"), None)


def note_failure(problems):
    """A failed run saves its exact reason in state/last_error.json (committed by the workflow), so it can be read
    from the repo without a GitHub sign-in. Written only when something went wrong."""
    if problems:
        write(ROOT / "state" / "last_error.json", {"time_utc": dt.datetime.now(UTC).strftime("%Y-%m-%d %H:%M"), "problems": problems})


def feed():
    posts = queued()
    now_s = dt.datetime.now(UTC).strftime("%Y-%m-%dT%H:%M")
    problems = [f"Buffer shows a failed post {p['id']}" for p in posts if p["status"] == "error" and p["dueAt"][:16] >= now_s]
    for p in posts:   # a missed post in the past (e.g. YouTube daily limit) is only a warning, it must not stop the top-up
        if p["status"] == "error" and p["dueAt"][:16] < now_s:
            print(f"::warning::Missed post {p['id']} (due {p['dueAt'][:16]}); delete it in Buffer when seen")
    live = [p for p in posts if p["status"] == "scheduled"]
    count = {c: sum(p["channelId"] == c for p in live) for c in CHANNELS.values()}
    taken = {p["dueAt"][:16] for p in live} | {(p.get("scheduled_at") or "")[:16] for p in read(LOG)["posts"]}
    for t in slots(taken):
        stock = read(Q)["items"]
        if not [i for i in stock if i.get("cat") in ("os", "os90")] or max(count.values()) >= LIMIT:
            break
        item, slot = pick(stock, read(LOG), t), t.strftime(FMT + ":00Z")
        lv = long_for(stock, t)
        ids, error = [], None
        for service, channel in CHANNELS.items():
            if service == "youtube" and not CFG.get("youtube_via_buffer", False):
                if item["youtube"]:
                    todo_add(item, slot)
                continue
            if service == "youtube" and (not item["youtube"] or lv):
                continue
            try:
                ids.append(create(channel, service, item, slot)); count[channel] += 1
            except Exception as e:                  # never retry: a timed out call may have worked
                if service == "youtube" and "timed out" not in str(e):
                    # Buffer refused only the YouTube copy (e.g. Free plan or daily limit): Instagram and TikTok still go out
                    print(f"::warning::YouTube skipped for {item['unit']} {slot}: {e}")
                    continue
                error = f"{item['unit']} {slot} {service}: {e}"
                break
        if ids or (error and "timed out" in error):
            record(item, "buffer " + " ".join(ids), slot); print("scheduled", item["unit"], slot, len(ids), "channels")
        if lv and not error:
            try:
                lid = create(CHANNELS["youtube"], "youtube", lv, slot); count[CHANNELS["youtube"]] += 1
                record(lv, "buffer " + lid, slot); print("scheduled long", lv["unit"], slot)
            except Exception as e:
                error = f"{lv['unit']} {slot} youtube: {e}"
        if error:
            problems.append(error); break
    todo_long_and_prune()
    left = len(read(Q)["items"])
    print("stock left:", left, "| queued per channel:", list(count.values()))
    if left < LOW_STOCK:
        problems.append(f"stock is low ({left} videos): the refill run has not worked")
    for p in problems:
        print("::error::" + p)
    note_failure(problems)
    sys.exit(1 if problems else 0)


def plan():
    stock, log, items = read(Q)["items"], read(LOG), []
    taken = {(p.get("scheduled_at") or "")[:16] for p in log["posts"]}
    now = dt.datetime.now(UTC).strftime(FMT)
    free = LIMIT - sum((p.get("scheduled_at") or "")[:16] > now for p in log["posts"][CFG.get("buffer_log_start", 0):])
    for t in slots(taken):
        if not stock or len(items) >= free:
            break
        item, slot = pick(stock, log, t), t.strftime(FMT + ":00Z")
        lv = long_for(stock, t)
        stock.remove(item); log["posts"].append({"unit": item["unit"], "scheduled_at": slot})
        items.append({**item, "scheduled_at": slot, "video_url": item["url"], **({"youtube": False} if lv else {})})
        if lv:
            stock.remove(lv); items.append({**lv, "scheduled_at": slot, "video_url": lv["url"], "youtube_only": True})
    Path("/tmp/tqs_out").mkdir(exist_ok=True)
    Path("/tmp/tqs_out/plan.json").write_text(json.dumps({"items": items}, indent=1, ensure_ascii=False))
    print(json.dumps([[i["unit"], i["scheduled_at"], i["video_url"], i["youtube"]] for i in items], indent=1))


if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else "feed"
    if c == "plan": plan()
    elif c == "took": record(next(i for i in read(Q)["items"] if i["unit"] == sys.argv[2]), sys.argv[3], sys.argv[4])
    else:
        try: feed()
        except SystemExit: raise
        except Exception as e:
            note_failure([f"crashed: {type(e).__name__}: {e}"[:800]]); raise
