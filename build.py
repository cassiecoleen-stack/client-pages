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

HIST = os.path.join(ROOT, "history.json")

def num(v):
    """'9.2K' -> 9200, '1.3M' -> 1300000, '2,990' -> 2990; None if not a number."""
    m = re.fullmatch(r"\s*([\d.,]+)\s*([kKmMbB]?)\s*\+?\s*", str(v or ""))
    if not m: return None
    try: n = float(m.group(1).replace(",", ""))
    except ValueError: return None
    return n * {"k": 1e3, "m": 1e6, "b": 1e9}.get(m.group(2).lower(), 1)

def short(n):
    if n >= 1e6: return f"{n/1e6:.1f}".rstrip("0").rstrip(".") + "M"
    if n >= 1e4: return f"{n/1e3:.1f}".rstrip("0").rstrip(".") + "K"
    return f"{round(n):,}"

CSS = """:root{color-scheme:light dark;--bg:light-dark(#fff,#121212);--panel:light-dark(#fff,#181818);--soft:light-dark(#f2f4fd,#1e2026);--line:light-dark(#e3e6f2,#2e3038);--ink:light-dark(#111,#f2f2f2);--mute:light-dark(#62656f,#a6a8b0);--navy:#111;--sky:#b9c7f8;--lime:#d1d067;--hero:#b9c7f8}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 'Instrument Sans',system-ui,sans-serif;overflow-x:clip}
h1,h2,h3{font-family:'Bricolage Grotesque',sans-serif;font-weight:500;margin:0;line-height:1.1}a{color:inherit;text-underline-offset:3px}
:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.cover{position:relative;height:clamp(84px,12vw,132px);background:#0b0b0b;overflow:hidden;display:flex;align-items:flex-end}
.tick{white-space:nowrap;color:#fff;font:500 clamp(15px,1.6vw,19px) 'Bricolage Grotesque',sans-serif;text-transform:uppercase;padding:0 0 14px;opacity:.9;animation:tick 40s linear infinite}
@keyframes tick{to{transform:translateX(-50%)}}@media(prefers-reduced-motion:reduce){.tick{animation:none}}
.wrap{max-width:1240px;margin:0 auto;padding:0 20px}
.top{padding-top:36px;padding-bottom:26px}.top h1{font-size:clamp(44px,7vw,76px);font-weight:600;text-transform:uppercase;line-height:1}.top p{margin:6px 0 0;color:var(--mute)}
#side{position:fixed;left:0;top:0;bottom:0;width:250px;background:var(--bg);border-right:1px solid var(--line);overflow-y:auto;z-index:6;padding:14px 10px;transform:translateX(-100%);transition:transform .2s}
.ws{display:flex;align-items:center;gap:10px;font-weight:600;padding:6px 8px 14px}.ws i{width:26px;height:26px;border-radius:7px;background:var(--ink);color:var(--bg);display:grid;place-items:center;font-style:normal;font-size:13px;flex:none}
#side a{display:flex;align-items:center;gap:9px;min-height:36px;padding:4px 8px;border-radius:8px;text-decoration:none;font-size:14px}#side a:hover{background:var(--soft)}
#side .sh{font-size:12px;color:var(--mute);margin:16px 8px 4px}#side .sub{padding-left:26px;color:var(--mute);font-size:13.5px}
#scrim{position:fixed;inset:0;background:rgba(0,0,0,.3);z-index:5;display:none}body.side-on #side{transform:none}body.side-on #scrim{display:block}
#menuBtn{position:absolute;top:12px;left:12px;min-width:44px;min-height:44px;border-radius:10px;border:1px solid rgba(255,255,255,.5);background:transparent;color:#fff;font-size:20px;cursor:pointer}
@media(min-width:900px){#side{transform:none}body{padding-left:250px}#menuBtn,#scrim{display:none!important}}
.hgrid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;padding-bottom:36px}
@media(max-width:1100px){.hgrid{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:640px){.hgrid{grid-template-columns:minmax(0,1fr)}.span2{grid-column:auto!important}}
.span2{grid-column:span 2}.full{grid-column:1/-1}
.hp,.box{border:1px solid var(--line);border-radius:14px;padding:20px 22px;scroll-margin-top:16px}
.hp h2,.box h2{font:500 21px 'Bricolage Grotesque',sans-serif;display:flex;align-items:center;gap:10px;padding-bottom:12px;margin-bottom:10px;border-bottom:1px solid var(--line)}
.hp h2 small,.box h2 small{color:var(--mute);font:500 13px 'Instrument Sans',sans-serif;margin-left:auto}
.hp.dark{background:#0b0b0b;color:#f2f2f2;border-color:#2c2c2c}.hp.dark h2{border-color:#2c2c2c}
.hk{margin:0;font-size:13px;opacity:.7}.ht{display:block;font:500 clamp(30px,3.6vw,44px)/1.1 'Bricolage Grotesque',sans-serif;color:inherit;text-decoration:none;margin:6px 0 18px}
.hrow{display:flex;gap:44px;flex-wrap:wrap;margin-bottom:12px}.hnum{font:500 clamp(48px,5.5vw,72px)/1 'Bricolage Grotesque',sans-serif;margin:0}.hrow span{font-size:13px;opacity:.7}
.prog{height:8px;border-radius:99px;background:var(--soft);overflow:hidden;margin:6px 0}.prog i{display:block;height:100%;background:var(--ink)}.prog.inv{background:#333}.prog.inv i{background:#fff}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:20px 18px;padding-top:6px}
.stats b{display:block;font:500 clamp(36px,4vw,50px)/1.05 'Bricolage Grotesque',sans-serif}.stats span{display:block;font-size:13px;color:var(--mute)}.stats em{font-style:normal;font-size:13px;font-weight:600}
.charts{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:24px}
.ch h3{font:500 15px 'Instrument Sans',sans-serif;color:var(--mute);margin-bottom:2px}.ch b{font:500 26px 'Bricolage Grotesque',sans-serif}
.plot{position:relative;height:120px;margin-top:8px;border-bottom:1px solid var(--line)}.plot svg{display:block;width:100%;height:100%;overflow:visible}
.plot path{fill:none;stroke:var(--ink);stroke-width:2;vector-effect:non-scaling-stroke;stroke-linejoin:round;stroke-linecap:round}
.plot .dot,.plot .hx{position:absolute;width:10px;height:10px;border-radius:50%;background:var(--ink);border:2px solid var(--bg);transform:translate(-50%,50%);pointer-events:none}
.plot .vl{position:absolute;top:0;bottom:0;width:1px;background:var(--line);pointer-events:none}
.tip{position:absolute;top:-6px;transform:translate(-50%,-100%);background:var(--ink);color:var(--bg);font-size:12px;padding:4px 8px;border-radius:6px;white-space:nowrap;pointer-events:none}
.ax{display:flex;justify-content:space-between;font-size:12px;color:var(--mute);margin-top:4px}
details{margin-top:6px;font-size:13px;color:var(--mute)}summary{cursor:pointer;min-height:32px;display:flex;align-items:center}
.wait{color:var(--mute);margin:4px 0}
.hi .ht{margin:2px 0 4px}.hi .hk{margin-bottom:18px}.hi .stats{padding-bottom:14px;grid-template-columns:repeat(auto-fit,minmax(140px,1fr))}.hi .stats b{white-space:nowrap}.hi ul{border-top:1px solid var(--line);padding-top:10px}.hi li{display:flex;gap:12px;padding:6px 0}.hi li:before{content:"";flex:none;width:9px;height:9px;border-radius:50%;background:var(--lime);margin-top:8px}
ul{list-style:none;margin:0;padding:0}.hl li{display:flex;gap:10px;align-items:flex-start;padding:6px 0;min-height:34px}
.ck{flex:none;width:18px;height:18px;border:1.5px solid currentColor;border-radius:4px;margin-top:3px;display:grid;place-items:center;font-size:12px}
.done .ck{background:var(--ink);color:var(--bg);border-color:var(--ink)}.done>span:last-child{text-decoration:line-through;color:var(--mute)}
.hday{font:500 16px 'Bricolage Grotesque',sans-serif;min-width:60px;flex:none}small,.small{color:var(--mute);font-size:13px}
.links{display:flex;flex-wrap:wrap;gap:8px}.links a{border:1px solid var(--line);border-radius:8px;padding:6px 12px;text-decoration:none;font-size:14px}.links a:hover{background:var(--soft)}
.rel{padding:8px 0 40px}.rel>h2{font-size:clamp(34px,5vw,54px);text-transform:none}.meta{color:var(--mute);margin:6px 0 18px}
.rgrid{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(0,1fr);gap:16px;align-items:start}.rgrid>div{display:grid;gap:16px}@media(max-width:860px){.rgrid{grid-template-columns:minmax(0,1fr)}}
.sec{font:500 13px 'Instrument Sans',sans-serif;color:var(--mute);text-transform:uppercase;letter-spacing:.08em;margin:10px 0 14px}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{text-align:left;padding:8px 6px;border-bottom:1px solid var(--line)}th{font-weight:500;color:var(--mute);font-size:13px}
footer{padding:20px 0 50px;font-size:13px;color:var(--mute)}
h1,h2,h3{font-weight:700;letter-spacing:-.02em}header{background:var(--hero)}header .top h1,header .top p{color:#111}
.cover{height:auto;min-height:64px;align-items:center;background:var(--lime);border-block:3px solid var(--navy)}
.tick{color:var(--navy);font:800 clamp(18px,2vw,26px)/1 'Bricolage Grotesque',sans-serif;text-transform:none;letter-spacing:-.01em;padding:18px 0;opacity:1}
#menuBtn{border-color:var(--navy);color:var(--navy);background:var(--lime);top:50%;transform:translateY(-50%)}@media(max-width:899px){.cover{padding-left:66px}}
.top h1{text-transform:none;font-weight:800;letter-spacing:-.035em;line-height:1.02}.top p{color:var(--ink);opacity:.8}
.ht,.hnum,.stats b,.ch b,.rel>h2{font-weight:800;letter-spacing:-.03em}
.hp.dark{background:var(--navy);color:#fff;border-color:var(--navy)}.hp.dark .hk,.hp.dark .hrow span{color:var(--sky);opacity:1}
.prog i{background:var(--navy)}.prog.inv{background:rgba(255,255,255,.22)}.prog.inv i{background:var(--lime)}
.ws i{background:var(--lime);color:#111}.stats em{background:var(--lime);color:var(--navy);padding:2px 8px;border-radius:999px;display:inline-block;margin-top:4px}
.plot path{stroke:var(--ink)}.plot .dot,.plot .hx{background:var(--ink)}.done .ck{background:var(--navy);border-color:var(--navy);color:#fff}
.sec{color:var(--ink);font-weight:700}#dash{padding-top:24px}
@media (prefers-color-scheme:dark){.prog i{background:var(--lime)}}"""

