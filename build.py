#!/usr/bin/env python3
"""Build one read-only page per roster client from the app's data.

Usage: python3 build.py CONTACTS.jsonl RELEASES.jsonl
Each input file has one JSON object per line with "id" and "data" (the
format the app's database export gives). Writes site/ and keeps each
client's private link in clients.json, so links never change between runs.
"""
import html, json, os, re, secrets, shutil, sys, datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(ROOT, "site")
LINKS = os.path.join(ROOT, "clients.json")
MON = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
STATS = [("spotify","Spotify monthly listeners"),("ig","Instagram followers"),("tiktok","TikTok followers"),("streams","Top track streams")]
LINKNAMES = dict([("website","Website"),("instagram","Instagram"),("tiktok","TikTok"),("twitter","X / Twitter"),("facebook","Facebook"),("youtube","YouTube"),("smartlink","Smartlink"),("spotify","Spotify"),("apple","Apple Music"),("audiomack","Audiomack"),("boomplay","Boomplay"),("soundcloud","SoundCloud")])

def e(s): return html.escape(str(s if s is not None else ""), quote=True)

def load(path):
    out = {}
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line: continue
        o = json.loads(line)
        if "id" in o and isinstance(o.get("data"), dict): out[o["id"]] = o["data"]
    return out

def pdate(s):
    try: return datetime.date.fromisoformat(s or "")
    except ValueError: return None

def fmt(d): return f"{MON[d.month-1]} {d.day}, {d.year}" if d else ""

def safe_url(u): return u if isinstance(u, str) and u.startswith("https://") else ""

CSS = """:root{color-scheme:light dark;--bg:light-dark(#fff,#121212);--ink:light-dark(#111,#f2f2f2);--mute:light-dark(#6b6b6b,#a3a3a3);--line:light-dark(#e4e4e4,#2c2c2c);--soft:light-dark(#f4f4f4,#202020)}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 Inter,system-ui,sans-serif}
h1,h2,h3{font-family:Oswald,"Arial Narrow",sans-serif;font-weight:500;margin:0;line-height:1.1}
a{color:inherit;text-underline-offset:3px}
.cover{background:#0b0b0b;color:#fff}.wrap{max-width:1100px;margin:0 auto;padding:0 20px}
.cover .wrap{padding-top:22px;padding-bottom:34px}.brand{font:500 15px Oswald,sans-serif;text-transform:uppercase;opacity:.75}
.cover h1{font-size:clamp(46px,9vw,96px);font-weight:600;text-transform:uppercase;line-height:1;margin-top:34px}
.cover p{margin:10px 0 0;opacity:.7;font-size:14px}
.nums{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:18px;padding:34px 0;border-bottom:1px solid var(--line)}
.nums b{display:block;font:500 clamp(38px,5vw,52px)/1.05 Oswald,sans-serif}.nums span{font-size:13px;color:var(--mute)}
.rel{padding:44px 0;border-bottom:1px solid var(--line)}
.rel h2{font-size:clamp(34px,5vw,54px)}.meta{color:var(--mute);margin:6px 0 22px}
.big{display:flex;gap:48px;flex-wrap:wrap;margin-bottom:12px}.big b{display:block;font:500 clamp(48px,7vw,76px)/1 Oswald,sans-serif}.big span{font-size:13px;color:var(--mute)}
.prog{height:8px;border-radius:99px;background:var(--soft);overflow:hidden;margin:8px 0 28px}.prog i{display:block;height:100%;background:var(--ink)}
.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:28px}
.box{border:1px solid var(--line);border-radius:14px;padding:18px 20px}
.box h3{font-size:21px;padding-bottom:10px;margin-bottom:10px;border-bottom:1px solid var(--line)}
ul{list-style:none;margin:0;padding:0}li{padding:6px 0;display:flex;gap:10px;align-items:flex-start}
.ck{flex:none;width:18px;height:18px;border:1.5px solid var(--ink);border-radius:4px;margin-top:3px;display:grid;place-items:center;font-size:12px}
.done .ck{background:var(--ink);color:var(--bg)}.done span{text-decoration:line-through;color:var(--mute)}
table{width:100%;border-collapse:collapse;font-size:15px}th,td{text-align:left;padding:8px 6px;border-bottom:1px solid var(--line)}th{font-weight:500;color:var(--mute);font-size:13px}
.day{font:500 16px Oswald,sans-serif;min-width:64px;flex:none}.small{font-size:13px;color:var(--mute)}
.links{display:flex;flex-wrap:wrap;gap:8px}.links a{border:1px solid var(--line);border-radius:999px;padding:6px 14px;text-decoration:none;font-size:14px}
.empty{padding:60px 0;color:var(--mute)}footer{padding:34px 0 50px;font-size:13px;color:var(--mute)}"""

