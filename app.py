#!/usr/bin/env python3
"""Peka AI blog — blog.peka.ai.id. Spec-sheet aesthetic mirroring peka.ai.id."""
import hashlib
import html
import json
import os
import re
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

from flask import Flask, Response, abort, redirect, request, send_from_directory

SITE = "https://blog.peka.ai.id"

WIB = timezone(timedelta(hours=7))

def wib_now():
    return datetime.now(WIB).strftime("%Y-%m-%d %H:%M:%S")

def wib_hour_ago():
    return (datetime.now(WIB) - timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")

BASE = os.path.dirname(os.path.abspath(__file__))
BLOG_DIR = "/home/hatch/workspace/peka-content/blog"
IMG_DIR = "/home/hatch/workspace/peka-content/images"
DB = os.path.join(BASE, "comments.db")
VIEWS_DB = os.path.join(BASE, "views.db")

app = Flask(__name__)

SLUG_RE = re.compile(r"^[a-z0-9-]{1,80}$")
FILE_RE = re.compile(r"^[A-Za-z0-9._-]{1,80}$")

CSS = """
:root{
  --bg:#f3f3f0; --fg:#111111; --muted:#5c5c5a; --line:#d6d6d2;
  --accent:#ffd60a; --neu:#b8b8b4; --radius:2px;
  --font:"Inter Tight",system-ui,-apple-system,"Segoe UI",sans-serif;
  --mono:ui-monospace,"SF Mono","Cascadia Mono",Menlo,Consolas,monospace;
  --frame-w:1120px; --gutter:28px;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font-family:var(--font);font-size:16px;line-height:1.6;-webkit-font-smoothing:antialiased}
h1,h2,h3{margin:0;font-weight:500;line-height:1.02;letter-spacing:-0.04em}
h1{font-size:clamp(2.4rem,6vw,4.5rem)}
h2{font-size:clamp(1.5rem,3.5vw,2.4rem)}
p{margin:0 0 1em}
a{color:inherit}
.mono{font-family:var(--mono);font-size:.75rem;text-transform:uppercase;letter-spacing:.04em}
.muted{color:var(--muted)}
.frame{width:min(100%,var(--frame-w));margin:0 auto;border-left:1px solid var(--line);border-right:1px solid var(--line)}
.nav{position:sticky;top:0;z-index:50;background:var(--bg);border-bottom:1px solid var(--line)}
.nav-inner{display:flex;align-items:center;gap:20px;height:60px;padding:0 var(--gutter)}
.brand{display:inline-flex;align-items:center;gap:10px;font-weight:600;letter-spacing:-0.03em;text-decoration:none;font-size:1.05rem}
.brand .logo{width:30px;height:30px;border-radius:50%;border:1px solid var(--line);background:#111}
.nav-links{margin-left:auto;display:flex;gap:18px;align-items:center}
.nav-links a{text-decoration:none;font-size:.9rem;color:var(--muted)}
.nav-links a:hover{color:var(--fg)}
.btn-site{display:inline-flex;align-items:center;min-height:38px;padding:0 16px;background:var(--accent);color:var(--fg)!important;border:1px solid var(--fg);border-radius:var(--radius);font-weight:600;font-size:.85rem!important}
.btn-site:hover{background:var(--fg);color:var(--bg)!important}
.block{padding:56px var(--gutter);border-bottom:1px solid var(--line);position:relative}
.eyebrow{display:flex;align-items:center;gap:10px;color:var(--muted);margin-bottom:18px}
.eyebrow .tick{width:8px;height:8px;background:var(--accent);border:1px solid var(--fg)}
.lead{font-size:1.15rem;max-width:60ch;color:var(--muted);margin-top:16px}
.btn{display:inline-flex;align-items:center;gap:10px;min-height:44px;padding:0 20px;background:var(--fg);color:var(--bg);border:1px solid var(--fg);border-radius:var(--radius);font:inherit;font-weight:500;font-size:.95rem;text-decoration:none;cursor:pointer}
.btn:hover{background:transparent;color:var(--fg)}
.postrow{display:grid;grid-template-columns:64px 1fr 200px;gap:20px;align-items:center;padding:26px 0;border-bottom:1px solid var(--line);text-decoration:none}
.postrow:hover .ptitle{text-decoration:underline;text-underline-offset:4px}
.pnum{font-family:var(--mono);font-size:.85rem;color:var(--muted)}
.ptitle{display:block;font-size:1.5rem;letter-spacing:-0.03em;font-weight:500;margin:6px 0}
.pexcerpt{display:block;color:var(--muted);font-size:.95rem}
.pthumb{width:200px;height:120px;object-fit:cover;border:1px solid var(--line);border-radius:var(--radius);background:#fff}
.cover{width:100%;height:auto;display:block;border:1px solid var(--line);border-radius:var(--radius);margin:28px 0;background:#fff}
.slider{position:relative;border:1px solid var(--line);border-radius:var(--radius);margin:28px 0;background:#fff;overflow:hidden}
.strack{display:flex;transition:transform .38s ease}
.strack img{flex:0 0 100%;width:100%;height:auto;display:block}
.sbtn{position:absolute;top:50%;transform:translateY(-50%);background:none;border:0;color:#fff;font-size:2.6rem;line-height:1;cursor:pointer;padding:10px 14px;text-shadow:0 1px 6px rgba(0,0,0,.55);z-index:2}
.sbtn.prev{left:2px}
.sbtn.next{right:2px}
.sbtn:hover{opacity:.75}
.scounter{position:absolute;top:12px;right:12px;background:var(--fg);color:#fff;font-family:var(--mono);font-size:.72rem;padding:5px 10px;border-radius:var(--radius);z-index:2}
.sdots{position:absolute;left:0;right:0;bottom:12px;display:flex;gap:7px;justify-content:center;z-index:2}
.sdots button{width:11px;height:11px;border-radius:50%;border:1px solid var(--fg);background:#fff;padding:0;cursor:pointer}
.sdots button.on{background:var(--accent)}
.body{font-size:1.08rem;max-width:68ch}
.body p{margin-bottom:1.1em}
.links-row{display:flex;flex-wrap:wrap;gap:12px;margin-top:28px}
.tag{display:inline-block;padding:6px 12px;border:1px solid var(--fg);border-radius:var(--radius);font-family:var(--mono);font-size:.72rem;text-transform:uppercase;letter-spacing:.04em;text-decoration:none;background:var(--accent)}
.tag.ghost{background:transparent}
.cmt{border:1px solid var(--line);border-radius:var(--radius);padding:16px 18px;margin-bottom:12px;background:#fff}
.cmt-head{display:flex;gap:12px;align-items:baseline;margin-bottom:6px}
.cmt-name{font-weight:600}
.cmt-date{font-family:var(--mono);font-size:.7rem;color:var(--muted);text-transform:uppercase}
form.cform{display:grid;gap:12px;max-width:560px;margin-top:20px}
input,textarea{font:inherit;padding:12px 14px;border:1px solid var(--fg);border-radius:var(--radius);background:#fff;color:var(--fg);width:100%}
textarea{min-height:120px;resize:vertical}
.hp{position:absolute;left:-9999px;top:-9999px}
.footer{padding:36px var(--gutter);display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;color:var(--muted)}
.back{display:inline-block;margin-bottom:16px;text-decoration:none;font-size:.78rem;color:var(--muted)}
.back:hover{color:var(--fg);text-decoration:underline;text-underline-offset:4px}
.rate{border:1px solid var(--line);border-radius:var(--radius);background:#fff;padding:20px 22px;margin-top:28px}
.rate-top{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:10px}
.stars{display:flex;gap:4px}
.stars button{background:none;border:0;padding:8px;cursor:pointer;line-height:0;min-width:44px;min-height:44px}
.stars button:disabled{cursor:default}
.stars svg{width:28px;height:28px;stroke:var(--fg);stroke-width:1.4}
.stars button.on svg{fill:var(--accent)}
.stars button:not(.on) svg{fill:none}
.rate-info{font-size:.72rem}
.byline{display:flex;align-items:center;gap:10px;margin:16px 0 0;color:var(--muted);font-size:.82rem;flex-wrap:wrap}
.byline img{width:26px;height:26px;border-radius:50%;border:1px solid var(--line)}
.tagrow{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 18px}
.share-row{display:flex;flex-wrap:wrap;gap:10px;margin-top:26px;align-items:center}
.share-row button{font:inherit;cursor:pointer}
.pnnav{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:26px}
.pnnav a{border:1px solid var(--line);border-radius:var(--radius);background:#fff;padding:14px 16px;text-decoration:none;display:block;color:inherit}
.pnnav a:hover{border-color:var(--fg)}
.pnnav .pn-k{font-size:.68rem}
.pnnav .pn-t{display:block;font-weight:600;margin-top:4px;line-height:1.35;font-size:.95rem}
.pnnav .next{text-align:right}
.featured{display:grid;grid-template-columns:1.1fr 1fr;gap:26px;align-items:center;padding:6px 0 30px;text-decoration:none;color:inherit}
.featured:hover .ptitle{text-decoration:underline;text-underline-offset:4px}
.featured .ptitle{font-size:2rem}
.featured img{width:100%;aspect-ratio:16/10;object-fit:cover;border:1px solid var(--line);border-radius:var(--radius);background:#fff}
.tagfilter{display:flex;flex-wrap:nowrap;gap:8px;margin-bottom:6px;overflow-x:auto;padding-bottom:6px;scrollbar-width:thin}.tagfilter .tag{white-space:nowrap;flex:0 0 auto}.tagmore{position:relative;flex:0 0 auto}.tagmore summary{list-style:none;cursor:pointer}.tagmore summary::-webkit-details-marker{display:none}.tagmenu{position:absolute;right:0;top:calc(100% + 6px);z-index:20;display:flex;flex-wrap:wrap;gap:8px;width:min(420px,80vw);padding:12px;background:#fff;border:1px solid var(--fg);border-radius:var(--radius);box-shadow:0 12px 30px rgba(0,0,0,.18)}
@media(max-width:680px){
  .featured{grid-template-columns:1fr;gap:14px}
  .featured .ptitle{font-size:1.6rem}
  .pnnav{grid-template-columns:1fr}
}
@media(max-width:680px){
  .postrow{grid-template-columns:44px 1fr}
  .pthumb{display:none}
  section.block{padding:36px var(--gutter)}
  .nav-links a.hide-m{display:none}
  .nav-links{gap:14px}
  .brand{font-size:.95rem}
}
#progress{position:fixed;top:0;left:0;height:3px;width:0;background:var(--accent);z-index:200}
.toc{border:1px solid var(--line);border-radius:var(--radius);background:#fff;padding:18px 22px;margin:26px 0;max-width:68ch}
.toc p{margin:0 0 10px}
.toc ol{margin:0;padding-left:20px}
.toc li{margin:5px 0}
.toc a{text-decoration:none;color:var(--muted)}
.toc a:hover{color:var(--fg);text-decoration:underline;text-underline-offset:3px}
.toc a.on{color:var(--fg);font-weight:600}
.body h2,.body h3{scroll-margin-top:84px}
.body code{font-family:var(--mono);font-size:.86em;background:#e7e7e1;border:1px solid var(--line);border-radius:var(--radius);padding:.08em .35em}
.term{background:#111;border:1px solid #111;border-radius:6px;margin:22px 0;overflow:hidden;max-width:68ch}
.term-bar{display:flex;align-items:center;gap:10px;background:#1c1c1c;padding:9px 12px;border-bottom:1px solid #2c2c2c}
.tdots{display:inline-flex;gap:7px}
.tdots i{width:11px;height:11px;border-radius:50%;display:block}
.tdots i:nth-child(1){background:#ff5f57}
.tdots i:nth-child(2){background:#febc2e}
.tdots i:nth-child(3){background:#28c840}
.tlabel{font-family:var(--mono);font-size:.72rem;color:#9a9a94;text-transform:uppercase;letter-spacing:.05em}
.tcopy{margin-left:auto;font-family:var(--mono);font-size:.72rem;text-transform:uppercase;letter-spacing:.05em;background:var(--accent);color:#111;border:1px solid var(--accent);border-radius:var(--radius);padding:5px 12px;cursor:pointer}
.tcopy:hover{background:transparent;color:var(--accent)}
.term pre{margin:0;padding:18px 20px;overflow-x:auto;background:#111}
.term pre code{font-family:var(--mono);font-size:.9rem;line-height:1.6;color:#e8e8e8;background:none;border:0;padding:0;white-space:pre}
.search{display:flex;gap:10px;margin:0 0 18px;max-width:560px}
.search input{flex:1}
.search button{white-space:nowrap}
#toTop{position:fixed;right:18px;bottom:18px;width:44px;height:44px;display:none;align-items:center;justify-content:center;background:var(--accent);color:#111;border:1px solid #111;border-radius:var(--radius);font-size:1.15rem;cursor:pointer;z-index:150}
#toTop.show{display:flex}
.lightbox{position:fixed;inset:0;background:rgba(10,10,10,.92);display:none;align-items:center;justify-content:center;z-index:300;cursor:zoom-out;padding:24px}
.lightbox.open{display:flex}
.lightbox img{max-width:100%;max-height:100%;border:1px solid #333}
.body img{cursor:zoom-in}
#themebtn{background:none;border:1px solid var(--line);border-radius:var(--radius);color:var(--muted);font-family:var(--mono);font-size:.72rem;text-transform:uppercase;letter-spacing:.04em;padding:8px 12px;cursor:pointer}
#themebtn:hover{color:var(--fg);border-color:var(--fg)}
:root[data-theme="dark"]{--bg:#131311;--fg:#f0f0ec;--muted:#a3a3a0;--line:#2e2e2c}
:root[data-theme="dark"] .cmt,:root[data-theme="dark"] .rate,:root[data-theme="dark"] .toc,:root[data-theme="dark"] .pnnav a{background:#1b1b19}
:root[data-theme="dark"] input,:root[data-theme="dark"] textarea{background:#1b1b19;color:var(--fg);border-color:var(--muted)}
:root[data-theme="dark"] .body code{background:#26261f}
:root[data-theme="dark"] .pthumb,:root[data-theme="dark"] .cover,:root[data-theme="dark"] .slider,:root[data-theme="dark"] .featured img{background:#1b1b19}
:root[data-theme="dark"] .brand .logo{background:#f3f3f0}

/* Anime card 2027 hero */
.hero-anime{background:#ffd030;overflow:hidden;min-height:420px;display:flex;align-items:center;padding-top:48px;padding-bottom:0}
.hero-anime::before{content:"";position:absolute;right:-120px;bottom:-220px;width:560px;height:560px;background:#fff7e0;border-radius:50%}
.hero-anime::after{content:"";position:absolute;inset:0;background-image:radial-gradient(rgba(0,0,0,.14) 1.5px,transparent 1.6px);background-size:26px 26px;pointer-events:none}
.hero-copy{position:relative;z-index:2;max-width:62%;padding-bottom:48px}
.hero-copy h1{font-weight:800}
.hero-copy .lead{color:#222}
.hero-character{position:absolute;right:0;bottom:0;z-index:1;height:min(460px,100%);width:auto;max-width:38%;object-fit:contain;object-position:bottom right}
.nav{background:#ffd030}
@media(max-width:680px){.hero-anime{min-height:340px}.hero-copy{max-width:64%}.hero-character{max-width:42%}}
"""

def db():
    c = sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS comments(
      id INTEGER PRIMARY KEY AUTOINCREMENT, slug TEXT NOT NULL,
      name TEXT NOT NULL, body TEXT NOT NULL, ip TEXT, created_at TEXT NOT NULL)""")
    c.execute("CREATE INDEX IF NOT EXISTS idx_cslug ON comments(slug)")
    c.execute("""CREATE TABLE IF NOT EXISTS ratings(
      slug TEXT NOT NULL, ip TEXT NOT NULL, stars INTEGER NOT NULL,
      created_at TEXT NOT NULL, PRIMARY KEY (slug, ip))""")
    return c

def views_db():
    """View counter DB, mirroring blog.ramadanadipa.com: unique visitors
    per day per article. IPs are stored only as SHA-256 hashes, never raw."""
    c = sqlite3.connect(VIEWS_DB, timeout=10)
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("""CREATE TABLE IF NOT EXISTS views(
        slug TEXT PRIMARY KEY, count INTEGER NOT NULL DEFAULT 0)""")
    c.execute("""CREATE TABLE IF NOT EXISTS hits(
        slug TEXT, ip_hash TEXT, day TEXT,
        PRIMARY KEY (slug, ip_hash, day))""")
    return c

def record_hit(slug, ip):
    if not SLUG_RE.match(slug) or not get_post(slug):
        return None
    ip_hash = hashlib.sha256(ip.encode()).hexdigest()[:32]
    today = datetime.now(WIB).strftime("%Y-%m-%d")
    c = views_db()
    try:
        cur = c.execute(
            "INSERT OR IGNORE INTO hits(slug, ip_hash, day) VALUES (?,?,?)",
            (slug, ip_hash, today))
        if cur.rowcount:
            c.execute(
                "INSERT INTO views(slug, count) VALUES (?,1) "
                "ON CONFLICT(slug) DO UPDATE SET count = count + 1",
                (slug,))
            c.commit()
        row = c.execute("SELECT count FROM views WHERE slug=?", (slug,)).fetchone()
        return row[0] if row else 0
    finally:
        c.close()

def get_views(slugs):
    clean = [s for s in slugs if SLUG_RE.match(s)][:50]
    if not clean:
        return {}
    c = views_db()
    try:
        rows = c.execute(
            f"SELECT slug, count FROM views WHERE slug IN ({','.join('?' * len(clean))})",
            clean).fetchall()
        out = {s: 0 for s in clean}
        out.update({s: n for s, n in rows})
        return out
    finally:
        c.close()

def client_ip():
    return request.headers.get("X-Forwarded-For", request.remote_addr or "").split(",")[0].strip()

BULAN = ["", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
         "Juli", "Agustus", "September", "Oktober", "November", "Desember"]

def fmt_date(d):
    """'2026-10-18' -> '18 Oktober 2026' (no dashes, human readable)."""
    try:
        y, m, dd = str(d).split("-")
        return f"{int(dd)} {BULAN[int(m)]} {y}"
    except (ValueError, AttributeError, IndexError):
        return d or ""

def rating_stats(c, slug, ip):
    row = c.execute("SELECT AVG(stars), COUNT(*) FROM ratings WHERE slug=?", (slug,)).fetchone()
    mine = c.execute("SELECT stars FROM ratings WHERE slug=? AND ip=?", (slug, ip)).fetchone()
    avg = round(row[0], 1) if row[0] else 0
    return avg, row[1], (mine[0] if mine else 0)

def rating_map():
    c = db()
    rows = c.execute("SELECT slug, AVG(stars), COUNT(*) FROM ratings GROUP BY slug").fetchall()
    c.close()
    return {s: (round(a, 1), n) for s, a, n in rows}

TAG_RE = re.compile(r"^[a-zA-Z0-9 ]{1,24}$")

def post_tags(p):
    tags = []
    for t in (p.get("tags") or []):
        t = str(t).strip()
        if t and TAG_RE.match(t) and t not in tags:
            tags.append(t)
    return tags

def all_tags(posts):
    seen = []
    for p in posts:
        for t in post_tags(p):
            if t not in seen:
                seen.append(t)
    return seen

def reading_time(p):
    text = re.sub(r"<[^>]+>", " ", p.get("body_html", ""))
    words = len(re.findall(r"\S+", text))
    return max(1, round(words / 200))

def cover_img(p, cls):
    img = p.get("image", "")
    if FILE_RE.match(img):
        return f'<img class="{cls}" src="/covers/{img}" alt="{html.escape(p.get("title", ""))}" loading="lazy">'
    return ""

def gallery(p):
    """Post header media: slider when the post JSON carries images[], else the
    single cover. Images render full-width at natural aspect (never cropped)."""
    imgs = p.get("images")
    if not isinstance(imgs, list):
        imgs = []
    imgs = [i for i in imgs if isinstance(i, str) and FILE_RE.match(i)]
    main = p.get("image", "")
    if main and FILE_RE.match(main) and main not in imgs:
        imgs.insert(0, main)
    if len(imgs) <= 1:
        return cover_img(p, "cover")
    title = html.escape(p.get("title", ""))
    slides = "".join(f'<img src="/covers/{i}" alt="{title}" loading="lazy">' for i in imgs)
    dots = "".join(
        f'<button type="button" aria-label="Gambar {k + 1}" class="{"on" if k == 0 else ""}"></button>'
        for k in range(len(imgs)))
    return f"""<div class="slider"><div class="strack">{slides}</div>
<button type="button" class="sbtn prev" aria-label="Gambar sebelumnya">&#8249;</button>
<button type="button" class="sbtn next" aria-label="Gambar berikutnya">&#8250;</button>
<span class="scounter">1 / {len(imgs)}</span>
<div class="sdots">{dots}</div></div>
<script>(function(){{var s=document.querySelector('.slider');if(!s)return;
var track=s.querySelector('.strack'),n=track.children.length,i=0;
var cnt=s.querySelector('.scounter'),dots=s.querySelectorAll('.sdots button');
function go(j){{i=(j+n)%n;track.style.transform='translateX(-'+(i*100)+'%)';cnt.textContent=(i+1)+' / '+n;dots.forEach(function(d,k){{d.classList.toggle('on',k===i);}});}}
s.querySelector('.prev').addEventListener('click',function(){{go(i-1);}});
s.querySelector('.next').addEventListener('click',function(){{go(i+1);}});
dots.forEach(function(d,k){{d.addEventListener('click',function(){{go(k);}});}});
var sx=null;s.addEventListener('touchstart',function(e){{sx=e.touches[0].clientX;}},{{passive:true}});
s.addEventListener('touchend',function(e){{if(sx===null)return;var dx=e.changedTouches[0].clientX-sx;if(Math.abs(dx)>42)go(i+(dx<0?1:-1));sx=null;}},{{passive:true}});
document.addEventListener('keydown',function(e){{if(e.key==='ArrowLeft')go(i-1);if(e.key==='ArrowRight')go(i+1);}});
}})();</script>"""

PRE_RE = re.compile(r"<pre([^>]*)>(.*?)</pre>", re.S | re.I)
CODE_RE = re.compile(r"^<code([^>]*)>(.*)</code>$", re.S | re.I)
HEAD_RE = re.compile(r"<h([23])(\s[^>]*)?>(.*?)</h\1>", re.S | re.I)


def _term(m):
    """Wrap one <pre> block in terminal chrome: window bar, language label,
    copy button (wired up in /static/blog.js)."""
    attrs, inner = m.group(1) or "", m.group(2).strip()
    lang = ""
    lm = re.search(r'data-lang="([\w-]+)"', attrs) or re.search(r"language-([\w-]+)", attrs)
    if lm:
        lang = lm.group(1)
    cm = CODE_RE.match(inner)
    if cm:
        lm2 = re.search(r"language-([\w-]+)", cm.group(1))
        if lm2:
            lang = lm2.group(1)
        code = cm.group(2)
    else:
        code = inner
    label = html.escape(lang) if lang else "terminal"
    cls = f' class="language-{html.escape(lang)}"' if lang else ""
    return (f'<div class="term"><div class="term-bar"><span class="tdots"><i></i><i></i><i></i></span>'
            f'<span class="tlabel">{label}</span>'
            f'<button type="button" class="tcopy">salin</button></div>'
            f"<pre><code{cls}>{code}</code></pre></div>")


def enhance_body(raw):
    """Server-side article enhancements: heading ids + table of contents,
    terminal-style code blocks. Returns (html, toc_html)."""
    toc = []
    seen = {}

    def _head(m):
        lvl, attrs, inner = m.group(1), m.group(2) or "", m.group(3)
        text = re.sub(r"<[^>]+>", "", inner).strip()
        if not text:
            return m.group(0)
        im = re.search(r'id="([^"]+)"', attrs)
        if im:
            hid = im.group(1)
        else:
            base = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48] or "bagian"
            seen[base] = seen.get(base, 0) + 1
            hid = base if seen[base] == 1 else f"{base}-{seen[base]}"
            attrs = attrs + f' id="{hid}"'
        toc.append((int(lvl), hid, text))
        return f"<h{lvl}{attrs}>{inner}</h{lvl}>"

    out = HEAD_RE.sub(_head, raw)
    out = PRE_RE.sub(_term, out)
    toc_html = ""
    if len(toc) >= 3:
        items = "".join(
            f'<li style="margin-left:{(lvl - 2) * 16}px"><a href="#{hid}" data-toc="{hid}">{html.escape(text)}</a></li>'
            for lvl, hid, text in toc)
        toc_html = (f'<nav class="toc"><p class="mono muted">daftar isi</p>'
                    f"<ol>{items}</ol></nav>")
    return out, toc_html


def load_posts():
    posts = []
    if not os.path.isdir(BLOG_DIR):
        return posts
    for fn in os.listdir(BLOG_DIR):
        if not fn.endswith(".json"):
            continue
        try:
            with open(os.path.join(BLOG_DIR, fn), encoding="utf-8") as f:
                p = json.load(f)
            if SLUG_RE.match(p.get("slug", "")):
                posts.append(p)
        except (OSError, ValueError):
            continue
    posts.sort(key=lambda p: p.get("datetime", ""), reverse=True)
    return posts

def get_post(slug):
    for p in load_posts():
        if p["slug"] == slug:
            return p
    return None

def seo_head(p=None):
    """Per-page SEO: description, canonical, Open Graph, Twitter card, JSON-LD."""
    if p:
        title = p.get("title", "")
        desc = p.get("excerpt", "")
        url = f"{SITE}/p/{p['slug']}"
        img = p.get("image", "")
        img_url = f"{SITE}/covers/{img}" if FILE_RE.match(img) else f"{SITE}/static/logo.png"
        iso = (p.get("datetime") or p.get("date") or "")[:10]
        ld = {
            "@context": "https://schema.org",
            "@type": "BlogPosting",
            "headline": title,
            "description": desc,
            "image": img_url,
            "url": url,
            "datePublished": iso,
            "inLanguage": "id",
            "author": {"@type": "Organization", "name": "Peka AI", "url": "https://peka.ai.id"},
            "publisher": {"@type": "Organization", "name": "Peka AI", "url": "https://peka.ai.id",
                          "logo": {"@type": "ImageObject", "url": f"{SITE}/static/logo.png"}},
        }
        return "\n".join([
            f'<meta name="description" content="{html.escape(desc)}">',
            f'<link rel="canonical" href="{url}">',
            '<meta property="og:type" content="article">',
            '<meta property="og:site_name" content="Peka AI Blog">',
            f'<meta property="og:title" content="{html.escape(title)}">',
            f'<meta property="og:description" content="{html.escape(desc)}">',
            f'<meta property="og:url" content="{url}">',
            f'<meta property="og:image" content="{img_url}">',
            f'<meta property="article:published_time" content="{iso}">',
            '<meta name="twitter:card" content="summary_large_image">',
            f'<meta name="twitter:title" content="{html.escape(title)}">',
            f'<meta name="twitter:description" content="{html.escape(desc)}">',
            f'<meta name="twitter:image" content="{img_url}">',
            f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>',
        ])
    desc = "Arsip tulisan Peka AI: info AI terbaru, tools, project, dan info bansos."
    return "\n".join([
        f'<meta name="description" content="{desc}">',
        f'<link rel="canonical" href="{SITE}/">',
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="Peka AI Blog">',
        '<meta property="og:title" content="Peka AI Blog">',
        f'<meta property="og:description" content="{desc}">',
        f'<meta property="og:url" content="{SITE}/">',
        f'<meta property="og:image" content="{SITE}/static/logo.png">',
    ])

CHATBOT_WIDGET = """<style>
.chatbot-panel{position:fixed;left:20px;bottom:20px;z-index:90;width:min(calc(100% - 40px),380px);height:min(560px,calc(100vh - 40px));display:flex;flex-direction:column;background:#fff;color:#111;border:1px solid #111;border-radius:2px;box-shadow:8px 8px 0 rgba(17,17,17,.9);transform:translateX(calc(-100% - 40px));visibility:hidden;transition:transform .32s ease,visibility 0s linear .32s;font-family:"Inter Tight","Inter",-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif}
.chatbot-panel.open{transform:translateX(0);visibility:visible;transition:transform .32s ease}
.chatbot-head{display:flex;align-items:center;gap:12px;padding:16px 16px 12px;border-bottom:1px solid #d6d6d2}
.chatbot-tile{flex:none;width:40px;height:40px;display:grid;place-items:center;background:#ffd60a;border:1px solid #111;border-radius:2px;color:#111}
.chatbot-tile svg{width:22px;height:22px}
.chatbot-head-text{flex:1;min-width:0;display:flex;flex-direction:column}
.chatbot-head-text strong{font-size:1rem;letter-spacing:-.02em}
.chatbot-head-text span{font-size:.75rem;color:#5c5c5a}
.chatbot-close{flex:none;width:36px;height:36px;display:grid;place-items:center;background:transparent;border:1px solid #d6d6d2;border-radius:2px;font-size:1.25rem;line-height:1;color:#111;cursor:pointer}
.chatbot-close:hover{background:#f3f3f0}
.chatbot-list{flex:1;overflow-y:auto;display:flex;flex-direction:column;gap:10px;padding:16px}
.chatbot-msg{max-width:85%;padding:10px 12px;border-radius:2px;font-size:.9375rem;line-height:1.5;white-space:pre-wrap;word-break:break-word}
.chatbot-msg.assistant{align-self:flex-start;background:#f3f3f0;border:1px solid #d6d6d2}
.chatbot-msg.user{align-self:flex-end;background:#111;color:#fff}
.chatbot-msg.typing{display:flex;gap:5px;align-items:center;padding:14px 12px}
.chatbot-msg.typing span{width:7px;height:7px;border-radius:50%;background:#5c5c5a;animation:chatbot-blink 1.2s infinite}
.chatbot-msg.typing span:nth-child(2){animation-delay:.2s}
.chatbot-msg.typing span:nth-child(3){animation-delay:.4s}
@keyframes chatbot-blink{0%,80%,100%{opacity:.25}40%{opacity:1}}
.chatbot-chips{display:flex;flex-wrap:wrap;gap:8px;padding:0 16px 12px}
.chatbot-chips button{padding:7px 12px;background:transparent;border:1px solid #111;border-radius:999px;font:inherit;font-size:.8125rem;color:#111;cursor:pointer}
.chatbot-chips button:hover:not(:disabled){background:#ffd60a}
.chatbot-chips button:disabled{opacity:.5;cursor:wait}
.chatbot-form{display:flex;gap:8px;padding:12px 16px 16px;border-top:1px solid #d6d6d2}
.chatbot-form input{flex:1;min-width:0;padding:10px 12px;border:1px solid #111;border-radius:2px;font:inherit;font-size:.9375rem;background:#fff;color:#111}
.chatbot-form input:disabled{opacity:.6}
.chatbot-form button[type=submit]{flex:none;width:44px;height:44px;display:grid;place-items:center;background:#111;color:#fff;border:1px solid #111;border-radius:2px;cursor:pointer}
.chatbot-form button[type=submit]:hover:not(:disabled){background:#ffd60a;color:#111}
.chatbot-form button[type=submit]:disabled{opacity:.5;cursor:wait}
.chatbot-form button[type=submit] svg{width:20px;height:20px;fill:currentColor}
.chatbot-fab{position:fixed;left:20px;bottom:20px;z-index:80;width:54px;height:54px;display:grid;place-items:center;background:#111;color:#ffd60a;border:1px solid #111;border-radius:2px;box-shadow:4px 4px 0 rgba(17,17,17,.25);cursor:pointer;transition:opacity .2s ease,visibility 0s}
.chatbot-fab:hover{background:#ffd60a;color:#111}
.chatbot-fab.hidden{opacity:0;visibility:hidden;pointer-events:none}
.chatbot-fab svg{width:26px;height:26px}
@media(max-width:640px){.chatbot-panel{left:14px;bottom:14px;height:min(600px,calc(100vh - 28px))}.chatbot-fab{left:14px;bottom:14px}}
</style>
<div class="chatbot-panel" id="chatbot-panel" role="dialog" aria-label="Chat Peka" aria-hidden="true">
  <div class="chatbot-head">
    <span class="chatbot-tile" aria-hidden="true"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.4" y="10.6" width="1.6" height="4.2" rx="0.8" fill="#111"/><rect x="19" y="10.6" width="1.6" height="4.2" rx="0.8" fill="#111"/><line x1="12" y1="6.2" x2="12" y2="3.4" stroke="#111" stroke-width="1.4" stroke-linecap="round"/><circle cx="12" cy="2.3" r="1.15" fill="#ffd60a" stroke="#111" stroke-width="1"/><rect x="5" y="6.2" width="14" height="12.4" rx="3.4" fill="#111"/><circle cx="9.1" cy="11.9" r="1.35" fill="#ffd60a"/><circle cx="14.9" cy="11.9" r="1.35" fill="#ffd60a"/><path d="M9.2 15.3 Q12 17.3 14.8 15.3" fill="none" stroke="#ffd60a" stroke-width="1.5" stroke-linecap="round"/></svg></span>
    <div class="chatbot-head-text"><strong>Chat Peka</strong><span>Cuma bahas seputar Peka</span></div>
    <button type="button" class="chatbot-close" id="chatbot-close" aria-label="Tutup chat" tabindex="-1">&times;</button>
  </div>
  <div class="chatbot-list" id="chatbot-list"></div>
  <div class="chatbot-chips" id="chatbot-chips"></div>
  <form class="chatbot-form" id="chatbot-form">
    <input type="text" id="chatbot-input" placeholder="Tanya soal Peka..." maxlength="1000" aria-label="Tanya soal Peka">
    <button type="submit" id="chatbot-send" aria-label="Kirim pesan" disabled><svg viewBox="0 0 24 24"><path d="M21.9 4.6 18.8 19.2c-.2 1-.8 1.3-1.7.8l-4.7-3.5-2.3 2.2c-.3.3-.5.5-1 .5l.3-4.8 8.7-7.9c.4-.3-.1-.5-.6-.2L6.7 13.1 2.1 11.7c-1-.3-1-1 .2-1.5L20.4 3.2c.8-.3 1.6.2 1.5 1.4Z"/></svg></button>
  </form>
</div>
<button type="button" class="chatbot-fab" id="chatbot-fab" aria-label="Buka chat Peka"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.4" y="10.6" width="1.6" height="4.2" rx="0.8" fill="#ffd60a" stroke="#111" stroke-width="1"/><rect x="19" y="10.6" width="1.6" height="4.2" rx="0.8" fill="#ffd60a" stroke="#111" stroke-width="1"/><line x1="12" y1="6.2" x2="12" y2="3.4" stroke="#111" stroke-width="1.4" stroke-linecap="round"/><circle cx="12" cy="2.3" r="1.15" fill="#ffd60a" stroke="#111" stroke-width="1"/><rect x="5" y="6.2" width="14" height="12.4" rx="3.4" fill="#ffd60a" stroke="#111" stroke-width="1.2"/><circle cx="9.1" cy="11.9" r="1.35" fill="#111"/><circle cx="14.9" cy="11.9" r="1.35" fill="#111"/><path d="M9.2 15.3 Q12 17.3 14.8 15.3" fill="none" stroke="#111" stroke-width="1.5" stroke-linecap="round"/></svg></button>
<script>
(function(){
var API="https://peka.ai.id/api/chat", KEY="peka-chat-history";
var GREETING="Halo! Aku chatbot Peka. Tanya apa aja seputar Peka, produk digital, atau cara order lewat bot Telegram.";
var CHIPS=["Produk apa aja di Peka Store?","Cara beli lewat Telegram?","Peka itu apa sih?"];
var panel=document.getElementById("chatbot-panel"), fab=document.getElementById("chatbot-fab"),
    closeBtn=document.getElementById("chatbot-close"), list=document.getElementById("chatbot-list"),
    chipsBox=document.getElementById("chatbot-chips"), form=document.getElementById("chatbot-form"),
    input=document.getElementById("chatbot-input"), sendBtn=document.getElementById("chatbot-send");
var messages=[], waiting=false;
function load(){try{var p=JSON.parse(localStorage.getItem(KEY)||"[]");if(Array.isArray(p))messages=p.filter(function(m){return m&&(m.role==="user"||m.role==="assistant")&&typeof m.content==="string";});}catch(e){messages=[];}}
function save(){try{localStorage.setItem(KEY,JSON.stringify(messages.slice(-30)));}catch(e){}}
function el(tag,cls,text){var d=document.createElement(tag);if(cls)d.className=cls;if(text!==undefined)d.textContent=text;return d;}
function render(){
  list.innerHTML="";
  if(messages.length===0)list.appendChild(el("div","chatbot-msg assistant",GREETING));
  messages.forEach(function(m){list.appendChild(el("div","chatbot-msg "+m.role,m.content));});
  if(waiting){var t=el("div","chatbot-msg assistant typing");t.appendChild(el("span"));t.appendChild(el("span"));t.appendChild(el("span"));list.appendChild(t);}
  chipsBox.innerHTML="";
  if(messages.length===0){CHIPS.forEach(function(c){var b=el("button",null,c);b.type="button";b.disabled=waiting;b.onclick=function(){send(c);};chipsBox.appendChild(b);});}
  list.scrollTop=list.scrollHeight;
}
function open(){panel.classList.add("open");panel.setAttribute("aria-hidden","false");fab.classList.add("hidden");closeBtn.tabIndex=0;fab.tabIndex=-1;closeBtn.focus();input.focus();}
function close(){panel.classList.remove("open");panel.setAttribute("aria-hidden","true");fab.classList.remove("hidden");closeBtn.tabIndex=-1;fab.tabIndex=0;}
function send(text){
  var content=(text!==undefined?text:input.value).trim();
  if(!content||waiting)return;
  messages.push({role:"user",content:content});input.value="";sendBtn.disabled=true;waiting=true;render();
  fetch(API,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({messages:messages.slice(-16)})})
    .then(function(r){return r.json().catch(function(){return{};}).then(function(d){return{ok:r.ok,d:d};});})
    .then(function(x){if(!x.ok||!x.d.reply)throw new Error("failed");messages.push({role:"assistant",content:x.d.reply});})
    .catch(function(){messages.push({role:"assistant",content:"Chatbot lagi sibuk, coba lagi sebentar lagi ya."});})
    .then(function(){waiting=false;save();render();input.focus();});
}
fab.onclick=open;closeBtn.onclick=close;
document.addEventListener("keydown",function(e){if(e.key==="Escape")close();});
form.addEventListener("submit",function(e){e.preventDefault();send();});
input.addEventListener("input",function(){sendBtn.disabled=!input.value.trim()||waiting;});
load();render();
})();
</script>"""


WEBCHAT_WIDGET = """<style>
.webchat-panel{position:fixed;left:20px;bottom:20px;z-index:90;width:min(calc(100% - 40px),380px);height:min(560px,calc(100vh - 40px));display:flex;flex-direction:column;background:#fff;color:#111;border:1px solid #111;border-radius:2px;box-shadow:8px 8px 0 rgba(17,17,17,.9);transform:translateX(calc(-100% - 40px));visibility:hidden;transition:transform .32s ease,visibility 0s linear .32s;font-family:"Inter Tight","Inter",-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif}
.webchat-panel.open{transform:translateX(0);visibility:visible;transition:transform .32s ease}
.webchat-head{display:flex;align-items:center;gap:12px;padding:16px 16px 12px;border-bottom:1px solid #d6d6d2}
.webchat-tile{flex:none;width:40px;height:40px;display:grid;place-items:center;background:#ffd60a;border:1px solid #111;border-radius:2px;color:#111}
.webchat-tile svg{width:22px;height:22px}
.webchat-head-text{flex:1;min-width:0;display:flex;flex-direction:column}
.webchat-head-text strong{font-size:1rem;letter-spacing:-.02em}
.webchat-head-text span{font-size:.75rem;color:#5c5c5a}
.webchat-close{flex:none;width:36px;height:36px;display:grid;place-items:center;background:transparent;border:1px solid #d6d6d2;border-radius:2px;font-size:1.25rem;line-height:1;color:#111;cursor:pointer}
.webchat-close:hover{background:#f3f3f0}
.webchat-list{flex:1;overflow-y:auto;display:flex;flex-direction:column;gap:10px;padding:16px}
.webchat-msg{max-width:85%;padding:10px 12px;border-radius:2px;font-size:.9375rem;line-height:1.5;white-space:pre-wrap;word-break:break-word}
.webchat-msg.mine{align-self:flex-end;background:#111;color:#fff}
.webchat-msg.other{align-self:flex-start;background:#f3f3f0;border:1px solid #d6d6d2}
.webchat-meta{display:flex;gap:8px;font-size:.75rem;color:#5c5c5a;margin-bottom:3px}
.webchat-msg.mine .webchat-meta{color:#c9c9c4}
.webchat-meta b{font-weight:800;color:#111}
.webchat-msg.mine .webchat-meta b{color:#fff}
.webchat-note{align-self:center;text-align:center;font-size:.8125rem;color:#5c5c5a;line-height:1.5;padding:2px 8px}
.webchat-form{display:flex;flex-direction:column;gap:8px;padding:12px 16px 16px;border-top:1px solid #d6d6d2}
.webchat-form input{width:100%;box-sizing:border-box;padding:10px 12px;border:1px solid #111;border-radius:2px;font:inherit;font-size:.9375rem;background:#fff;color:#111}
.webchat-msgrow{display:flex;gap:8px}
.webchat-msgrow input{flex:1;min-width:0}
.webchat-msgrow button[type=submit]{flex:none;width:44px;height:44px;display:grid;place-items:center;background:#111;color:#fff;border:1px solid #111;border-radius:2px;cursor:pointer}
.webchat-msgrow button[type=submit]:hover:not(:disabled){background:#ffd60a;color:#111}
.webchat-msgrow button[type=submit]:disabled{opacity:.5;cursor:wait}
.webchat-msgrow button[type=submit] svg{width:20px;height:20px;fill:currentColor}
.webchat-fab{position:fixed;left:20px;bottom:84px;z-index:80;width:54px;height:54px;display:grid;place-items:center;background:#ffd60a;color:#111;border:1px solid #111;border-radius:2px;box-shadow:4px 4px 0 rgba(17,17,17,.25);cursor:pointer;transition:opacity .2s ease,visibility 0s}
.webchat-fab:hover{background:#111;color:#ffd60a}
.webchat-fab.hidden{opacity:0;visibility:hidden;pointer-events:none}
.webchat-fab svg{width:26px;height:26px}
@media(max-width:640px){.webchat-panel{left:14px;bottom:14px;height:min(600px,calc(100vh - 28px))}.webchat-fab{left:14px;bottom:78px}}
</style>
<div class="webchat-panel" id="webchat-panel" role="dialog" aria-label="Webchat Peka" aria-hidden="true">
  <div class="webchat-head">
    <span class="webchat-tile" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5Z"/></svg></span>
    <div class="webchat-head-text"><strong>Webchat Peka</strong><span>Ngobrol bareng pengunjung lain</span></div>
    <button type="button" class="webchat-close" id="webchat-close" aria-label="Tutup webchat" tabindex="-1">&times;</button>
  </div>
  <div class="webchat-list" id="webchat-list"></div>
  <form class="webchat-form" id="webchat-form">
    <input type="text" id="webchat-name" placeholder="Nama kamu..." maxlength="30" autocomplete="off" aria-label="Nama kamu">
    <div class="webchat-msgrow">
      <input type="text" id="webchat-input" placeholder="Tulis pesan..." maxlength="500" autocomplete="off" aria-label="Tulis pesan">
      <button type="submit" id="webchat-send" aria-label="Kirim pesan"><svg viewBox="0 0 24 24"><path d="M21.9 4.6 18.8 19.2c-.2 1-.8 1.3-1.7.8l-4.7-3.5-2.3 2.2c-.3.3-.5.5-1 .5l.3-4.8 8.7-7.9c.4-.3-.1-.5-.6-.2L6.7 13.1 2.1 11.7c-1-.3-1-1 .2-1.5L20.4 3.2c.8-.3 1.6.2 1.5 1.4Z"/></svg></button>
    </div>
  </form>
</div>
<button type="button" class="webchat-fab" id="webchat-fab" aria-label="Buka webchat Peka"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5Z"/></svg></button>
<script>
(function(){
var API="https://ramadanadipa.com/api/webchat", NAME_KEY="rd-webchat-name";
var panel=document.getElementById("webchat-panel"), fab=document.getElementById("webchat-fab"),
    closeBtn=document.getElementById("webchat-close"), list=document.getElementById("webchat-list"),
    form=document.getElementById("webchat-form"), nameInput=document.getElementById("webchat-name"),
    input=document.getElementById("webchat-input"), sendBtn=document.getElementById("webchat-send");
var seen={}, lastId=0, pollTimer=null;
try{nameInput.value=localStorage.getItem(NAME_KEY)||"";}catch(e){}
function fmtTime(iso){try{return new Date(iso).toLocaleTimeString("id-ID",{hour:"2-digit",minute:"2-digit",timeZone:"Asia/Jakarta"});}catch(e){return"";}}
function myName(){return nameInput.value.trim();}
function el(tag,cls){var d=document.createElement(tag);if(cls)d.className=cls;return d;}
function addChat(m){
  var mine=m.name===myName()&&myName()!=="";
  var div=el("div","webchat-msg "+(mine?"mine":"other"));
  var meta=el("div","webchat-meta");
  var nm=document.createElement("b");nm.textContent=m.name;
  var tm=document.createElement("span");tm.textContent=fmtTime(m.created_at);
  meta.appendChild(nm);meta.appendChild(tm);
  var tx=document.createElement("div");tx.textContent=m.body;
  div.appendChild(meta);div.appendChild(tx);
  list.appendChild(div);list.scrollTop=list.scrollHeight;
}
function load(){
  fetch(API+"?after="+lastId).then(function(r){return r.json();}).then(function(d){
    (d.messages||[]).forEach(function(m){
      if(seen[m.id])return;seen[m.id]=true;
      if(m.id>lastId)lastId=m.id;
      addChat(m);
    });
  }).catch(function(){});
}
function reset(){
  list.innerHTML="";
  var note=el("div","webchat-note");note.textContent="Ruang chat publik. Tulis namamu, kirim pesan, semua pengunjung bisa melihatnya.";
  list.appendChild(note);
  seen={};lastId=0;
}
function closeChatbot(){
  var p=document.getElementById("chatbot-panel"), f=document.getElementById("chatbot-fab"),
      c=document.getElementById("chatbot-close");
  if(p){p.classList.remove("open");p.setAttribute("aria-hidden","true");}
  if(f){f.classList.remove("hidden");f.tabIndex=0;}
  if(c)c.tabIndex=-1;
}
function open(){
  closeChatbot();
  panel.classList.add("open");panel.setAttribute("aria-hidden","false");fab.classList.add("hidden");
  closeBtn.tabIndex=0;fab.tabIndex=-1;
  reset();load();
  if(!pollTimer)pollTimer=setInterval(load,5000);
  (myName()?input:nameInput).focus();
}
function close(){
  panel.classList.remove("open");panel.setAttribute("aria-hidden","true");fab.classList.remove("hidden");
  closeBtn.tabIndex=-1;fab.tabIndex=0;
  if(pollTimer){clearInterval(pollTimer);pollTimer=null;}
}
fab.onclick=open;closeBtn.onclick=close;
document.addEventListener("keydown",function(e){if(e.key==="Escape")close();});
var chatFab=document.getElementById("chatbot-fab");
if(chatFab)chatFab.addEventListener("click",function(){close();});
nameInput.addEventListener("change",function(){try{localStorage.setItem(NAME_KEY,nameInput.value.trim());}catch(e){}});
form.addEventListener("submit",function(e){
  e.preventDefault();
  var name=myName(), text=input.value.trim();
  if(!name){nameInput.focus();return;}
  if(!text||sendBtn.disabled)return;
  input.value="";sendBtn.disabled=true;
  try{localStorage.setItem(NAME_KEY,name);}catch(e){}
  fetch(API,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({name:name,body:text})})
    .then(function(r){return r.json();})
    .then(function(d){
      if(d&&d.message&&!seen[d.message.id]){seen[d.message.id]=true;if(d.message.id>lastId)lastId=d.message.id;addChat(d.message);}
      else if(d&&d.error){addChat({name:"Sistem",body:d.error,created_at:new Date().toISOString()});}
    })
    .catch(function(){})
    .then(function(){sendBtn.disabled=false;input.focus();});
});
})();
</script>"""


PREMIBOT_SLIDEIN = """<style>
.premibot-panel{position:fixed;right:18px;bottom:80px;z-index:90;width:min(calc(100% - 36px),380px);background:#fff;color:#111;border:2.5px solid #111;border-radius:16px;box-shadow:6px 6px 0 #111;padding:26px;transform:translateX(calc(100% + 36px));visibility:hidden;transition:transform .32s ease,visibility 0s linear .32s}
.premibot-panel.open{transform:translateX(0);visibility:visible;transition:transform .32s ease}
.premibot-close{position:absolute;top:12px;right:12px;width:36px;height:36px;display:grid;place-items:center;background:#fff;border:2.5px solid #111;border-radius:12px;font-size:19px;font-weight:800;line-height:1;color:#111;cursor:pointer}
.premibot-close:active{transform:translate(2px,2px)}
.premibot-tile{width:52px;height:52px;margin-bottom:16px;background:#ffd60a;border:2.5px solid #111;border-radius:12px;display:flex;align-items:center;justify-content:center}
.premibot-tile svg{width:26px;height:26px;fill:#111}
.premibot-eyebrow{font-size:11.5px;font-weight:800;letter-spacing:.22em;opacity:.6;margin-bottom:8px}
.premibot-panel h3{font-size:23px;font-weight:800;letter-spacing:-.02em;line-height:1.2;margin-bottom:10px}
.premibot-body{font-size:15px;font-weight:500;line-height:1.55;opacity:.75;margin-bottom:20px}
.premibot-cta{display:flex;align-items:center;justify-content:center;gap:10px;background:#111;color:#fff;border:2.5px solid #111;border-radius:14px;box-shadow:4px 4px 0 rgba(17,17,17,.35);padding:14px 16px;margin-bottom:12px;font-size:16px;font-weight:800;text-decoration:none}
.premibot-cta:active{transform:translate(2px,2px);box-shadow:2px 2px 0 rgba(17,17,17,.35)}
.premibot-cta svg{width:19px;height:19px;fill:#fff}
.premibot-handle{text-align:center;font-size:12.5px;font-weight:800;letter-spacing:.06em;opacity:.6;margin-bottom:12px}
.premibot-catalog{display:block;text-align:center;font-size:14px;font-weight:700;text-decoration:underline;text-underline-offset:3px}
.premibot-fab{position:fixed;right:18px;bottom:80px;z-index:80;width:54px;height:54px;display:grid;place-items:center;background:#111;color:#ffd60a;border:2.5px solid #111;border-radius:16px;box-shadow:4px 4px 0 rgba(17,17,17,.35);cursor:pointer;transition:opacity .2s ease,visibility 0s}
.premibot-fab.hidden{opacity:0;visibility:hidden;pointer-events:none}
.premibot-fab svg{width:26px;height:26px;fill:#ffd60a}
.premibot-fab:active{transform:translate(2px,2px)}
</style>
<div class="premibot-panel" id="premibot-panel" role="dialog" aria-label="Order akun premium langsung di Telegram" aria-hidden="true">
  <button class="premibot-close" id="premibot-close" type="button" aria-label="Tutup">&times;</button>
  <span class="premibot-tile" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M21.9 4.6 18.8 19.2c-.2 1-.8 1.3-1.7.8l-4.7-3.5-2.3 2.2c-.3.3-.5.5-1 .5l.3-4.8 8.7-7.9c.4-.3-.1-.5-.6-.2L6.7 13.1 2.1 11.7c-1-.3-1-1 .2-1.5L20.4 3.2c.8-.3 1.6.2 1.5 1.4Z"/></svg></span>
  <p class="premibot-eyebrow">BELI LEWAT TELEGRAM</p>
  <h3>Order akun premium langsung di Telegram</h3>
  <p class="premibot-body">Gemini, Canva, CapCut, dan puluhan produk digital lainnya. Chat botnya, pilih produk, bayar QRIS, langsung dikirim.</p>
  <a class="premibot-cta" href="https://t.me/aeternum_premibot" target="_blank" rel="noopener"><svg viewBox="0 0 24 24"><path d="M21.9 4.6 18.8 19.2c-.2 1-.8 1.3-1.7.8l-4.7-3.5-2.3 2.2c-.3.3-.5.5-1 .5l.3-4.8 8.7-7.9c.4-.3-.1-.5-.6-.2L6.7 13.1 2.1 11.7c-1-.3-1-1 .2-1.5L20.4 3.2c.8-.3 1.6.2 1.5 1.4Z"/></svg>Buka Bot Telegram</a>
  <p class="premibot-handle">@aeternum_premibot</p>
  <a class="premibot-catalog" href="https://store.peka.ai.id" target="_blank" rel="noopener">Lihat katalog dulu</a>
</div>
<button class="premibot-fab" id="premibot-fab" type="button" aria-label="Buka popup bot PremiApp"><svg viewBox="0 0 24 24"><path d="M21.9 4.6 18.8 19.2c-.2 1-.8 1.3-1.7.8l-4.7-3.5-2.3 2.2c-.3.3-.5.5-1 .5l.3-4.8 8.7-7.9c.4-.3-.1-.5-.6-.2L6.7 13.1 2.1 11.7c-1-.3-1-1 .2-1.5L20.4 3.2c.8-.3 1.6.2 1.5 1.4Z"/></svg></button>
<script>
(function(){
  var KEY = 'premibot-popup-seen';
  var panel = document.getElementById('premibot-panel');
  var fab = document.getElementById('premibot-fab');
  var closeBtn = document.getElementById('premibot-close');
  function open(){
    panel.classList.add('open');
    panel.setAttribute('aria-hidden','false');
    fab.classList.add('hidden');
    try { sessionStorage.setItem(KEY,'1'); } catch(e){}
    closeBtn.focus();
  }
  function close(){
    panel.classList.remove('open');
    panel.setAttribute('aria-hidden','true');
    fab.classList.remove('hidden');
  }
  closeBtn.addEventListener('click', close);
  fab.addEventListener('click', open);
  document.addEventListener('keydown', function(e){ if(e.key === 'Escape') close(); });
  try {
    if (!sessionStorage.getItem(KEY)) setTimeout(open, 2500);
  } catch(e) {
    setTimeout(open, 2500);
  }
})();
</script>"""


COMMUNITY_MODAL = """     Muncul di tengah layar sekali per sesi (5 detik setelah load), ditutup via X / Esc / klik backdrop. -->
<style>
.community-overlay{position:fixed;inset:0;z-index:9999;display:flex;align-items:center;justify-content:center;padding:18px;background:rgba(17,17,17,.55);opacity:0;visibility:hidden;transition:opacity .25s ease,visibility 0s linear .25s}
.community-overlay.open{opacity:1;visibility:visible;transition:opacity .25s ease}
.community-panel{position:relative;width:min(100%,440px);background:#fff;color:#111;border:2.5px solid #111;border-radius:16px;box-shadow:8px 8px 0 #111;padding:28px 26px 24px;text-align:center;transform:translateY(12px) scale(.98);transition:transform .25s ease}
.community-overlay.open .community-panel{transform:translateY(0) scale(1)}
.community-close{position:absolute;top:12px;right:12px;width:36px;height:36px;display:grid;place-items:center;background:#fff;border:2.5px solid #111;border-radius:12px;font-size:19px;font-weight:800;line-height:1;color:#111;cursor:pointer}
.community-close:active{transform:translate(2px,2px)}
.community-tile{width:56px;height:56px;margin:0 auto 16px;background:#ffd60a;border:2.5px solid #111;border-radius:14px;display:flex;align-items:center;justify-content:center}
.community-tile svg{width:28px;height:28px;fill:#111}
.community-eyebrow{font-size:11.5px;font-weight:800;letter-spacing:.22em;opacity:.6;margin-bottom:8px}
.community-panel h3{font-size:24px;font-weight:800;letter-spacing:-.02em;line-height:1.2;margin:0 0 10px}
.community-body{font-size:15px;font-weight:500;line-height:1.55;opacity:.75;margin:0 0 20px}
.community-btn{display:flex;align-items:center;justify-content:center;gap:10px;border-radius:14px;padding:14px 16px;margin-bottom:12px;font-size:16px;font-weight:800;text-decoration:none;color:#fff}
.community-btn.wa{background:#25d366}
.community-btn.tg{background:#229ed9}
.community-btn:active{transform:translate(2px,2px)}
.community-btn svg{width:20px;height:20px;fill:#fff}
.community-note{font-size:12.5px;font-weight:600;opacity:.55;margin:0}
</style>
<div class="community-overlay" id="community-overlay" role="dialog" aria-modal="true" aria-label="Gabung Komunitas Peka AI" aria-hidden="true">
  <div class="community-panel">
    <button class="community-close" id="community-close" type="button" aria-label="Tutup">&times;</button>
    <span class="community-tile" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M16 11c1.66 0 3-1.34 3-3s-1.34-3-3-3-3 1.34-3 3 1.34 3 3 3Zm-8 0c1.66 0 3-1.34 3-3S9.66 5 8 5 5 6.34 5 8s1.34 3 3 3Zm0 2c-2.33 0-7 1.17-7 3.5V19h14v-2.5C15 14.17 10.33 13 8 13Zm8 0c-.29 0-.62.02-.97.05 1.16.84 1.97 1.97 1.97 3.45V19h6v-2.5c0-2.33-4.67-3.5-7-3.5Z"/></svg></span>
    <p class="community-eyebrow">KOMUNITAS PEKA AI</p>
    <h3>Gabung Komunitas Peka AI</h3>
    <p class="community-body">Info AI terbaru, bansos, dan diskusi seputar AI. Info naik duluan di grup, sebelum naik ke feed.</p>
    <a class="community-btn wa" href="https://chat.whatsapp.com/GLRMuZBICZg2636lVPj6NL" target="_blank" rel="noopener"><svg viewBox="0 0 24 24"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm5.2 14.2c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .2-3.4-.7-2.9-1.2-4.7-4.1-4.9-4.3-.1-.2-1.1-1.5-1.1-2.9s.7-2 1-2.3c.2-.3.5-.3.7-.3h.5c.2 0 .4 0 .6.5l.9 2.1c.1.2.1.4 0 .6l-.4.6-.4.5c-.1.1-.3.3-.1.6.1.3.7 1.2 1.6 1.9 1.1.9 2 1.2 2.3 1.3.3.1.5.1.6-.1l1-1.2c.2-.3.4-.2.7-.1l2 1c.3.1.5.2.6.4 0 .1 0 .7-.2 1.3Z"/></svg>Gabung Grup WhatsApp</a>
    <a class="community-btn tg" href="https://t.me/peka_aigroup" target="_blank" rel="noopener"><svg viewBox="0 0 24 24"><path d="M21.9 4.6 18.8 19.2c-.2 1-.8 1.3-1.7.8l-4.7-3.5-2.3 2.2c-.3.3-.5.5-1 .5l.3-4.8 8.7-7.9c.4-.3-.1-.5-.6-.2L6.7 13.1 2.1 11.7c-1-.3-1-1 .2-1.5L20.4 3.2c.8-.3 1.6.2 1.5 1.4Z"/></svg>Gabung Grup Telegram</a>
    <p class="community-note">Gratis, tanpa daftar.</p>
  </div>
</div>
<script>
(function(){
  var KEY = 'peka-community-seen';
  var overlay = document.getElementById('community-overlay');
  var closeBtn = document.getElementById('community-close');
  function open(){
    overlay.classList.add('open');
    overlay.setAttribute('aria-hidden','false');
    try { sessionStorage.setItem(KEY,'1'); } catch(e){}
    closeBtn.focus();
  }
  function close(){
    overlay.classList.remove('open');
    overlay.setAttribute('aria-hidden','true');
  }
  closeBtn.addEventListener('click', close);
  overlay.addEventListener('click', function(e){ if(e.target === overlay) close(); });
  document.addEventListener('keydown', function(e){ if(e.key === 'Escape') close(); });
  try {
    if (!sessionStorage.getItem(KEY)) setTimeout(open, 5000);
  } catch(e) {
    setTimeout(open, 5000);
  }
})();
</script>"""


def shell(title, body_html, head_extra=""):
    t = f"{html.escape(title)} · Peka AI Blog" if title != "Arsip" else "Peka AI Blog · info AI & bansos harian"
    return f"""<!doctype html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#f3f3f0">
<script>try{{var t=localStorage.getItem("peka-theme");if(t)document.documentElement.setAttribute("data-theme",t);}}catch(e){{}}</script>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github-dark.min.css">
<link rel="icon" href="/static/favicon.ico" sizes="48x48">
<link rel="icon" type="image/png" sizes="32x32" href="/static/favicon-32.png">
<link rel="icon" type="image/png" sizes="96x96" href="/static/favicon-96.png">
<link rel="apple-touch-icon" href="/static/apple-touch-icon.png">
<title>{t}</title>
{head_extra}
<style>{CSS}</style></head><body>
<div id="progress"></div>
<nav class="nav"><div class="frame"><div class="nav-inner">
<a class="brand" href="/"><img class="logo" src="/static/logo.png" alt="Logo Peka AI">peka.ai.id <span class="muted mono">/ blog</span></a>
<div class="nav-links"><a class="hide-m" href="https://www.instagram.com/peka.ai.id">Instagram</a><a class="hide-m" href="https://www.threads.com/@peka.ai.id">Threads</a><a class="hide-m" href="https://www.tiktok.com/@peka.ai.id">TikTok</a><a class=\"hide-m\" href=\"https://x.com/peka_aiid\">X</a><button id="themebtn" type="button">gelap</button><a class="btn-site" href="https://peka.ai.id">Website resmi</a></div>
</div></div></nav>
<div class="frame">{body_html}
<footer class="footer"><span class="mono">peka.ai.id / blog</span><span class="mono"><a href="https://url.peka.ai.id" target="_blank" rel="noopener">semua link resmi: url.peka.ai.id</a></span><span class="mono muted">info ai &amp; bansos, dikurasi tiap hari</span></footer>
</div>
<div class="lightbox" id="lightbox"><img alt="Gambar diperbesar"></div>
<button id="toTop" type="button" aria-label="Kembali ke atas">&#8593;</button>
<script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/highlight.min.js" defer></script>
<script src="/static/blog.js" defer></script>
{CHATBOT_WIDGET}{PREMIBOT_SLIDEIN}{COMMUNITY_MODAL}{WEBCHAT_WIDGET}</body></html>"""

@app.route("/")
def index():
    posts = load_posts()
    rmap = rating_map()
    tags = all_tags(posts)
    active = request.args.get("tag", "")
    if active not in tags:
        active = ""
    shown = [p for p in posts if active in post_tags(p)] if active else posts
    q = request.args.get("q", "").strip()
    if q:
        ql = q.lower()

        def _hit(p):
            text = re.sub(r"<[^>]+>", " ", p.get("body_html", ""))
            blob = " ".join([p.get("title", ""), p.get("excerpt", ""),
                             " ".join(post_tags(p)), text]).lower()
            return ql in blob

        shown = [p for p in shown if _hit(p)]

    counts = {}
    for p in posts:
        for t in post_tags(p):
            counts[t] = counts.get(t, 0) + 1
    popular = sorted(tags, key=lambda t: (-counts.get(t, 0), t.lower()))[:8]
    if active and active not in popular:
        popular = popular[:7] + [active]
    rest_tags = [t for t in tags if t not in popular]
    frow = '<div class="tagfilter"><span class="mono muted" style="align-self:center;flex:0 0 auto">topik:</span>'
    frow += f'<a class="tag{" ghost" if active else ""}" href="/">Semua</a>'
    for t in popular:
        frow += f'<a class="tag{" ghost" if t != active else ""}" href="/?tag={quote(t)}">{html.escape(t)}</a>'
    if rest_tags:
        menu = "".join(f'<a class="tag ghost" href="/?tag={quote(t)}">{html.escape(t)}</a>' for t in rest_tags)
        frow += f'<details class="tagmore"><summary class="tag ghost">Semua topik +{len(rest_tags)}</summary><div class="tagmenu">{menu}</div></details>'
    frow += "</div>"

    feat = ""
    rest = shown
    if not active and not q and shown:
        f = shown[0]
        rest = shown[1:]
        feat = f"""<a class="featured" href="/p/{f['slug']}">{cover_img(f, "pimg")}
<span><span class="mono muted" style="display:block;margin-bottom:8px">sorotan · {html.escape(fmt_date(f.get('date', '')))} · {get_views([f['slug']]).get(f['slug'], 0)} views</span>
<span class="ptitle">{html.escape(f.get('title', ''))}</span>
<span class="pexcerpt" style="display:block;margin-top:10px">{html.escape(f.get('excerpt', ''))}</span></span></a>"""

    rows = []
    start = 2 if feat else 1
    vmap = get_views([p["slug"] for p in rest])
    for i, p in enumerate(rest, start):
        meta = fmt_date(p.get("date", ""))
        if p["slug"] in rmap:
            avg, n = rmap[p["slug"]]
            meta += f" · {avg}/5 ({n} penilaian)"
        meta += f" · {vmap.get(p['slug'], 0)} views"
        trow = "".join(f'<span class="tag ghost" style="font-size:.62rem;padding:4px 8px">{html.escape(t)}</span>'
                       for t in post_tags(p))
        rows.append(f"""<a class="postrow" href="/p/{p['slug']}">
<span class="pnum">{i:02d}</span>
<span><span class="mono muted" style="display:block;margin-bottom:6px">{html.escape(meta)}</span>
<span class="ptitle">{html.escape(p.get('title',''))}</span>
<span class="pexcerpt">{html.escape(p.get('excerpt',''))}</span>
<span style="display:flex;gap:6px;margin-top:8px;flex-wrap:wrap">{trow}</span></span>
{cover_img(p, "pthumb")}</a>""")
    nline = f"arsip / {len(shown)} tulisan"
    if active:
        nline += f" · topik {active}"
    if q:
        nline += f" · cari: {q}"
    search = (f'<form class="search" method="get" action="/">'
              f'<input type="search" name="q" value="{html.escape(q)}" '
              f'placeholder="Cari tulisan, topik, atau kata kunci..." aria-label="Cari tulisan">'
              f'<button class="btn" type="submit">Cari</button></form>')
    body = f"""<section class="block hero-anime">
<div class="hero-copy">
<p class="mono eyebrow"><span class="tick"></span><span>peka.ai.id / blog</span></p>
<h1>Sinyal AI,<br>dikutip <span style="color:#e85d00">peka</span>.</h1>
<p class="lead">Arsip setiap postingan Peka AI: info AI terbaru, tools, project, dan info bansos. Sama dengan yang tayang di Instagram dan Threads. Di sini versi lengkapnya, plus kolom komentar.</p>
</div>
<img class="hero-character" src="/static/character-hug-anime-2027-v1.png?v=20261231c" alt="Karakter anime dewasa tinggi Peka, rok panjang krem, meluk maskot P">
</section>
<section class="block">{search}{frow}
<p class="mono muted" style="margin:10px 0 8px">{html.escape(nline)}</p>
{feat}
{''.join(rows) if rows else '<p class="muted">Belum ada tulisan di topik ini.</p>'}</section>"""
    return shell("Arsip", body, seo_head())

@app.route("/p/<slug>")
def post(slug):
    if not SLUG_RE.match(slug):
        abort(404)
    allp = load_posts()
    p = next((x for x in allp if x["slug"] == slug), None)
    if not p:
        abort(404)
    title = p.get("title", "")
    page_url = f"{SITE}/p/{slug}"
    iso = (p.get("datetime") or p.get("date") or "")[:10]

    links = []
    for label, url in (p.get("links") or {}).items():
        if url and url.startswith("http"):
            links.append(f'<a class="tag ghost" href="{html.escape(url)}">{html.escape(label)}</a>')

    trow = "".join(
        f'<a class="tag" href="/?tag={quote(t)}">{html.escape(t)}</a>' for t in post_tags(p))
    trow = f'<div class="tagrow">{trow}</div>' if trow else ""

    share = [("WhatsApp", f"https://wa.me/?text={quote(title + ' ' + page_url)}"),
             ("X", f"https://twitter.com/intent/tweet?text={quote(title)}&url={quote(page_url)}"),
             ("Telegram", f"https://t.me/share/url?url={quote(page_url)}&text={quote(title)}")]
    sh = '<div class="share-row"><span class="mono muted">bagikan:</span>' + "".join(
        f'<a class="tag ghost" target="_blank" rel="noopener" href="{u}">{n}</a>' for n, u in share)
    sh += (f'<button class="tag ghost" type="button" data-copy="{page_url}">salin tautan</button></div>'
           '<script>(function(){var b=document.querySelector("[data-copy]");if(!b)return;'
           'b.addEventListener("click",function(){navigator.clipboard.writeText(b.dataset.copy);'
           'b.textContent="disalin!";});})();</script>')

    idx = next(i for i, x in enumerate(allp) if x["slug"] == slug)
    older = allp[idx + 1] if idx + 1 < len(allp) else None
    newer = allp[idx - 1] if idx - 1 >= 0 else None
    pn = '<nav class="pnnav" aria-label="Navigasi tulisan">'
    pn += (f'<a href="/p/{older["slug"]}"><span class="mono muted pn-k">← lebih lama</span>'
           f'<span class="pn-t">{html.escape(older.get("title", ""))}</span></a>' if older else '<span></span>')
    pn += (f'<a class="next" href="/p/{newer["slug"]}"><span class="mono muted pn-k">lebih baru →</span>'
           f'<span class="pn-t">{html.escape(newer.get("title", ""))}</span></a>' if newer else '<span></span>')
    pn += "</nav>"

    others = [x for x in allp if x["slug"] != slug][:3]
    rel = ""
    if others:
        rel = ('<div style="margin-top:30px"><p class="mono eyebrow"><span class="tick"></span>'
               '<span>baca juga</span></p>' + "".join(
            f"""<a class="postrow" href="/p/{x['slug']}">
<span class="pnum">→</span>
<span><span class="mono muted" style="display:block;margin-bottom:6px">{html.escape(fmt_date(x.get('date', '')))}</span>
<span class="ptitle" style="font-size:1.2rem">{html.escape(x.get('title', ''))}</span></span>
{cover_img(x, "pthumb")}</a>""" for x in others) + "</div>")

    ip = client_ip()
    views = get_views([slug]).get(slug, 0)
    c = db()
    rav, rcount, mine = rating_stats(c, slug, ip)
    cmts = c.execute("SELECT name, body, created_at FROM comments WHERE slug=? ORDER BY id ASC", (slug,)).fetchall()
    c.close()
    chtml = "".join(
        f'<div class="cmt"><div class="cmt-head"><span class="cmt-name">{html.escape(n)}</span>'
        f'<span class="cmt-date">{html.escape(d)}</span></div><p>{html.escape(b)}</p></div>'
        for n, b, d in cmts) or '<p class="muted">Belum ada komentar. Jadi yang pertama.</p>'
    enhanced, toc_html = enhance_body(p.get("body_html", ""))
    body = f"""<article class="block">
<a class="mono back" href="/">← arsip</a>
{trow}
<h1 style="max-width:20ch">{html.escape(title)}</h1>
<p class="byline"><img src="/static/logo.png" alt="Peka AI"><span class="mono">Peka AI · <time datetime="{iso}">{html.escape(fmt_date(p.get('date', '')))}</time> · {reading_time(p)} menit baca · <span id="view-count">{views}</span> views</span></p>
<script>(function(){{fetch('/api/hit',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{slug:'{slug}'}})}}).then(function(r){{return r.json();}}).then(function(d){{var el=document.getElementById('view-count');if(el&&d.views!==undefined)el.textContent=d.views;}}).catch(function(){{}});}})();</script>
{gallery(p)}
{toc_html}
<div class="body">{enhanced}</div>
<div class="links-row"><span class="mono muted" style="align-self:center">tayang juga di:</span>{''.join(links)}</div>
{sh}
{rating_block(slug, rav, rcount, mine)}
{rel}
{pn}
</article>
<section class="block">
<p class="mono eyebrow"><span class="tick"></span><span>komentar / {len(cmts)}</span></p>
{chtml}
<form class="cform" method="post" action="/api/comments">
<input type="hidden" name="slug" value="{html.escape(slug)}">
<input class="hp" type="text" name="website" tabindex="-1" autocomplete="off">
<input type="text" name="name" maxlength="40" placeholder="Nama" required>
<textarea name="body" maxlength="1000" placeholder="Tulis komentar..." required></textarea>
<button class="btn" type="submit">Kirim komentar</button>
</form></section>"""
    return shell(title, body, seo_head(p))

@app.route("/covers/<filename>")
def cover(filename):
    if not FILE_RE.match(filename):
        abort(404)
    return send_from_directory(IMG_DIR, filename)

STAR_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.5l2.95 6.26 6.55.72-4.9 4.55 1.35 6.47L12 17.4l-5.95 3.1 1.35-6.47-4.9-4.55 6.55-.72z"/></svg>'

def rating_block(slug, avg, count, mine):
    info = f"{avg} dari 5 · {count} penilaian" if count else "belum ada penilaian"
    btns = "".join(
        f'<button type="button" data-stars="{i}" class="{"on" if i <= mine else ""}" aria-label="{i} bintang">{STAR_SVG}</button>'
        for i in range(1, 6))
    return f"""<div class="rate" data-slug="{html.escape(slug)}">
<div class="rate-top"><p class="mono">kasih rating tulisan ini</p><p class="mono muted rate-info" data-role="info">{info}</p></div>
<div class="stars" data-role="stars">{btns}</div></div>
<script>(function(){{var box=document.querySelector('.rate');if(!box)return;
var slug=box.dataset.slug,stars=box.querySelector('[data-role=stars]'),info=box.querySelector('[data-role=info]');
function paint(n){{stars.querySelectorAll('button').forEach(function(b){{b.classList.toggle('on',+b.dataset.stars<=n);}});}}
stars.addEventListener('click',function(e){{var b=e.target.closest('button');if(!b||b.disabled)return;
var v=+b.dataset.stars;stars.querySelectorAll('button').forEach(function(x){{x.disabled=true;}});
fetch('/api/rate',{{method:'POST',headers:{{'Content-Type':'application/x-www-form-urlencoded'}},body:'slug='+encodeURIComponent(slug)+'&stars='+v}})
.then(function(r){{return r.json();}}).then(function(d){{
if(d.ok){{paint(d.mine);info.textContent=d.avg+' dari 5 · '+d.count+' penilaian';}}
stars.querySelectorAll('button').forEach(function(x){{x.disabled=false;}});}})
.catch(function(){{stars.querySelectorAll('button').forEach(function(x){{x.disabled=false;}});}});}});}})();</script>"""

@app.route("/api/hit", methods=["POST"])
def hit():
    data = request.get_json(silent=True) or {}
    views = record_hit(str(data.get("slug", "")), client_ip())
    if views is None:
        abort(400)
    return {"views": views}

@app.route("/api/views")
def views_api():
    slugs = request.args.get("slug", "").split(",")
    return get_views(slugs)

@app.route("/api/rate", methods=["POST"])
def rate():
    slug = request.form.get("slug", "")
    try:
        stars = int(request.form.get("stars", "0"))
    except ValueError:
        stars = 0
    if not SLUG_RE.match(slug) or not get_post(slug) or not 1 <= stars <= 5:
        abort(400)
    ip = client_ip()
    c = db()
    n = c.execute("SELECT COUNT(*) FROM ratings WHERE ip=? AND created_at > ?", (ip, wib_hour_ago())).fetchone()[0]
    if n >= 20:
        c.close()
        return Response(json.dumps({"ok": False}), 429, mimetype="application/json")
    c.execute("""INSERT INTO ratings(slug,ip,stars,created_at) VALUES(?,?,?,?)
      ON CONFLICT(slug,ip) DO UPDATE SET stars=excluded.stars, created_at=excluded.created_at""",
      (slug, ip, stars, wib_now()))
    c.commit()
    avg, count, mine = rating_stats(c, slug, ip)
    c.close()
    return {"ok": True, "avg": avg, "count": count, "mine": mine}
def add_comment():
    slug = request.form.get("slug", "")
    name = request.form.get("name", "").strip()
    cbody = request.form.get("body", "").strip()
    if request.form.get("website"):
        return redirect(f"/p/{slug}", 303)
    if not SLUG_RE.match(slug) or not get_post(slug):
        abort(404)
    if not name or not cbody or len(name) > 40 or len(cbody) > 1000:
        abort(400)
    ip = client_ip()
    c = db()
    n = c.execute("SELECT COUNT(*) FROM comments WHERE ip=? AND created_at > ?", (ip, wib_hour_ago())).fetchone()[0]
    if n >= 5:
        c.close()
        return Response("Terlalu banyak komentar, coba lagi nanti.", 429)
    c.execute("INSERT INTO comments(slug,name,body,ip,created_at) VALUES(?,?,?,?,?)",
              (slug, name, cbody, ip, wib_now()))
    c.commit()
    c.close()
    return redirect(f"/p/{slug}", 303)

@app.route("/robots.txt")
def robots():
    txt = "User-agent: *\nAllow: /\nSitemap: https://blog.peka.ai.id/sitemap.xml\n"
    return Response(txt, mimetype="text/plain")

@app.route("/sitemap.xml")
def sitemap():
    posts = load_posts()
    urls = ['<url><loc>https://blog.peka.ai.id/</loc><changefreq>daily</changefreq><priority>1.0</priority></url>']
    for p in posts:
        slug = p["slug"]
        lastmod = (p.get("datetime") or p.get("date") or "")[:10]
        lm = f"<lastmod>{lastmod}</lastmod>" if lastmod else ""
        urls.append(f"<url><loc>https://blog.peka.ai.id/p/{slug}</loc>{lm}<changefreq>weekly</changefreq><priority>0.8</priority></url>")
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>"
    return Response(xml, mimetype="application/xml")

@app.route("/api/posts.json")
def posts_json():
    posts = load_posts()
    out = []
    for p in posts:
        img = p.get("image", "")
        out.append({
            "slug": p["slug"],
            "title": p.get("title", ""),
            "date": p.get("date", ""),
            "datetime": p.get("datetime", ""),
            "excerpt": p.get("excerpt", ""),
            "image": f"https://blog.peka.ai.id/covers/{img}" if FILE_RE.match(img) else None,
            "url": f"https://blog.peka.ai.id/p/{p['slug']}",
            "links": p.get("links") or {},
        })
    resp = Response(json.dumps(out, ensure_ascii=False), mimetype="application/json")
    resp.headers["Access-Control-Allow-Origin"] = "*"
    return resp

@app.route("/healthz")
def healthz():
    return {"ok": True, "posts": len(load_posts())}

if __name__ == "__main__":
    os.makedirs(BLOG_DIR, exist_ok=True)
    db().close()
    views_db().close()
    app.run(host="127.0.0.1", port=18102)