JS = """<script>
document.getElementById('menuBtn').onclick=()=>document.body.classList.add('side-on');
document.getElementById('scrim').onclick=()=>document.body.classList.remove('side-on');
document.querySelectorAll('#side a').forEach(a=>a.addEventListener('click',()=>document.body.classList.remove('side-on')));
document.querySelectorAll('.plot').forEach(p=>{const pts=JSON.parse(p.dataset.pts);if(pts.length<2)return;
const vl=document.createElement('i'),hx=document.createElement('i'),tip=document.createElement('div');vl.className='vl';hx.className='hx';tip.className='tip';
const show=x=>{const r=p.getBoundingClientRect();let best=pts[0];for(const q of pts)if(Math.abs(q[0]*r.width-x)<Math.abs(best[0]*r.width-x))best=q;
vl.style.left=hx.style.left=tip.style.left=best[0]*100+'%';hx.style.bottom=best[1]*100+'%';tip.textContent=best[2]+' · '+best[3];p.append(vl,hx,tip)};
const hide=()=>{vl.remove();hx.remove();tip.remove()};
p.addEventListener('pointermove',e=>show(e.clientX-p.getBoundingClientRect().left));p.addEventListener('pointerleave',hide);
p.tabIndex=0;p.addEventListener('focus',()=>show(p.getBoundingClientRect().width));p.addEventListener('blur',hide)});
</script>"""