def page(title, body):
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow"><title>{e(title)}</title>
<link href="https://fonts.googleapis.com/css2?family=Oswald:wght@500;600&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body>{body}</body></html>
"""

def release_html(r, today):
    d = pdate(r.get("date"))
    tasks = r.get("tasks") or []
    done = sum(1 for t in tasks if t.get("done"))
    pct = round(done / len(tasks) * 100) if tasks else 0
    if d is None: when = ("—", "Release date to be set")
    else:
        n = (d - today).days
        when = (str(abs(n)), "day to go" if n == 1 else "days to go" if n >= 0 else "days since release")
    out = [f'<section class="rel"><h2>{e(r.get("title") or "Untitled release")}</h2>',
           f'<p class="meta">{e(r.get("kind") or "Single")}{" · " + e(fmt(d)) if d else ""}</p>',
           f'<div class="big"><div><b>{e(when[0])}</b><span>{e(when[1])}</span></div><div><b>{pct}%</b><span>{done} of {len(tasks)} tasks done</span></div></div>',
           f'<div class="prog"><i style="width:{pct}%"></i></div><div class="cols">']
    if tasks:
        out.append('<div class="box"><h3>Tasks</h3><ul>' + "".join(
            f'<li class="{"done" if t.get("done") else ""}"><span class="ck">{"✓" if t.get("done") else ""}</span><span>{e(t.get("text") or "Untitled task")}</span></li>'
            for t in tasks) + "</ul></div>")
    goals = [g for g in (r.get("goals") or []) if (g.get("goal") or "").strip()]
    if goals:
        out.append('<div class="box"><h3>Goals</h3><table><tr><th>Goal</th><th>Target</th><th>Actual</th></tr>' + "".join(
            f'<tr><td>{e(g.get("goal"))}</td><td>{e(g.get("target"))}</td><td>{e(g.get("actual"))}</td></tr>' for g in goals) + "</table></div>")
    posts = sorted([p for p in (r.get("posts") or []) if pdate(p.get("date")) and pdate(p.get("date")) >= today - datetime.timedelta(days=7)], key=lambda p: p.get("date"))
    if posts:
        out.append('<div class="box"><h3>Content calendar</h3><ul>' + "".join(
            f'<li><span class="day">{e(fmt(pdate(p["date"])).rsplit(",",1)[0])}</span><span>{e(p.get("text") or "Post")}<br><span class="small">{e(p.get("platform") or "")}</span></span></li>'
            for p in posts) + "</ul></div>")
    assets = [a for a in (r.get("assets") or []) if (a.get("name") or "").strip()]
    if assets:
        out.append('<div class="box"><h3>Assets</h3><ul>' + "".join(
            f'<li><span>{(lambda u: f"<a href=\"{e(u)}\" target=\"_blank\" rel=\"noopener\">{e(a.get("name"))}</a>" if u else e(a.get("name")))(safe_url(a.get("url")))}<br><span class="small">{e(a.get("kind") or "")}{" · " + e(a.get("format")) if a.get("format") else ""}</span></span></li>'
            for a in assets) + "</ul></div>")
    links = [(LINKNAMES.get(k, k), safe_url(v)) for k, v in (r.get("links") or {}).items() if safe_url(v)]
    if links:
        out.append('<div class="box"><h3>Links</h3><div class="links">' + "".join(
            f'<a href="{e(u)}" target="_blank" rel="noopener">{e(n)} ↗</a>' for n, u in links) + "</div></div>")
    out.append("</div></section>")
    return "".join(out)

def client_html(c, rels, today):
    st = c.get("stats") or {}
    nums = [(l, st.get(k)) for k, l in STATS if (st.get(k) or "").strip()]
    body = [f'<header class="cover"><div class="wrap"><p class="brand">Cassie Not Cassie · Client page</p><h1>{e(c.get("name") or "Client")}</h1>',
            f'<p>Updated {e(fmt(today))}</p></div></header><main class="wrap">']
    if nums:
        body.append('<div class="nums">' + "".join(f'<div><b>{e(v)}</b><span>{e(l)}</span></div>' for l, v in nums) + "</div>")
        if st.get("asof"): body.append(f'<p class="small">Numbers as of {e(fmt(pdate(st["asof"])) or st["asof"])}</p>')
    if rels: body += [release_html(r, today) for r in rels]
    else: body.append('<p class="empty">No release plans yet. They’ll show up here as soon as we start one.</p>')
    body.append('<footer>Questions? Message Cassie.</footer></main>')
    return page(f'{c.get("name") or "Client"} · Client page', "".join(body))

def main():
    contacts, releases = load(sys.argv[1]), load(sys.argv[2])
    today = datetime.date.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 else datetime.date.today()
    links = json.load(open(LINKS)) if os.path.exists(LINKS) else {}
    shutil.rmtree(os.path.join(SITE, "c"), ignore_errors=True)  # old-style links, replaced by name links
    roster = {cid: c for cid, c in contacts.items() if c.get("roster")}
    for cid, c in roster.items():
        if cid not in links: links[cid] = {"name": c.get("name"), "token": secrets.token_hex(8)}
        links[cid]["name"] = c.get("name")
        if not links[cid].get("path"):  # link is the client's name (KC's choice), fixed once made
            slug = re.sub(r"[^a-z0-9]+", "-", (c.get("name") or cid).lower()).strip("-") or "client"
            links[cid]["path"] = slug if all(v.get("path") != slug for k, v in links.items() if k != cid) else f'{slug}-{links[cid]["token"][:4]}'
        name = (c.get("name") or "").strip().lower()
        rels = [r for r in releases.values() if (r.get("title") or "").strip() and (r.get("clientId") == cid or (not r.get("clientId") and name and (r.get("artist") or "").strip().lower() == name))]
        rels.sort(key=lambda r: (pdate(r.get("date")) is None, r.get("date") or ""))
        upcoming = [r for r in rels if not pdate(r.get("date")) or pdate(r.get("date")) >= today - datetime.timedelta(days=30)]
        d = os.path.join(SITE, links[cid]["path"]); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(client_html(c, upcoming, today))
    # Clients taken off the roster lose their page.
    for cid in list(links):
        if cid not in roster:
            p = os.path.join(SITE, links[cid].get("path") or os.path.join("c", links[cid]["token"]), "index.html")
            if os.path.exists(p): os.remove(p)
            links[cid]["removed"] = True
        else: links[cid].pop("removed", None)
    keep = {v["path"] for k, v in links.items() if not v.get("removed") and v.get("path")}
    for e in os.listdir(SITE):  # drop any page folder that is not a current client's
        if os.path.isdir(os.path.join(SITE, e)) and e not in keep: shutil.rmtree(os.path.join(SITE, e))
    open(os.path.join(SITE, "index.html"), "w").write(page("Cassie Not Cassie", '<main class="wrap"><p class="empty">Nothing to see here.</p></main>'))
    open(os.path.join(SITE, "robots.txt"), "w").write("User-agent: *\nDisallow: /\n")
    open(os.path.join(SITE, "_headers"), "w").write("/*\n  X-Robots-Tag: noindex, nofollow\n  Referrer-Policy: no-referrer\n")
    json.dump(links, open(LINKS, "w"), indent=2)
    for cid, v in links.items():
        if not v.get("removed"): print(f'{v["name"]}: /{v["path"]}/')

if __name__ == "__main__": main()