def page(title, body, script=""):
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow"><title>{e(title)}</title>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@500;600;700;800&family=Instrument+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body>{body}{script}</body></html>
"""

def release_html(r, i, today):
    d = pdate(r.get("date"))
    tasks = r.get("tasks") or []
    done = sum(1 for t in tasks if t.get("done"))
    pct = round(done / len(tasks) * 100) if tasks else 0
    if d is None: when = ("—", "Release date to be set")
    else:
        n = (d - today).days
        when = (str(abs(n)), "day to go" if n == 1 else "days to go" if n >= 0 else "days since release")
    left, right = [], []
    left.append(f'<div class="box"><h2>Countdown</h2><div class="hrow"><div><p class="hnum">{e(when[0])}</p><span>{e(when[1])}</span></div><div><p class="hnum">{pct}%</p><span>{done} of {len(tasks)} tasks done</span></div></div><div class="prog"><i style="width:{pct}%"></i></div></div>')
    if tasks:
        left.append(f'<div class="box"><h2>Tasks<small>{done}/{len(tasks)}</small></h2><ul class="hl">' + "".join(
            f'<li class="{"done" if t.get("done") else ""}"><span class="ck">{"✓" if t.get("done") else ""}</span><span>{e(t.get("text") or "Untitled task")}</span></li>'
            for t in tasks) + "</ul></div>")
    posts = sorted([p for p in (r.get("posts") or []) if pdate(p.get("date")) and pdate(p.get("date")) >= today - datetime.timedelta(days=7)], key=lambda p: p.get("date"))
    if posts:
        left.append('<div class="box"><h2>Content calendar</h2><ul class="hl">' + "".join(
            f'<li><span class="hday">{e(fmt(pdate(p["date"])).rsplit(",",1)[0])}</span><span>{e(p.get("text") or "Post")}<br><small>{e(p.get("platform") or "")}</small></span></li>'
            for p in posts) + "</ul></div>")
    goals = [g for g in (r.get("goals") or []) if (g.get("goal") or "").strip()]
    if goals:
        right.append('<div class="box"><h2>Goals</h2><table><tr><th>Goal</th><th>Target</th><th>Actual</th></tr>' + "".join(
            f'<tr><td>{e(g.get("goal"))}</td><td>{e(g.get("target"))}</td><td>{e(g.get("actual"))}</td></tr>' for g in goals) + "</table></div>")
    assets = [a for a in (r.get("assets") or []) if (a.get("name") or "").strip()]
    if assets:
        right.append('<div class="box"><h2>Assets</h2><ul class="hl">' + "".join(
            f'<li><span>{(lambda u: f"<a href=\"{e(u)}\" target=\"_blank\" rel=\"noopener\">{e(a.get("name"))}</a>" if u else e(a.get("name")))(safe_url(a.get("url")))}<br><small>{e(a.get("kind") or "")}{" · " + e(a.get("format")) if a.get("format") else ""}</small></span></li>'
            for a in assets) + "</ul></div>")
    links = [(LINKNAMES.get(k, k), safe_url(v)) for k, v in (r.get("links") or {}).items() if safe_url(v)]
    if links:
        right.append('<div class="box"><h2>Links</h2><div class="links">' + "".join(
            f'<a href="{e(u)}" target="_blank" rel="noopener">{e(n)} ↗</a>' for n, u in links) + "</div></div>")
    return (f'<section class="rel" id="rel-{i}"><h2>{e(r.get("title"))}</h2><p class="meta">{e(r.get("kind") or "Single")}{" · " + e(fmt(d)) if d else ""}</p>'
            f'<div class="rgrid"><div>{"".join(left)}</div><div>{"".join(right)}</div></div></section>')

def chart(label, series):
    """One small line chart for one number over time. series = [(date, value)] sorted."""
    last = series[-1][1]
    head = f'<div class="ch"><h3>{e(label)}</h3><b>{e(short(last))}</b>'
    if len(series) < 2:
        return head + '<p class="wait">The chart fills in as new numbers come in each day.</p></div>'
    vals = [v for _, v in series]; lo, hi = min(vals), max(vals)
    pad = (hi - lo) * .12 or max(hi * .05, 1); lo, hi = max(lo - pad, 0), hi + pad
    t0, t1 = series[0][0], series[-1][0]; span = (t1 - t0).days or 1
    pts = [((d - t0).days / span, (v - lo) / (hi - lo), short(v), fmt(d)) for d, v in series]
    path = "M" + " L".join(f"{x*300:.1f},{(1-y)*100:.1f}" for x, y, _, _ in pts)
    dot = f'<i class="dot" style="left:{pts[-1][0]*100:.2f}%;bottom:{pts[-1][1]*100:.2f}%"></i>'
    rows = "".join(f"<tr><td>{e(f)}</td><td>{e(v)}</td></tr>" for _, _, v, f in pts)
    return (head + f'<div class="plot" role="img" aria-label="{e(label)} from {e(fmt(t0))} to {e(fmt(t1))}" data-pts="{e(json.dumps(pts))}">'
            f'<svg viewBox="0 0 300 100" preserveAspectRatio="none" aria-hidden="true"><path d="{path}"/></svg>{dot}</div>'
            f'<div class="ax"><span>{e(fmt(t0).rsplit(",",1)[0])}</span><span>{e(fmt(t1).rsplit(",",1)[0])}</span></div>'
            f'<details><summary>Show as table</summary><table><tr><th>Date</th><th>{e(label)}</th></tr>{rows}</table></details></div>')

def profile_links(c):
    out = []
    for k, n, base in (("spotifyUrl", "Spotify", ""), ("instagram", "Instagram", "https://instagram.com/"), ("tiktok", "TikTok", "https://www.tiktok.com/@"), ("website", "Website", "https://")):
        v = (c.get(k) or "").strip()
        if not v: continue
        if not v.startswith("http"):
            v = base + v.lstrip("@") if base else ""
        if safe_url(v): out.append((n, v))
    return out

def highlights_ok(c):
    h = c.get("highlights")
    return isinstance(h, dict) and any(h.get(k) for k in ("title", "stats", "items"))

def highlights_html(c):
    """Wins Cassie adds to the contact: a headline, a few big numbers, and a short list."""
    if not highlights_ok(c): return ""
    h = c["highlights"]
    stats = [s for s in (h.get("stats") or []) if isinstance(s, dict) and s.get("value")]
    items = [i for i in (h.get("items") or []) if isinstance(i, str) and i.strip()]
    out = ['<section class="hp full hi" id="highlights"><h2>Highlights' + (f'<small>{e(h.get("asof"))}</small>' if h.get("asof") else "") + '</h2>']
    if h.get("title"): out.append(f'<p class="ht">{e(h["title"])}</p>')
    if h.get("subtitle"): out.append(f'<p class="hk">{e(h["subtitle"])}</p>')
    if stats: out.append('<div class="stats">' + "".join(f'<div><b>{e(s["value"])}</b><span>{e(s.get("label"))}</span></div>' for s in stats) + "</div>")
    if items: out.append("<ul>" + "".join(f"<li><span>{e(i)}</span></li>" for i in items) + "</ul>")
    return "".join(out) + "</section>"

def client_html(c, rels, today, hist):
    name = c.get("name") or "Client"
    st = c.get("stats") or {}
    nxt = next((r for r in rels if not pdate(r.get("date")) or pdate(r.get("date")) >= today), None)
    side = [f'<nav id="side" aria-label="Page sections"><div class="ws"><i>C</i>Cassie Not Cassie</div>',
            '<a href="#dash">Dashboard</a><a href="#numbers">Numbers</a>' + ('<a href="#highlights">Highlights</a>' if highlights_ok(c) else '')]
    if rels:
        side.append('<p class="sh">Releases</p>' + "".join(f'<a class="sub" href="#rel-{i}">{e(r.get("title"))}</a>' for i, r in enumerate(rels)))
    side.append("</nav>")
    tick = " &nbsp;|&nbsp; ".join(e(w) for w in [name, "Numbers", "Releases", "Tasks", "Content calendar", "Goals"] * 5)
    body = side + ['<div id="scrim"></div>',
        f'<header><div class="cover"><button id="menuBtn" type="button" aria-label="Open menu">☰</button><div class="tick" aria-hidden="true"> {tick} &nbsp;|&nbsp;</div></div>',
        f'<div class="wrap top"><h1>{e(name)}</h1><p>Your page from Cassie · Updated {e(fmt(today))}</p></div></header><main class="wrap"><div class="hgrid" id="dash">']
    # Next release
    if nxt:
        tasks = nxt.get("tasks") or []; done = sum(1 for t in tasks if t.get("done")); pct = round(done / len(tasks) * 100) if tasks else 0
        d = pdate(nxt.get("date")); n = (d - today).days if d else None
        body.append(f'<section class="hp dark"><p class="hk">Next release</p><a class="ht" href="#rel-{rels.index(nxt)}">{e(nxt.get("title"))}</a>'
                    f'<div class="hrow"><div><p class="hnum">{n if d else "—"}</p><span>{("day to go" if n == 1 else "days to go") if d else "Date to be set"}</span></div>'
                    f'<div><p class="hnum">{pct}%</p><span>{done} of {len(tasks)} tasks done</span></div></div><div class="prog inv"><i style="width:{pct}%"></i></div></section>')
    else:
        body.append('<section class="hp dark"><p class="hk">Next release</p><p class="ht">Coming soon</p><p class="hk">Release plans show up here as soon as we start one.</p></section>')
    # Numbers
    series = {k: sorted((pdate(dd), v[k]) for dd, v in hist.items() if pdate(dd) and v.get(k) is not None) for k, _ in STATS}
    cells = []
    for k, label in STATS:
        if not (st.get(k) or "").strip(): continue
        sr = [p for p in series[k] if p[0] >= today - datetime.timedelta(days=30)]
        up = f'<em>+{short(sr[-1][1] - sr[0][1])} this month</em>' if len(sr) > 1 and sr[-1][1] > sr[0][1] else ""
        cells.append(f'<div><b>{e(st.get(k))}</b><span>{e(label)}</span>{up}</div>')
    asof = fmt(pdate(st.get("asof"))) or st.get("asof") or ""
    body.append(f'<section class="hp span2" id="numbers"><h2>Numbers<small>{"As of " + e(asof) if asof else ""}</small></h2>'
                + (f'<div class="stats">{"".join(cells)}</div>' if cells else '<p class="wait">Numbers will show here soon.</p>') + '</section>')
    body.append(highlights_html(c))
    charts = [chart(label, series[k]) for k, label in STATS if series[k]]
    if charts:
        body.append(f'<section class="hp full"><h2>Growth<small>Updated daily</small></h2><div class="charts">{"".join(charts)}</div></section>')
    # This week's posts and open tasks
    week = sorted([(p, r) for r in rels for p in (r.get("posts") or []) if pdate(p.get("date")) and today <= pdate(p.get("date")) <= today + datetime.timedelta(days=7)], key=lambda x: x[0]["date"])
    body.append('<section class="hp"><h2>This week’s posts</h2>' + ('<ul class="hl">' + "".join(
        f'<li><span class="hday">{e(fmt(pdate(p["date"])).rsplit(",",1)[0])}</span><span>{e(p.get("text") or "Post")}<br><small>{e(p.get("platform") or "")}{" · " + e(r.get("title")) if len(rels) > 1 else ""}</small></span></li>'
        for p, r in week[:8]) + "</ul>" if week else '<p class="wait">Nothing scheduled this week.</p>') + "</section>")
    open_t = [(t, r) for r in rels for t in (r.get("tasks") or []) if not t.get("done")]
    body.append(f'<section class="hp"><h2>Up next<small>{len(open_t)} open</small></h2>' + ('<ul class="hl">' + "".join(
        f'<li><span class="ck"></span><span>{e(t.get("text") or "Untitled task")}</span></li>' for t, r in open_t[:8]) + "</ul>"
        if open_t else '<p class="wait">All caught up.</p>') + "</section>")
    pl = profile_links(c)
    if pl:
        body.append('<section class="hp"><h2>Your links</h2><div class="links">' + "".join(f'<a href="{e(u)}" target="_blank" rel="noopener">{e(n)} ↗</a>' for n, u in pl) + "</div></section>")
    body.append("</div>")
    if rels:
        body.append('<p class="sec">Releases</p>' + "".join(release_html(r, i, today) for i, r in enumerate(rels)))
    body.append('<footer>Questions? Message Cassie.</footer></main>')
    return page(f"{name} · Client page", "".join(body), JS)

def record(history, cid, c, today):
    """Keep one row of numbers per day per client, so the growth charts build up."""
    st = c.get("stats") or {}
    day = st.get("asof") if pdate(st.get("asof")) else today.isoformat()
    row = {k: num(st.get(k)) for k, _ in STATS if num(st.get(k)) is not None}
    h = history.setdefault(cid, {})
    if row: h[day] = row
    return h

def main():
    contacts, releases = load(sys.argv[1]), load(sys.argv[2])
    today = datetime.date.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 else datetime.date.today()
    links = json.load(open(LINKS)) if os.path.exists(LINKS) else {}
    history = json.load(open(HIST)) if os.path.exists(HIST) else {}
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
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(client_html(c, upcoming, today, record(history, cid, c, today)))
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
    json.dump(history, open(HIST, "w"), indent=1, sort_keys=True)
    for cid, v in links.items():
        if not v.get("removed"): print(f'{v["name"]}: /{v["path"]}/')

if __name__ == "__main__": main()
