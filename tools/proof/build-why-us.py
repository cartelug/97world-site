#!/usr/bin/env python3
"""Generate /why-us/index.html from tools/proof/why-us.json.

    python3 tools/proof/build-why-us.py

Static HTML: every screenshot is in the first response, nothing is fetched
or rendered client-side. Like /proof/, the page carries its own styles and
icons (no web fonts, no icon font, no preloader) because it is the link we
send to someone who is hesitating, often on mobile data.

Honesty is enforced here as well as in the data: a service with no
screenshots gets no card and no filter, stages come from a fixed list, and
every image file must exist before the page is written.
"""
import io, os, json, html, base64, datetime
from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
FAST = os.path.join(ROOT, 'IMAGES', 'proof', 'fast')
M = json.load(open(os.path.join(ROOT, 'tools', 'proof', 'why-us.json'), encoding='utf-8'))
OUT = os.path.join(ROOT, 'why-us', 'index.html')

WA = 'https://wa.me/256762193386'
WA_MSG = WA + '?text=Hi%2097%20World%2C%20I%27ve%20seen%20your%20Why%20trust%20us%20page.%20I%27d%20like%20to%20ask%20about%20an%20order.'
VIP = 'https://www.facebook.com/share/1C9cjQCknW/?mibextid=wwXIfr'
IG = 'https://www.instagram.com/97dxd/'

STAGES = {
    'process':  ('Order process', 'st--process'),
    'progress': ('Delivery in progress', 'st--progress'),
    'complete': ('Delivered', 'st--done'),
    'message':  ('In their own words', 'st--msg'),
    'public':   ('Our public page', 'st--process'),
}
e = lambda s: html.escape(str(s), quote=True)

# ------------------------------------------------------------- data ---
SVC = {s['id']: s for s in M['services']}
shots = []
for pos, s in enumerate(M['shots']):
    assert s['service'] in SVC, f"{s['slug']}: unknown service {s['service']!r}"
    assert s['stage'] in STAGES, f"{s['slug']}: unknown stage {s['stage']!r}"
    datetime.date.fromisoformat(s['added'])
    for w in (160, 320, 720):
        for ext in ('avif', 'webp'):
            p = os.path.join(FAST, f"{s['slug']}-{w}.{ext}")
            assert os.path.exists(p), f'missing {p}'
    im = Image.open(os.path.join(FAST, f"{s['slug']}-320.webp"))
    w, h = im.size
    small = im.convert('RGB').resize((10, max(4, round(10 * h / w))), Image.BOX)
    b = io.BytesIO(); small.save(b, 'WEBP', quality=30)
    shots.append(dict(s, w=w, h=h, pos=pos,
                      lqip='data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()))

# Newest first: by date, then by list order (higher in the file = newer).
shots.sort(key=lambda s: (s['added'], -s['pos']), reverse=True)
for i, s in enumerate(shots):
    s['i'] = i

def nice_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f'{d.day} {d.strftime("%b %Y")}'

N = len(shots)
live = [sv for sv in M['services'] if any(s['service'] == sv['id'] for s in shots)]
empty = [sv for sv in M['services'] if sv not in live and sv['id'] not in ('messages', 'social')]
latest_date = nice_date(shots[0]['added']) if shots else ''
assert N, 'no screenshots listed'

# -------------------------------------------------------- fragments ---
def picture(s, eager=False, alt=None, cls='', sizes=None, high=False):
    # eager: in the first screen, so no lazy-load delay. high: the one image
    # the browser should fetch before anything else.
    if eager:
        a = ('fetchpriority="high" ' if high else '') + 'decoding="async"'
    else:
        a = 'loading="lazy" decoding="async"'
    f = f'/IMAGES/proof/fast/{s["slug"]}'
    sz = sizes or '200px'
    return (f'<picture><source type="image/avif" srcset="{f}-160.avif 160w, {f}-320.avif 320w" sizes="{sz}">'
            f'<img src="{f}-320.webp" srcset="{f}-160.webp 160w, {f}-320.webp 320w" sizes="{sz}" width="{s["w"]}" height="{s["h"]}" '
            f'alt="{e(s["alt"] if alt is None else alt)}"{f" class={cls!r}" if cls else ""} {a}></picture>')

def by_height(s, h):
    # The width a fixed-height thumbnail is drawn at.
    return f'{max(40, round(h * s["w"] / s["h"]))}px'

def stage_pill(s):
    label, cls = STAGES[s['stage']]
    return f'<span class="st {cls}">{label}</span>'

def added(s):
    return f'<time class="ago" datetime="{s["added"]}" data-added="{s["added"]}">Added {nice_date(s["added"])}</time>'

def shot_button(s, eager=False, step=None):
    sv = SVC[s['service']]
    return f'''<button type="button" class="shot m-press" data-i="{s['i']}">
            <span class="frame lq{s['i']}" style="--ar:{s['w']}/{s['h']}">
              {picture(s, eager, sizes='(max-width:639px) 46vw, 210px')}
              <span class="new" data-new="{s['added']}" hidden>New</span>
              <span class="zoom" aria-hidden="true"><svg class="ic"><use href="#i-zoom"/></svg></span>
            </span>
            <span class="cap">
              <span class="meta"><span class="tag">{e(sv['short'])}</span>{stage_pill(s)}</span>
              <b>{e(s['title'])}</b>
              <span class="body">{e(s['body'])}</span>
              {added(s)}
            </span>
          </button>'''

# Hero marquee: two rows of real screenshots drifting past. Decorative only
# (aria-hidden, no focus); the same images are reachable below as buttons.
def mq_row(items, rev):
    while len(items) < 8:
        items = items + items
    imgs = ''.join(
        f'<span class="mq-it lq{s["i"]}" style="--ar:{s["w"]}/{s["h"]}">'
        f'{picture(s, eager=(k < 5), alt="", sizes=f"(max-width:800px) {by_height(s, 170)}, {by_height(s, 240)}")}</span>' for k, s in enumerate(items))
    return f'<div class="mq-row{" mq-row--rev" if rev else ""}" style="--n:{len(items)}"><div class="mq-track">{imgs}{imgs}</div></div>'

pool = shots[:24]
mq = mq_row(pool[0::2] or pool, False) + mq_row(pool[1::2] or pool, True)

# Hero (desktop): the three newest, fanned. Decorative; the wall has them as buttons.
hero_fan = ''.join(
    f'<span class="hf lq{s["i"]}" style="--ar:{s["w"]}/{s["h"]}">{picture(s, eager=True, alt="", sizes=by_height(s, 400), high=(s is shots[0]))}</span>' for s in shots[:3])
LQ = ''.join(f'.lq{s["i"]}{{background-image:url({s["lqip"]})}}' for s in shots)

latest = shots[:8]
latest_html = '\n'.join(f'        <li>{shot_button(s, eager=(k < 2))}</li>' for k, s in enumerate(latest))

def svc_card(sv):
    mine = [s for s in shots if s['service'] == sv['id']]
    fan = ''.join(f'<span class="fan-it lq{s["i"]}" style="--ar:{s["w"]}/{s["h"]}">{picture(s, alt="", sizes=by_height(s, 220))}</span>'
                  for k, s in enumerate(mine[:3]))
    ext = sv['href'].startswith('http')
    tgt = ' target="_blank" rel="noopener"' if ext else ''
    n = len(mine)
    return f'''<article class="svc m-lift">
          <div class="fan" aria-hidden="true">{fan}</div>
          <div class="svc-body">
            <span class="svc-ic"><svg class="ic"><use href="#{sv['icon']}"/></svg></span>
            <h3>{e(sv['label'])}</h3>
            <p>{e(sv['blurb'])}</p>
            <p class="svc-n"><b>{n}</b> screenshot{'s' if n != 1 else ''} · latest <time class="ago" datetime="{mine[0]['added']}" data-added="{mine[0]['added']}" data-bare>{nice_date(mine[0]['added'])}</time></p>
            <div class="svc-cta">
              <button type="button" class="btn btn--ghost btn--sm m-press" data-filter="{sv['id']}">See {'all ' + str(n) if n > 1 else 'it'}</button>
              <a class="go-link m-arrow" href="{e(sv['href'])}"{tgt}>{e(sv['cta'])} <svg class="ic m-arrow-ic"><use href="#i-right"/></svg></a>
            </div>
          </div>
        </article>'''

svc_html = '\n        '.join(svc_card(sv) for sv in live)

# What clients say: their own words, large, each one opening the screenshot it
# came from. Only 'message' shots qualify, so nothing here is our paraphrase.
msgs = [s for s in shots if s['stage'] == 'message']
def quote_card(s):
    return f'''<li><button type="button" class="shot q m-press" data-i="{s['i']}">
          <span class="q-mark" aria-hidden="true">“</span>
          <span class="q-text">{e(s['title'].strip('“”'))}</span>
          <span class="q-foot">
            <span class="q-thumb lq{s['i']}" style="--ar:{s['w']}/{s['h']}">{picture(s, alt='', sizes='40px')}</span>
            <span><b>{e(s.get('platform') or SVC[s['service']]['short'])} client</b><span>Tap to see the chat</span></span>
          </span>
        </button></li>'''
quotes_html = '\n        '.join(quote_card(s) for s in msgs)
empty_line = ''
if empty:
    names = [sv['label'] for sv in empty]
    joined = names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]
    empty_line = (f'<p class="ns m-fade">No screenshots on this page yet for {e(joined)}. We only show what we actually have, '
                  f'so those aren\'t padded out with stand-ins. <a href="{WA}" target="_blank" rel="noopener">Ask us on WhatsApp</a> to see recent work.</p>')

chips = f'<button type="button" class="chip is-on m-press" data-filter="all" aria-pressed="true">All <b>{N}</b></button>' + ''.join(
    f'<button type="button" class="chip m-press" data-filter="{sv["id"]}" aria-pressed="false">{e(sv["short"])} <b>{sum(1 for s in shots if s["service"] == sv["id"])}</b></button>'
    for sv in live)
wall_html = '\n'.join(f'        <li data-s="{s["service"]}">{shot_button(s)}</li>' for s in shots)

feed = [{'slug': s['slug'], 'w': s['w'], 'h': s['h'], 'title': s['title'], 'body': s['body'],
         'alt': s['alt'], 'note': s.get('note', ''), 'stage': STAGES[s['stage']][0], 'stc': STAGES[s['stage']][1],
         'svc': SVC[s['service']]['short'], 'platform': s.get('platform', ''), 'order': s.get('order', ''),
         'added': s['added'], 'addedNice': nice_date(s['added'])} for s in shots]
feed_json = json.dumps(feed, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')

# ------------------------------------------------------------ styles ---
CSS = r"""
:root{
  --bg:#050505;--surface:#0d0d10;--surface-2:#131317;--line:rgba(255,255,255,.09);--text:#fff;--muted:#9a9aa3;
  --accent:#00FFB2;--accent-ink:#03140e;--wa:#25D366;--warn:#ffcf5c;
  --r:18px;--gut:16px;--max:1120px;
  --sans:'Figtree',system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
  --bar-h:76px;
}
*,*::before,*::after{box-sizing:border-box}
html{background:var(--bg);-webkit-text-size-adjust:100%;scroll-padding-top:72px}
body{margin:0;background:var(--bg);color:var(--text);font:400 16px/1.55 var(--sans);
  -webkit-font-smoothing:antialiased;overflow-x:hidden;padding-bottom:calc(var(--bar-h) + env(safe-area-inset-bottom))}
html.pv-lock,html.pv-lock body{overflow:hidden}
img{display:block;max-width:100%}
a{color:inherit}
[hidden]{display:none!important}
.wrap{max-width:var(--max);margin:0 auto;padding:0 var(--gut)}
.ic{width:1.1em;height:1.1em;flex:none;fill:currentColor}
.skip{position:absolute;left:-999px;top:8px;background:var(--accent);color:var(--accent-ink);padding:8px 12px;border-radius:8px;z-index:99}
.skip:focus{left:8px}
:focus-visible{outline:2px solid var(--accent);outline-offset:3px;border-radius:6px}
h1 em,h2 em{font-style:normal;color:var(--accent)}

/* ------------------------------------------------------------ top --- */
.top{position:sticky;top:0;z-index:20;background:rgba(5,5,5,.82);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);border-bottom:1px solid transparent;transition:border-color .26s}
.top.is-stuck{border-bottom-color:var(--line)}
.top .wrap{display:flex;align-items:center;justify-content:space-between;height:56px;gap:12px}
.brand{display:flex;align-items:center;gap:8px;text-decoration:none;font-weight:800;letter-spacing:.08em;font-size:14px}
.brand img{width:28px;height:28px}
.top nav{display:flex;align-items:center;gap:4px}
.top-link{font-size:14px;color:var(--muted);text-decoration:none;display:inline-flex;align-items:center;gap:6px;padding:10px 10px;border-radius:999px}
.top-link:hover{color:var(--text)}
.top-link--wa{color:#04210f;background:var(--wa);font-weight:700;padding:8px 14px;margin-left:4px}
.top-link--wa:hover{color:#04210f}
@media (max-width:420px){.top-link--hide{display:none}}

/* ----------------------------------------------------------- hero --- */
.hero{position:relative;isolation:isolate;padding:44px 0 0;overflow:hidden}
.hero::before{content:"";position:absolute;inset:-160px -10% auto;height:640px;z-index:-1;pointer-events:none;
  background:radial-gradient(55% 55% at 18% 30%,rgba(0,255,178,.16),transparent 70%),radial-gradient(45% 50% at 92% 10%,rgba(37,211,102,.08),transparent 70%)}
.eyebrow{display:inline-flex;align-items:center;gap:8px;font-size:12px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:var(--accent)}
.eyebrow::before{content:"";width:7px;height:7px;border-radius:50%;background:var(--accent);box-shadow:0 0 0 4px rgba(0,255,178,.14)}
h1{font-size:clamp(36px,9vw,72px);line-height:1.02;letter-spacing:-.03em;margin:14px 0 16px;font-weight:800;max-width:14ch}
.lede{color:#c9c9d0;font-size:clamp(16px,2.2vw,19px);max-width:58ch;margin:0}
.hero-row{display:flex;flex-wrap:wrap;gap:10px;margin-top:24px}
.fresh{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:22px 0 0;font-size:13.5px;color:var(--muted)}
.fresh b{color:#fff;font-weight:700}
.fresh .sep{opacity:.4}
.pulse{position:relative;width:8px;height:8px;border-radius:50%;background:var(--accent);flex:none}
.pulse::after{content:"";position:absolute;inset:0;border-radius:50%;background:var(--accent);animation:pulse 2.2s var(--m-out,ease) infinite}
@keyframes pulse{0%{opacity:.6;transform:scale(1)}70%,100%{opacity:0;transform:scale(2.8)}}

.btn{display:inline-flex;align-items:center;justify-content:center;gap:9px;min-height:50px;padding:0 20px;border-radius:999px;font-weight:700;font-size:15px;text-decoration:none;border:0;cursor:pointer;font-family:inherit}
.btn--accent{background:var(--accent);color:var(--accent-ink)}
.btn--wa{background:var(--wa);color:#04210f}
.btn--ghost{background:transparent;color:var(--text);box-shadow:inset 0 0 0 1px rgba(255,255,255,.22)}
.btn--ghost:hover{box-shadow:inset 0 0 0 1px rgba(255,255,255,.5)}
.btn--sm{min-height:42px;padding:0 16px;font-size:14px}

/* Marquee: real screenshots drifting past. Transform only. */
.mq{margin-top:38px;display:grid;gap:12px;-webkit-mask-image:linear-gradient(90deg,transparent,#000 8%,#000 92%,transparent);mask-image:linear-gradient(90deg,transparent,#000 8%,#000 92%,transparent)}
.mq-row{overflow:hidden}
.mq-track{display:flex;gap:12px;width:max-content;animation:mq calc(var(--n) * 5s) linear infinite;will-change:transform;backface-visibility:hidden}
.mq.is-off .mq-track{animation-play-state:paused}
.mq-row--rev .mq-track{animation-direction:reverse}
@media (hover:hover){.mq:hover .mq-track{animation-play-state:paused}}
.mq-it{flex:none;height:clamp(170px,30vw,240px);aspect-ratio:var(--ar);border-radius:14px;overflow:hidden;background:#141418 center/cover no-repeat;box-shadow:0 0 0 1px var(--line),0 16px 34px -20px rgba(0,0,0,.9)}
.mq-it img{width:100%;height:100%;object-fit:cover}
@keyframes mq{to{transform:translate3d(-50%,0,0)}}

/* Desktop hero: the three newest screenshots, fanned beside the headline. */
.hero-fan{display:none}
@media (min-width:960px){
  .hero-grid{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,.9fr);gap:32px;align-items:center}
  .hero-fan{display:block;position:relative;height:460px}
  .hf{position:absolute;left:50%;top:46%;height:400px;aspect-ratio:var(--ar);border-radius:22px;overflow:hidden;background:#141418 center/cover no-repeat;box-shadow:0 0 0 1px rgba(255,255,255,.12),0 40px 80px -30px rgba(0,0,0,.95);animation:hfIn .42s var(--m-out,ease) both}
  .hf img{width:100%;height:100%;object-fit:cover;object-position:top}
  .hf:nth-child(1){z-index:3;transform:translate(-50%,-50%);animation-delay:.12s}
  .hf:nth-child(2){z-index:2;transform:translate(-118%,-45%) rotate(-8deg);animation-delay:.2s}
  .hf:nth-child(3){z-index:1;transform:translate(18%,-45%) rotate(8deg);animation-delay:.28s}
  .hf-tag{position:absolute;left:50%;bottom:0;transform:translateX(-50%);z-index:4;display:inline-flex;align-items:center;gap:8px;white-space:nowrap;padding:9px 14px;border-radius:999px;font-size:13px;color:#d4d4da;background:rgba(13,13,16,.92);box-shadow:inset 0 0 0 1px var(--line)}
  .hf-tag b{color:#fff}
}
@keyframes hfIn{from{opacity:0;translate:0 18px}}
/* The second copy of each row starts where the first ends, so the loop is seamless:
   the gap after the last item is part of the distance travelled. */
.mq-track{padding-right:12px}

/* ---------------------------------------------------------- stats --- */
.stats{padding:34px 0 6px}
.stat-grid{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(2,1fr);gap:10px}
@media (min-width:760px){.stat-grid{grid-template-columns:repeat(4,1fr)}}
.stat-grid li{padding:18px 16px;border-radius:var(--r);background:var(--surface);box-shadow:inset 0 0 0 1px var(--line)}
.stat-grid b{display:block;font-size:clamp(26px,6vw,38px);line-height:1;font-weight:800;letter-spacing:-.02em;font-variant-numeric:tabular-nums}
.stat-grid span{display:block;margin-top:8px;color:var(--muted);font-size:13.5px}
.stat-src{margin:10px 0 0;color:var(--muted);font-size:12.5px}

/* ------------------------------------------------------- sections --- */
.sec{padding:52px 0 8px}
.sec + .sec{border-top:1px solid var(--line);margin-top:40px}
.kicker{font-size:12px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:var(--muted)}
h2{font-size:clamp(26px,5.6vw,40px);line-height:1.08;letter-spacing:-.02em;margin:6px 0 0;font-weight:800}
.sub{color:#c4c4cb;margin:10px 0 0;max-width:62ch}
.head-row{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:12px 20px;margin-bottom:20px}
.ns{margin-top:18px;color:var(--muted);font-size:14px;max-width:64ch}
.ns a{color:#d9d9df}

/* ------------------------------------------------- shot (shared) --- */
.shot{display:block;width:100%;padding:0;border:0;background:none;color:inherit;text-align:left;cursor:zoom-in;font:inherit}
.frame{position:relative;display:block;aspect-ratio:var(--ar);border-radius:16px;overflow:hidden;background:#141418 center/cover no-repeat;box-shadow:0 0 0 1px var(--line),0 18px 40px -22px rgba(0,0,0,.9)}
.frame img{width:100%;height:100%;object-fit:cover;transition:opacity .32s var(--m-out,ease)}
.js .frame img,.js .mq-it img,.js .fan-it img,.js .q-thumb img{opacity:0}
.js .is-ok{opacity:1!important}
.mq-it img,.fan-it img,.q-thumb img{transition:opacity .32s var(--m-out,ease)}
.frame .zoom{position:absolute;right:10px;bottom:10px;width:34px;height:34px;border-radius:50%;display:grid;place-items:center;background:rgba(5,5,5,.72);color:#fff;transition:transform .26s var(--m-out,ease)}
@media (hover:hover){.shot:hover .zoom{transform:scale(1.1)}}
.new{position:absolute;left:10px;top:10px;padding:4px 9px;border-radius:999px;font-size:11.5px;font-weight:800;letter-spacing:.04em;text-transform:uppercase;background:var(--accent);color:var(--accent-ink);animation:mPop var(--m-slow,.38s) var(--m-out,ease) both}
.cap{display:block;margin-top:11px}
.cap b{display:block;font-size:15px;line-height:1.3;margin-top:7px}
.cap .body{display:block;color:var(--muted);font-size:13.5px;margin-top:3px}
.meta{display:flex;flex-wrap:wrap;gap:6px}
.tag{font-size:11.5px;font-weight:700;padding:4px 9px;border-radius:999px;background:rgba(255,255,255,.07);color:#dcdce2}
.st{display:inline-flex;align-items:center;gap:6px;font-size:11.5px;font-weight:700;padding:4px 9px;border-radius:999px;white-space:nowrap}
.st::before{content:"";width:5px;height:5px;border-radius:50%;background:currentColor}
.st--process{background:rgba(255,255,255,.06);color:#d4d4da;box-shadow:inset 0 0 0 1px var(--line)}
.st--progress{background:rgba(255,207,92,.1);color:var(--warn);box-shadow:inset 0 0 0 1px rgba(255,207,92,.28)}
.st--done{background:rgba(0,255,178,.1);color:var(--accent);box-shadow:inset 0 0 0 1px rgba(0,255,178,.3)}
.st--msg{background:rgba(37,211,102,.1);color:#5fe397;box-shadow:inset 0 0 0 1px rgba(37,211,102,.3)}
.ago{display:block;margin-top:6px;font-size:12.5px;color:var(--muted)}

/* ---------------------------------------------------------- latest --- */
.strip{list-style:none;margin:0 calc(var(--gut) * -1);padding:4px var(--gut) 14px;display:grid;grid-auto-flow:column;grid-auto-columns:min(56vw,200px);gap:14px;overflow-x:auto;overscroll-behavior-x:contain;scroll-snap-type:x mandatory;scroll-padding:0 var(--gut);scrollbar-width:none;align-items:start}
.strip::-webkit-scrollbar{display:none}
.strip > li{scroll-snap-align:start;min-width:0}
.strip .frame{aspect-ratio:320/693}
.strip-nav{display:none;gap:8px}
@media (min-width:900px){.strip-nav{display:flex}}
.round{width:44px;height:44px;border-radius:50%;border:0;display:grid;place-items:center;background:rgba(255,255,255,.08);color:#fff;cursor:pointer}
.round:hover{background:rgba(255,255,255,.16)}
.round[disabled]{opacity:.3;cursor:default}

/* -------------------------------------------------------- services --- */
.svc-grid{display:grid;gap:14px;margin-top:22px}
@media (min-width:700px){.svc-grid{grid-template-columns:repeat(2,1fr)}}
@media (min-width:1040px){.svc-grid{grid-template-columns:repeat(3,1fr)}}
.svc{display:flex;flex-direction:column;border-radius:22px;background:linear-gradient(180deg,var(--surface-2),var(--surface));box-shadow:inset 0 0 0 1px var(--line);overflow:hidden}
.fan{position:relative;height:200px;display:flex;justify-content:center;align-items:flex-end;padding-top:22px;background:radial-gradient(60% 80% at 50% 100%,rgba(0,255,178,.12),transparent 70%)}
.fan-it{position:absolute;bottom:-46px;height:220px;aspect-ratio:var(--ar);border-radius:14px;overflow:hidden;background:#141418 center/cover no-repeat;box-shadow:0 0 0 1px var(--line),0 18px 40px -18px rgba(0,0,0,.95);transition:transform .38s var(--m-out,ease)}
.fan-it img{width:100%;height:100%;object-fit:cover;object-position:top}
.fan-it:nth-child(1){z-index:3;transform:translate3d(0,0,0)}
.fan-it:nth-child(2){z-index:2;transform:translate3d(-58%,14px,0) rotate(-8deg)}
.fan-it:nth-child(3){z-index:1;transform:translate3d(58%,14px,0) rotate(8deg)}
@media (hover:hover){
  .svc:hover .fan-it:nth-child(1){transform:translate3d(0,-8px,0)}
  .svc:hover .fan-it:nth-child(2){transform:translate3d(-66%,8px,0) rotate(-11deg)}
  .svc:hover .fan-it:nth-child(3){transform:translate3d(66%,8px,0) rotate(11deg)}
}
.svc-body{position:relative;z-index:4;padding:18px 18px 20px;background:var(--surface);border-top:1px solid var(--line)}
.svc-ic{width:38px;height:38px;border-radius:12px;display:grid;place-items:center;background:rgba(0,255,178,.1);color:var(--accent);font-size:20px}
.svc h3{margin:12px 0 0;font-size:19px;letter-spacing:-.01em}
.svc p{margin:6px 0 0;color:#c4c4cb;font-size:14.5px}
.svc .svc-n{color:var(--muted);font-size:13.5px}
.svc .svc-n b{color:#fff}
.svc .svc-n .ago{display:inline;margin:0;font-size:inherit}
.svc-cta{display:flex;flex-wrap:wrap;align-items:center;gap:8px 16px;margin-top:16px}
.go-link{display:inline-flex;align-items:center;gap:6px;font-size:14px;font-weight:700;text-decoration:none;color:var(--accent);padding:10px 0}

/* ------------------------------------------------------------ wall --- */
.chips-bar{position:sticky;top:56px;z-index:15;margin:20px calc(var(--gut) * -1) 0;padding:10px var(--gut);background:rgba(5,5,5,.9);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);border-bottom:1px solid transparent}
.chips{display:flex;gap:8px;overflow-x:auto;scrollbar-width:none}
.chips::-webkit-scrollbar{display:none}
.chip{flex:none;display:inline-flex;align-items:center;gap:8px;min-height:42px;padding:0 15px;border-radius:999px;border:0;font:700 14px/1 var(--sans);cursor:pointer;color:#d4d4da;background:transparent;box-shadow:inset 0 0 0 1px var(--line);transition:transform .16s var(--m-out,ease),background-color .26s,color .26s}
.chip b{font-size:12px;color:var(--muted)}
.chip.is-on{background:var(--accent);color:var(--accent-ink);box-shadow:none}
.chip.is-on b{color:var(--accent-ink)}
.wall{list-style:none;margin:18px 0 0;padding:0;columns:2 150px;column-gap:12px}
@media (min-width:640px){.wall{columns:3 180px;column-gap:14px}}
@media (min-width:1000px){.wall{columns:5 180px}}
.wall > li{break-inside:avoid;margin:0 0 18px;display:block}
.wall .cap b{font-size:14px}
.wall .cap .body{display:none}
.wall > li.w-in{animation:wIn .32s var(--m-out,ease)}
@keyframes wIn{from{opacity:0;transform:scale(.97)}}
.wall-count{margin:6px 0 0;color:var(--muted);font-size:13.5px}

/* ------------------------------------------------------- redacted --- */
.cols{display:grid;gap:22px}
@media (min-width:820px){.cols{grid-template-columns:1fr 1fr;gap:40px;align-items:start}}
.ticks{list-style:none;margin:16px 0 0;padding:0;display:grid;gap:8px}
.ticks li{display:flex;gap:10px;align-items:flex-start;color:#d2d2d8;font-size:15px}
.ticks .ic{color:var(--accent);margin-top:4px}

.quotes{list-style:none;margin:22px 0 0;padding:0;columns:1;column-gap:14px}
@media (min-width:640px){.quotes{columns:2}}
@media (min-width:1000px){.quotes{columns:3}}
.quotes > li{break-inside:avoid;margin:0 0 14px}
.q{position:relative;display:flex;flex-direction:column;gap:14px;padding:20px 20px 18px;border-radius:20px;background:linear-gradient(180deg,var(--surface-2),var(--surface));box-shadow:inset 0 0 0 1px var(--line);cursor:zoom-in;transition:transform .16s var(--m-out,ease),box-shadow .26s}
@media (hover:hover){.q:hover{box-shadow:inset 0 0 0 1px rgba(0,255,178,.35)}}
.q-mark{font:800 56px/0.6 Georgia,serif;color:var(--accent);height:22px}
.q-text{font-size:clamp(18px,2.4vw,21px);line-height:1.35;font-weight:700;letter-spacing:-.01em}
.q-foot{display:flex;align-items:center;gap:12px;font-size:13px;color:var(--muted)}
.q-foot b{display:block;color:#e4e4ea;font-size:13.5px}
.q-thumb{flex:none;width:38px;aspect-ratio:var(--ar);max-height:60px;border-radius:8px;overflow:hidden;background:#141418 center/cover no-repeat;box-shadow:0 0 0 1px var(--line)}
.q-thumb img{width:100%;height:100%;object-fit:cover;object-position:top}
.soc-grid{display:grid;gap:12px;margin-top:22px}
@media (min-width:700px){.soc-grid{grid-template-columns:repeat(2,1fr)}}
.soc{display:flex;flex-direction:column;gap:14px;padding:20px;border-radius:20px;text-decoration:none;background:linear-gradient(180deg,var(--surface-2),var(--surface));box-shadow:inset 0 0 0 1px var(--line)}
@media (hover:hover){.soc:hover{box-shadow:inset 0 0 0 1px rgba(0,255,178,.35)}}
.soc-top{display:flex;align-items:center;gap:12px}
.soc-top b{display:block;font-size:17px}
.soc-top span span{display:block;color:var(--muted);font-size:13.5px}
.soc-top .go{margin-left:auto;width:18px;height:18px;color:var(--muted)}
.soc-ic{width:44px;height:44px;border-radius:14px;display:grid;place-items:center;background:rgba(0,255,178,.1);color:var(--accent);font-size:22px;flex:none}
.soc-blurb{color:#c4c4cb;font-size:14.5px}
.soc-stats{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:8px 22px}
.soc-stats b{display:block;font-size:24px;font-weight:800;letter-spacing:-.02em;font-variant-numeric:tabular-nums}
.soc-stats span{display:block;color:var(--muted);font-size:12.5px}
.soc-chk{color:var(--muted);font-size:12px}
.inc{display:grid;gap:10px;margin-top:20px}
@media (min-width:700px){.inc{grid-template-columns:repeat(3,1fr)}}
.inc div{padding:18px;border-radius:16px;background:var(--surface);box-shadow:inset 0 0 0 1px var(--line)}
.inc .ic{width:24px;height:24px;color:var(--accent)}
.inc b{display:block;font-size:16px;margin-top:10px}
.inc span{display:block;color:var(--muted);font-size:13.5px;margin-top:4px}

.more{display:grid;gap:10px;margin-top:20px}
@media (min-width:640px){.more{grid-template-columns:repeat(2,1fr)}}
.more a{display:flex;align-items:center;gap:12px;padding:16px;border-radius:16px;background:var(--surface);box-shadow:inset 0 0 0 1px var(--line);text-decoration:none}
.more a:hover{box-shadow:inset 0 0 0 1px rgba(255,255,255,.25)}
.more b{display:block;font-size:15px}
.more span{display:block;font-size:13px;color:var(--muted)}
.more .ic{width:22px;height:22px;color:var(--accent)}
.more .go{margin-left:auto;width:16px;height:16px;color:var(--muted)}

.close{margin-top:48px;padding:40px 22px;border-radius:26px;text-align:center;background:radial-gradient(80% 120% at 50% 0%,rgba(0,255,178,.14),transparent 70%),var(--surface);box-shadow:inset 0 0 0 1px var(--line)}
.close h2{margin:0}
.close p{color:#c4c4cb;margin:12px auto 0;max-width:52ch}
.close .hero-row{justify-content:center}

.foot{padding:36px 0 28px;color:var(--muted);font-size:13px;display:flex;flex-wrap:wrap;gap:8px 18px}
.foot a{color:var(--muted)}

/* -------------------------------------------------- WhatsApp bar --- */
.wa-bar{position:fixed;left:0;right:0;bottom:0;z-index:30;padding:10px var(--gut) calc(10px + env(safe-area-inset-bottom));background:linear-gradient(to top,rgba(5,5,5,.97) 62%,rgba(5,5,5,0));transform:translate3d(0,110%,0);transition:transform .38s var(--m-out,ease)}
.wa-bar.is-in{transform:none}
html.pv-lock .wa-bar{transform:translate3d(0,110%,0)}
.wa-bar .wrap{display:flex;align-items:center;gap:12px;padding:0}
.wa-bar p{margin:0;font-size:13px;line-height:1.3;color:#cfcfd6;flex:1;min-width:0}
.wa-bar p b{display:block;color:#fff;font-size:14px}
.wa-bar .btn{flex:none;min-height:52px;box-shadow:0 10px 30px -10px rgba(37,211,102,.6)}
@media (max-width:379px){.wa-bar p{display:none}.wa-bar .btn{flex:1}}

/* --------------------------------------------------------- viewer --- */
.pv{position:fixed;inset:0;z-index:50;display:flex;flex-direction:column;background:#040405;opacity:0;visibility:hidden;transition:opacity .24s var(--m-out,ease),visibility 0s linear .24s}
.pv.is-open{opacity:1;visibility:visible;transition:opacity .24s var(--m-out,ease),visibility 0s}
.pv-top,.pv-foot{flex:none;display:flex;align-items:center;gap:10px;padding:10px var(--gut)}
.pv-top{padding-top:calc(10px + env(safe-area-inset-top));justify-content:space-between}
.pv-count{font-size:13px;color:var(--muted);font-variant-numeric:tabular-nums}
.pv-count .m-roll{color:#fff;font-weight:700}
.pv-stage{flex:1;min-height:0;display:flex;align-items:stretch;gap:14px;padding:0 var(--gut);touch-action:pan-y}
.pv-stage > .round{align-self:center;flex:none}
.pv-fig{flex:1;min-width:0;margin:0;display:flex;align-items:center;justify-content:center;transform:scale(.965);transition:transform .32s var(--m-out,ease)}
.pv.is-open .pv-fig{transform:none}
.pv-img{position:relative;border-radius:14px;overflow:hidden;background:#141418 center/cover no-repeat}
.pv-img img{width:100%;height:100%;object-fit:contain;transition:opacity .2s}
.pv-img.is-loading img{opacity:0}
.pv-fig.go-next{animation:pvNext .28s var(--m-out,ease)}
.pv-fig.go-prev{animation:pvPrev .28s var(--m-out,ease)}
@keyframes pvNext{from{opacity:0;transform:translate3d(22px,0,0)}}
@keyframes pvPrev{from{opacity:0;transform:translate3d(-22px,0,0)}}
.pv-cap{flex:none;text-align:center;max-width:560px;margin:0 auto;padding:12px var(--gut) 0}
.pv-cap .meta{justify-content:center}
.pv-cap b{display:block;font-size:15px;margin-top:8px}
.pv-cap .body{display:block;color:#c4c4cb;font-size:13.5px;margin-top:2px}
.pv-cap .pv-note{display:block;color:var(--muted);font-size:12.5px;margin-top:6px}
.pv-foot{justify-content:center;padding-bottom:calc(12px + env(safe-area-inset-bottom))}
.pv-foot .btn{min-height:48px}
@media (max-width:599px){.pv-stage > .round{display:none}}
@media (min-width:600px){.pv-foot .round{display:none}}

@keyframes mPop{from{opacity:0;transform:scale(.85)}}

@media (prefers-reduced-motion:reduce){
  .mq-track{animation:none!important}
  .mq-row{overflow-x:auto;scrollbar-width:none}
  .pulse::after{animation:none!important;opacity:0}
  .wa-bar,.pv,.pv-fig,.frame img,.mq-it img,.fan-it img,.pv-img img,.frame .zoom,.fan-it,.chip{transition:none!important}
  .pv-fig.go-next,.pv-fig.go-prev,.wall > li.w-in,.new,.hf{animation:none!important}
  .pv-fig{transform:none!important}
  .wa-bar{transform:none!important}
  html.pv-lock .wa-bar{visibility:hidden}
}
"""

SPRITE = """<svg width="0" height="0" style="position:absolute" aria-hidden="true">
  <symbol id="i-wa" viewBox="0 0 24 24"><path d="M12.04 2C6.58 2 2.13 6.45 2.13 11.91c0 1.75.46 3.45 1.32 4.95L2.05 22l5.25-1.38a9.9 9.9 0 0 0 4.74 1.21c5.46 0 9.91-4.45 9.91-9.91A9.92 9.92 0 0 0 12.04 2Zm0 18.15c-1.48 0-2.93-.4-4.2-1.15l-.3-.18-3.12.82.83-3.04-.2-.31a8.24 8.24 0 0 1-1.26-4.38c0-4.54 3.7-8.24 8.25-8.24 2.2 0 4.27.86 5.83 2.42a8.18 8.18 0 0 1 2.41 5.83c0 4.54-3.7 8.23-8.24 8.23Zm4.52-6.16c-.25-.12-1.47-.72-1.69-.81-.23-.08-.39-.12-.56.13-.17.24-.64.81-.78.97-.14.17-.29.19-.54.06-.25-.12-1.05-.39-1.99-1.23-.74-.66-1.23-1.47-1.38-1.72-.14-.25-.02-.38.11-.5.11-.11.25-.29.37-.43.13-.15.17-.25.25-.42.08-.17.04-.31-.02-.43-.06-.12-.56-1.34-.76-1.84-.2-.48-.41-.42-.56-.42h-.48c-.17 0-.43.06-.66.31-.22.25-.86.85-.86 2.07 0 1.22.89 2.4 1.01 2.56.12.17 1.75 2.67 4.23 3.74.59.26 1.05.41 1.41.52.59.19 1.13.16 1.56.1.48-.07 1.47-.6 1.67-1.18.21-.58.21-1.07.14-1.18-.06-.1-.22-.16-.47-.28Z"/></symbol>
  <symbol id="i-down" viewBox="0 0 24 24"><path d="M12 16.6 5.4 10l1.4-1.4 5.2 5.2 5.2-5.2 1.4 1.4z"/></symbol>
  <symbol id="i-left" viewBox="0 0 24 24"><path d="M15.4 18.6 8.8 12l6.6-6.6 1.4 1.4L11.6 12l5.2 5.2z"/></symbol>
  <symbol id="i-right" viewBox="0 0 24 24"><path d="M8.6 18.6 7.2 17.2 12.4 12 7.2 6.8l1.4-1.4L15.2 12z"/></symbol>
  <symbol id="i-x" viewBox="0 0 24 24"><path d="M6.4 19 5 17.6 10.6 12 5 6.4 6.4 5l5.6 5.6L17.6 5 19 6.4 13.4 12l5.6 5.6-1.4 1.4-5.6-5.6z"/></symbol>
  <symbol id="i-zoom" viewBox="0 0 24 24"><path d="M5 5h6v2H7v4H5V5Zm8 0h6v6h-2V7h-4V5ZM5 13h2v4h4v2H5v-6Zm12 0h2v6h-6v-2h4v-4Z"/></symbol>
  <symbol id="i-check" viewBox="0 0 24 24"><path d="m9.55 17.65-5.3-5.3 1.4-1.4 3.9 3.9 8.8-8.8 1.4 1.4z"/></symbol>
  <symbol id="i-users" viewBox="0 0 24 24"><path d="M16 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6Zm-8 0a3 3 0 1 0 0-6 3 3 0 0 0 0 6Zm0 2c-2.33 0-7 1.17-7 3.5V19h14v-2.5C15 14.17 10.33 13 8 13Zm8 0c-.29 0-.62.02-.97.05A4.22 4.22 0 0 1 17 16.5V19h6v-2.5c0-2.33-4.67-3.5-7-3.5Z"/></symbol>
  <symbol id="i-phone" viewBox="0 0 24 24"><path d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1l-2.3 2.2Z"/></symbol>
  <symbol id="i-shield" viewBox="0 0 24 24"><path d="M12 2 4 5v6c0 5 3.4 9.7 8 11 4.6-1.3 8-6 8-11V5l-8-3Zm-1.2 14.2-3.5-3.5 1.4-1.4 2.1 2.1 4.9-4.9 1.4 1.4-6.3 6.3Z"/></symbol>
  <symbol id="i-play" viewBox="0 0 24 24"><path d="M10 16.5 16 12l-6-4.5v9ZM12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20Zm0 18a8 8 0 1 1 0-16 8 8 0 0 1 0 16Z"/></symbol>
  <symbol id="i-globe" viewBox="0 0 24 24"><path d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20Zm6.93 6h-2.95a15.6 15.6 0 0 0-1.38-3.56A8 8 0 0 1 18.93 8ZM12 4.04c.83 1.2 1.48 2.53 1.91 3.96h-3.82c.43-1.43 1.08-2.76 1.91-3.96ZM4.26 14a8.2 8.2 0 0 1 0-4h3.38a16.5 16.5 0 0 0 0 4H4.26Zm.82 2h2.95c.32 1.25.78 2.45 1.38 3.56A8 8 0 0 1 5.08 16Zm2.95-8H5.08a8 8 0 0 1 4.33-3.56A15.6 15.6 0 0 0 8.03 8ZM12 19.96c-.83-1.2-1.48-2.53-1.91-3.96h3.82c-.43 1.43-1.08 2.76-1.91 3.96ZM14.34 14H9.66a14.7 14.7 0 0 1 0-4h4.68a14.7 14.7 0 0 1 0 4Zm.25 5.56c.6-1.11 1.06-2.31 1.38-3.56h2.95a8 8 0 0 1-4.33 3.56ZM16.36 14a16.5 16.5 0 0 0 0-4h3.38a8.2 8.2 0 0 1 0 4h-3.38Z"/></symbol>
  <symbol id="i-brush" viewBox="0 0 24 24"><path d="M7 14a3 3 0 0 0-3 3c0 1.31-1.16 2-2 2 .92 1.22 2.49 2 4 2a4 4 0 0 0 4-4 3 3 0 0 0-3-3Zm13.71-9.37-1.34-1.34a1 1 0 0 0-1.41 0L9 12.25 11.75 15l8.96-8.96a1 1 0 0 0 0-1.41Z"/></symbol>
  <symbol id="i-mail" viewBox="0 0 24 24"><path d="M20 4H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2Zm0 4-8 5-8-5V6l8 5 8-5v2Z"/></symbol>
  <symbol id="i-chat" viewBox="0 0 24 24"><path d="M20 2H4a2 2 0 0 0-2 2v18l4-4h14a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2ZM6 9h12v2H6V9Zm8 5H6v-2h8v2Zm4-6H6V6h12v2Z"/></symbol>
  <symbol id="i-lock" viewBox="0 0 24 24"><path d="M18 8h-1V6A5 5 0 0 0 7 6v2H6a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V10a2 2 0 0 0-2-2ZM9 6a3 3 0 0 1 6 0v2H9V6Zm9 14H6V10h12v10Zm-6-3a2 2 0 1 0 0-4 2 2 0 0 0 0 4Z"/></symbol>
  <symbol id="i-refill" viewBox="0 0 24 24"><path d="M12 6v3l4-4-4-4v3a8 8 0 0 0-6.76 12.26L6.7 14.8A6 6 0 0 1 12 6Zm6.76 1.74L17.3 9.2A6 6 0 0 1 12 18v-3l-4 4 4 4v-3a8 8 0 0 0 6.76-12.26Z"/></symbol>
  <symbol id="i-half" viewBox="0 0 24 24"><path fill-rule="evenodd" d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20Zm0 2a8 8 0 0 1 0 16V4Z"/></symbol>
  <symbol id="i-fb" viewBox="0 0 24 24"><path d="M14 13.5h2.5l1-4H14v-2c0-1.03 0-2 2-2h1.5V2.14A28 28 0 0 0 14.64 2C11.93 2 10 3.66 10 6.7v2.8H7v4h3V22h4v-8.5Z"/></symbol>
  <symbol id="i-ig" viewBox="0 0 24 24"><path d="M7.8 2h8.4A5.8 5.8 0 0 1 22 7.8v8.4a5.8 5.8 0 0 1-5.8 5.8H7.8A5.8 5.8 0 0 1 2 16.2V7.8A5.8 5.8 0 0 1 7.8 2Zm-.2 2A3.6 3.6 0 0 0 4 7.6v8.8A3.6 3.6 0 0 0 7.6 20h8.8a3.6 3.6 0 0 0 3.6-3.6V7.6A3.6 3.6 0 0 0 16.4 4H7.6Zm9.65 1.5a1.25 1.25 0 1 1 0 2.5 1.25 1.25 0 0 1 0-2.5ZM12 7a5 5 0 1 1 0 10 5 5 0 0 1 0-10Zm0 2a3 3 0 1 0 0 6 3 3 0 0 0 0-6Z"/></symbol>
</svg>"""

JS = r"""
(function () {
  'use strict';
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var FEED = JSON.parse(document.getElementById('feed').textContent);
  var BASE = '/IMAGES/proof/fast/';
  var DAY = 864e5, now = Date.now();
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  /* Images fade in over their blurred placeholder once decoded. */
  $$('.frame img, .mq-it img, .fan-it img, .q-thumb img').forEach(function (img) {
    function ok() { img.classList.add('is-ok'); }
    if (img.complete && img.naturalWidth) ok();
    else img.addEventListener('load', ok, { once: true });
  });

  /* "Added 17 Nov 2026" becomes "Added 3 days ago" while it is recent, and
     a New badge shows for a week. Worked out on the visitor's clock, so the
     page never claims something is new after it stops being new. */
  function daysAgo(iso) {
    var t = Date.parse(iso + 'T12:00:00');
    return isNaN(t) ? -1 : Math.floor((now - t) / DAY);
  }
  $$('[data-added]').forEach(function (el) {
    var d = daysAgo(el.getAttribute('data-added'));
    if (d < 0 || d > 13) return;
    var t = d === 0 ? 'today' : d === 1 ? 'yesterday' : d + ' days ago';
    el.textContent = el.hasAttribute('data-bare') ? t : 'Added ' + t;
  });
  $$('[data-new]').forEach(function (el) {
    var d = daysAgo(el.getAttribute('data-new'));
    if (d >= 0 && d < 7) el.hidden = false;
  });

  /* Latest strip: arrows on desktop, swipe on phones. */
  var strip = $('#latestStrip');
  var sPrev = $('#latestPrev'), sNext = $('#latestNext');
  function stripEnds() {
    if (!strip || !sPrev) return;
    sPrev.disabled = strip.scrollLeft < 8;
    sNext.disabled = strip.scrollLeft + strip.clientWidth > strip.scrollWidth - 8;
  }
  if (strip && sPrev) {
    [sPrev, sNext].forEach(function (b, k) {
      b.addEventListener('click', function () {
        strip.scrollBy({ left: (k ? 1 : -1) * strip.clientWidth * 0.8, behavior: reduce ? 'auto' : 'smooth' });
      });
    });
    strip.addEventListener('scroll', stripEnds, { passive: true });
    window.addEventListener('resize', stripEnds);
    stripEnds();
  }

  /* ------------------------------------------------------- filter --- */
  var wall = $('#wallList');
  var chips = $$('.chip');
  var countEl = $('#wallN');
  function filter(s, jump) {
    if (!chips.some(function (c) { return c.getAttribute('data-filter') === s; })) s = 'all';
    chips.forEach(function (c) {
      var on = c.getAttribute('data-filter') === s;
      c.classList.toggle('is-on', on);
      c.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    var n = 0;
    $$('li', wall).forEach(function (li) {
      var show = s === 'all' || li.getAttribute('data-s') === s;
      var was = !li.hidden;
      li.hidden = !show;
      if (show) {
        n++;
        if (!was && !reduce) { li.classList.remove('w-in'); void li.offsetWidth; li.classList.add('w-in'); }
      }
    });
    if (window.Motion) window.Motion.roll(countEl, String(n)); else countEl.textContent = n;
    try {
      var u = new URL(window.location.href);
      if (s === 'all') u.searchParams.delete('show'); else u.searchParams.set('show', s);
      history.replaceState(null, '', u.pathname + u.search + u.hash);
    } catch (err) {}
    if (jump) $('#wall').scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' });
  }
  chips.forEach(function (c) {
    c.addEventListener('click', function () { filter(c.getAttribute('data-filter')); });
  });
  $$('.svc [data-filter]').forEach(function (b) {
    b.addEventListener('click', function () { filter(b.getAttribute('data-filter'), true); });
  });
  try {
    var first = new URL(window.location.href).searchParams.get('show');
    if (first) filter(first);
  } catch (err) {}

  /* The WhatsApp bar slides up once the hero buttons scroll away. */
  var bar = $('#waBar');
  var heroRow = $('.hero .hero-row');
  if ('IntersectionObserver' in window && heroRow) {
    new IntersectionObserver(function (es) {
      bar.classList.toggle('is-in', !es[0].isIntersecting);
    }).observe(heroRow);
  } else bar.classList.add('is-in');

  // Stop the drifting rows while they're off screen: no wasted frames
  // competing with the scroll.
  var mqEl = $('.mq');
  if ('IntersectionObserver' in window && mqEl) {
    new IntersectionObserver(function (es) {
      mqEl.classList.toggle('is-off', !es[0].isIntersecting);
    }, { rootMargin: '100px 0px' }).observe(mqEl);
  }

  /* ------------------------------------------------------- viewer --- */
  var pv = $('#pv'), fig = $('#pvFig'), box = $('#pvBox'), src = $('#pvSrc'), img = $('#pvImg');
  var nEl = $('#pvN'), tEl = $('#pvT'), cap = $('#pvCap');
  var list = [], at = 0, opener = null;

  function fit() {
    var s = FEED[list[at]];
    if (!s) return;
    var W = fig.clientWidth, H = fig.clientHeight;
    var w = Math.min(W, H * s.w / s.h, s.w * 3);
    box.style.width = Math.floor(w) + 'px';
    box.style.height = Math.floor(w * s.h / s.w) + 'px';
  }
  function esc(t) { var d = document.createElement('div'); d.textContent = t; return d.innerHTML; }
  function show(k, dir) {
    at = k;
    var s = FEED[list[at]];
    box.className = 'pv-img is-loading lq' + list[at];
    var next = BASE + s.slug + '-720.webp';
    var same = img.getAttribute('src') === next;
    src.srcset = BASE + s.slug + '-720.avif';
    img.src = next;
    img.width = s.w; img.height = s.h;
    if (same && img.complete && img.naturalWidth) box.classList.remove('is-loading');
    img.alt = s.alt;
    var where = [s.platform, s.order].filter(Boolean).join(' · ');
    cap.innerHTML = '<span class="meta"><span class="tag">' + esc(s.svc) + '</span><span class="st ' + s.stc + '">' + esc(s.stage) + '</span></span>' +
      '<b>' + esc(s.title) + '</b><span class="body">' + esc(s.body) + '</span>' +
      '<span class="pv-note">' + esc((where ? where + ' · ' : '') + 'Added ' + s.addedNice) + (s.note ? '<br>' + esc(s.note) : '') + '</span>';
    fit();   // after the caption: its height decides how much room the image gets
    if (window.Motion) window.Motion.roll(nEl, String(at + 1)); else nEl.textContent = at + 1;
    if (dir && !reduce) {
      fig.classList.remove('go-next', 'go-prev');
      void fig.offsetWidth;
      fig.classList.add(dir > 0 ? 'go-next' : 'go-prev');
    }
    $$('.round[data-dir="-1"]', pv).forEach(function (n) { n.disabled = at === 0; });
    $$('.round[data-dir="1"]', pv).forEach(function (n) { n.disabled = at === list.length - 1; });
    // Warm the neighbours so the next swipe is instant.
    [at - 1, at + 1].forEach(function (j) {
      if (list[j] !== undefined) { var p = new Image(); p.src = BASE + FEED[list[j]].slug + '-720.webp'; }
    });
  }
  img.addEventListener('load', function () { box.classList.remove('is-loading'); });
  img.addEventListener('error', function () { box.classList.remove('is-loading'); });
  window.addEventListener('resize', function () { if (pv.classList.contains('is-open')) fit(); });

  function open(btn) {
    var group = btn.closest('[data-group]');
    var btns = $$('.shot', group).filter(function (b) { return b.offsetParent !== null; });
    list = btns.map(function (b) { return +b.getAttribute('data-i'); });
    tEl.textContent = list.length;
    opener = btn;
    pv.classList.add('is-open');
    pv.setAttribute('aria-hidden', 'false');
    document.documentElement.classList.add('pv-lock');
    show(Math.max(0, btns.indexOf(btn)));
    $('#pvX').focus({ preventScroll: true });
  }
  function close() {
    pv.classList.remove('is-open');
    pv.setAttribute('aria-hidden', 'true');
    document.documentElement.classList.remove('pv-lock');
    if (opener) opener.focus({ preventScroll: true });
  }
  function step(d) {
    var j = at + d;
    if (j < 0 || j >= list.length) return;
    show(j, d);
  }

  var warmed = {};
  function warm(b) {
    var s = FEED[+b.getAttribute('data-i')];
    if (!s || warmed[s.slug]) return;
    warmed[s.slug] = 1;
    var p = new Image();
    p.src = BASE + s.slug + '-720.' + (avifOK() ? 'avif' : 'webp');
  }
  // Same format the thumbnails came in: avif where the browser took avif.
  function avifOK() { var t = document.querySelector('.frame img'); return !!(t && /\.avif/.test(t.currentSrc || '')); }
  $$('.shot').forEach(function (b) {
    b.addEventListener('click', function () { open(b); });
    b.addEventListener('pointerenter', function () { warm(b); }, { passive: true });
    b.addEventListener('touchstart', function () { warm(b); }, { passive: true });
  });
  $('#pvX').addEventListener('click', close);
  $$('.round[data-dir]', pv).forEach(function (n) {
    n.addEventListener('click', function () { step(+n.getAttribute('data-dir')); });
  });
  fig.addEventListener('click', function (ev) { if (ev.target === fig) close(); });
  document.addEventListener('keydown', function (ev) {
    if (!pv.classList.contains('is-open')) return;
    if (ev.key === 'Escape') close();
    else if (ev.key === 'ArrowRight') step(1);
    else if (ev.key === 'ArrowLeft') step(-1);
    else if (ev.key === 'Tab') {
      // Keep focus inside the viewer while it is open.
      var f = $$('button,a', pv).filter(function (x) { return !x.disabled && x.offsetParent !== null; });
      var a = f[0], z = f[f.length - 1];
      if (ev.shiftKey && document.activeElement === a) { ev.preventDefault(); z.focus(); }
      else if (!ev.shiftKey && document.activeElement === z) { ev.preventDefault(); a.focus(); }
    }
  });

  /* Swipe between screenshots. */
  var x0 = null, y0 = null, stage = $('#pvStage');
  stage.addEventListener('touchstart', function (ev) { x0 = ev.touches[0].clientX; y0 = ev.touches[0].clientY; }, { passive: true });
  stage.addEventListener('touchend', function (ev) {
    if (x0 === null) return;
    var dx = ev.changedTouches[0].clientX - x0, dy = ev.changedTouches[0].clientY - y0;
    x0 = null;
    if (Math.abs(dx) > 45 && Math.abs(dx) > Math.abs(dy)) step(dx < 0 ? 1 : -1);
  }, { passive: true });
})();
"""

# Find us online: our own public pages, each with what we read off it and when.
def social_card(sp):
    stat = ''.join(f'<li><b>{e(v)}</b><span>{e(k)}</span></li>' for k, v in sp.get('stats', []))
    stat = f'<ul class="soc-stats">{stat}</ul>' if stat else ''
    checked = f'<span class="soc-chk">Checked {nice_date(sp["checked"])}</span>' if sp.get('checked') else ''
    return f'''<a class="soc m-lift" href="{e(sp['href'])}" target="_blank" rel="noopener">
          <span class="soc-top"><span class="soc-ic"><svg class="ic"><use href="#{sp['icon']}"/></svg></span>
            <span><b>{e(sp['name'])}</b><span>{e(sp['handle'])}</span></span><svg class="ic go"><use href="#i-right"/></svg></span>
          <span class="soc-blurb">{e(sp['blurb'])}</span>
          {stat}{checked}
        </a>'''
social_html = '\n        '.join(social_card(sp) for sp in M.get('social', []))

MOTION_CSS = open(os.path.join(ROOT, 'assets', 'motion.css'), encoding='utf-8').read()

# -------------------------------------------------------------- page ---
quotes_sec = '' if not msgs else f'''<section class="sec" id="say" aria-labelledby="say-title">
    <div class="wrap">
      <div class="m-up">
        <span class="kicker">What clients say</span>
        <h2 id="say-title">In their <em>own words</em></h2>
        <p class="sub">We asked clients for honest feedback. These are their replies, word for word. Tap one to see the chat it came from.</p>
      </div>
      <ul class="quotes" data-stagger data-group="say">
        {quotes_html}
      </ul>
    </div>
  </section>

  '''
first = shots[0]
k_live = len(live)
page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<meta name="theme-color" content="#050505">
<title>Why trust us | 97 World</title>
<link rel="preload" href="/assets/fonts/figtree-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/fonts.css">
<meta name="description" content="{N} screenshots from real 97 World orders, newest first. Private details painted over, nothing else changed. Plus the terms every order runs on and people you can ask who aren't us.">
<link rel="canonical" href="https://the97.world/why-us/">
<meta property="og:title" content="Why trust 97 World? Look at the work.">
<meta property="og:description" content="Real screenshots from real orders, newest first. Private details painted over.">
<meta property="og:image" content="https://the97.world/IMAGES/proof/fast/{first['slug']}-720.webp">
<link rel="icon" href="/IMAGES/logo.png" type="image/png">
<link rel="preload" as="image" type="image/avif" fetchpriority="high" imagesrcset="/IMAGES/proof/fast/{first['slug']}-160.avif 160w, /IMAGES/proof/fast/{first['slug']}-320.avif 320w" imagesizes="{by_height(first, 240)}">
<script>document.documentElement.className+=' js'</script>
<style>{MOTION_CSS}</style>
<style>{CSS}{LQ}</style>
</head>
<body>
<a class="skip" href="#latest">Skip to the screenshots</a>

{SPRITE}

<header class="top" data-motion-header>
  <div class="wrap">
    <a class="brand" href="/"><img src="/IMAGES/logo.png" alt="" width="28" height="28">97 WORLD</a>
    <nav aria-label="Page">
      <a class="top-link top-link--hide" href="#wall">All screenshots</a>
      <a class="top-link" href="/trust/">Trust Centre</a>
      <a class="top-link top-link--wa m-press" href="{WA_MSG}" target="_blank" rel="noopener"><svg class="ic"><use href="#i-wa"/></svg> Chat</a>
    </nav>
  </div>
</header>

<main>
  <section class="hero">
    <div class="wrap hero-grid">
      <div class="hero-text">
      <span class="eyebrow m-swap">Why trust 97 World</span>
      <h1 class="m-swap" style="animation-delay:60ms">Don't take our word. <em>Look at the work.</em></h1>
      <p class="lede m-swap" style="animation-delay:120ms">{N} screenshots from real 97 World orders and chats, newest first. Names, photos, numbers and amounts are covered with solid blocks. Nothing else is changed.</p>
      <div class="hero-row m-swap" style="animation-delay:180ms">
        <a class="btn btn--accent m-press" href="#latest">See the newest <svg class="ic"><use href="#i-down"/></svg></a>
        <a class="btn btn--ghost m-press" href="{VIP}" target="_blank" rel="noopener"><svg class="ic"><use href="#i-users"/></svg> Ask a past client</a>
      </div>
      <p class="fresh m-swap" style="animation-delay:240ms"><span class="pulse" aria-hidden="true"></span>Last added <b><time class="ago" style="display:inline;margin:0;font-size:inherit;color:inherit" datetime="{first['added']}" data-added="{first['added']}" data-bare>{latest_date}</time></b><span class="sep">·</span>{N} screenshots<span class="sep">·</span>{k_live} service{'s' if k_live != 1 else ''}</p>
      </div>
      <div class="hero-fan" aria-hidden="true">{hero_fan}<span class="hf-tag"><span class="pulse"></span>Newest screenshot · <b><time datetime="{first['added']}" data-added="{first['added']}" data-bare>{latest_date}</time></b></span></div>
    </div>
    <div class="mq" aria-hidden="true">{mq}</div>
  </section>

  <section class="stats" aria-label="97 World in numbers">
    <div class="wrap">
      <ul class="stat-grid" data-stagger>
        <li><b class="anim-counter" data-target="2000" data-suffix="+">2,000+</b><span>Active clients</span></li>
        <li><b class="anim-counter" data-target="10000" data-suffix="+">10,000+</b><span>Payments processed</span></li>
        <li><b>2022</b><span>Serving East Africa since</span></li>
        <li><b>30 days</b><span>Refill cover on followers</span></li>
      </ul>
    </div>
  </section>

  {quotes_sec}<section class="sec" id="latest" aria-labelledby="latest-title">
    <div class="wrap">
      <div class="head-row">
        <div class="m-up">
          <span class="kicker">Just added</span>
          <h2 id="latest-title">The newest <em>screenshots</em></h2>
          <p class="sub">Straight from our WhatsApp chats and our clients' accounts. Each one is labelled for what it shows, so a sales chat is never passed off as a result.</p>
        </div>
        <div class="strip-nav">
          <button type="button" class="round m-press" id="latestPrev" aria-label="Scroll back"><svg class="ic"><use href="#i-left"/></svg></button>
          <button type="button" class="round m-press" id="latestNext" aria-label="Scroll on"><svg class="ic"><use href="#i-right"/></svg></button>
        </div>
      </div>
      <ol class="strip" id="latestStrip" data-stagger data-group="latest">
{latest_html}
      </ol>
    </div>
  </section>

  <section class="sec" id="services" aria-labelledby="svc-title">
    <div class="wrap">
      <div class="m-up">
        <span class="kicker">By service</span>
        <h2 id="svc-title">Recent work, <em>service by service</em></h2>
        <p class="sub">What clients have ordered from us lately, with the screenshots to show for it.</p>
      </div>
      <div class="svc-grid" data-stagger>
        {svc_html}
      </div>
      {empty_line}
    </div>
  </section>

  <section class="sec" id="wall" aria-labelledby="wall-title">
    <div class="wrap">
      <div class="m-up">
        <span class="kicker">Every screenshot</span>
        <h2 id="wall-title">The whole <em>wall</em></h2>
        <p class="sub">Tap any screenshot to see it full size.</p>
      </div>
      <div class="chips-bar"><div class="chips" role="group" aria-label="Show screenshots for">{chips}</div></div>
      <ul class="wall" id="wallList" data-group="wall">
{wall_html}
      </ul>
      <p class="wall-count" aria-live="polite">Showing <span class="m-roll" id="wallN">{N}</span> of {N}</p>
    </div>
  </section>

  <section class="sec" aria-labelledby="red-title">
    <div class="wrap cols">
      <div class="m-up">
        <span class="kicker">Why parts are blacked out</span>
        <h2 id="red-title">We hide their details. <em>We'd hide yours too.</em></h2>
        <p class="sub">So nobody can be identified, everything personal is covered with solid blocks: covered, not blurred, so it can't be undone. Nothing else in a screenshot is changed.</p>
      </div>
      <ul class="ticks" data-stagger>
        <li><svg class="ic"><use href="#i-check"/></svg>Names, profile photos and bios</li>
        <li><svg class="ic"><use href="#i-check"/></svg>Phone numbers and contact names</li>
        <li><svg class="ic"><use href="#i-check"/></svg>Amounts paid and transaction IDs</li>
        <li><svg class="ic"><use href="#i-check"/></svg>Our own Mobile Money number</li>
        <li><svg class="ic"><use href="#i-check"/></svg>Hidden photo data (location, device)</li>
      </ul>
    </div>
  </section>

  <section class="sec" aria-labelledby="terms-title">
    <div class="wrap">
      <div class="m-up">
        <span class="kicker">Every order</span>
        <h2 id="terms-title">The terms <em>don't change</em></h2>
      </div>
      <div class="inc" data-stagger>
        <div><svg class="ic"><use href="#i-lock"/></svg><b>No password, ever</b><span>We deliver to your public link or handle. We never ask for a login.</span></div>
        <div><svg class="ic"><use href="#i-half"/></svg><b>Growth orders: half to start</b><span>The balance is due after the agreed delivery is finished on your account.</span></div>
        <div><svg class="ic"><use href="#i-refill"/></svg><b>30-day refill</b><span>Followers, subscribers or members that drop off inside 30 days are topped back up, free.</span></div>
      </div>
    </div>
  </section>

  <section class="sec" id="online" aria-labelledby="online-title">
    <div class="wrap">
      <div class="m-up">
        <span class="kicker">Find us online</span>
        <h2 id="online-title">Our pages are <em>public</em></h2>
        <p class="sub">Where we post our work as it happens. Check how long we've been posting, and read the comments: those are the part we don't control.</p>
      </div>
      <div class="soc-grid" data-stagger>
        {social_html}
      </div>
    </div>
  </section>

  <section class="sec" aria-labelledby="ask-title">
    <div class="wrap">
      <div class="m-up">
        <span class="kicker">Still not sure?</span>
        <h2 id="ask-title">Ask someone who <em>isn't us</em></h2>
        <p class="sub">The places our customers actually are. Nobody there is obliged to be nice about us.</p>
      </div>
      <div class="more" data-stagger>
        <a class="m-lift" href="{VIP}" target="_blank" rel="noopener"><svg class="ic"><use href="#i-users"/></svg><span><b>Our VIP group</b><span>Post a question to past customers before you buy</span></span><svg class="ic go"><use href="#i-right"/></svg></a>
        <a class="m-lift" href="tel:+256762193386"><svg class="ic"><use href="#i-phone"/></svg><span><b>Call us</b><span>+256 762 193 386 · a person answers, in Kampala</span></span><svg class="ic go"><use href="#i-right"/></svg></a>
        <a class="m-lift" href="/trust/"><svg class="ic"><use href="#i-shield"/></svg><span><b>Trust Centre</b><span>Five questions to ask any seller, us included</span></span><svg class="ic go"><use href="#i-right"/></svg></a>
      </div>

      <div class="close m-up">
        <h2>Seen enough? <em>Let's talk.</em></h2>
        <p>Everything starts with a message, and nothing is charged until we've agreed it with you.</p>
        <div class="hero-row">
          <a class="btn btn--wa m-press" href="{WA_MSG}" target="_blank" rel="noopener"><svg class="ic"><use href="#i-wa"/></svg> Chat on WhatsApp</a>
          <a class="btn btn--ghost m-press" href="/growth/">See prices</a>
        </div>
      </div>
    </div>
  </section>
</main>

<footer class="wrap foot">
  <span>© 2026 97 World · Kampala</span>
  <a href="/proof/">Client proof</a>
  <a href="/trust/">Trust Centre</a>
  <a href="/terms-of-service/">Terms</a>
  <a href="/privacy-policy/">Privacy</a>
</footer>

<div class="wa-bar" id="waBar">
  <div class="wrap">
    <p><b>Seen enough?</b>Ask us anything before you pay.</p>
    <a class="btn btn--wa m-press" href="{WA_MSG}" target="_blank" rel="noopener"><svg class="ic"><use href="#i-wa"/></svg> Chat on WhatsApp</a>
  </div>
</div>

<div class="pv" id="pv" role="dialog" aria-modal="true" aria-label="Screenshot viewer" aria-hidden="true">
  <div class="pv-top">
    <span class="pv-count" aria-live="polite"><span class="m-roll" id="pvN">1</span> of <span id="pvT">1</span></span>
    <button type="button" class="round m-press" id="pvX" aria-label="Close viewer"><svg class="ic"><use href="#i-x"/></svg></button>
  </div>
  <div class="pv-stage" id="pvStage">
    <button type="button" class="round m-press" data-dir="-1" aria-label="Previous screenshot"><svg class="ic"><use href="#i-left"/></svg></button>
    <figure class="pv-fig" id="pvFig">
      <div class="pv-img is-loading" id="pvBox">
        <picture>
          <source type="image/avif" id="pvSrc">
          <img id="pvImg" alt="" decoding="async">
        </picture>
      </div>
    </figure>
    <button type="button" class="round m-press" data-dir="1" aria-label="Next screenshot"><svg class="ic"><use href="#i-right"/></svg></button>
  </div>
  <div class="pv-cap" id="pvCap"></div>
  <div class="pv-foot">
    <button type="button" class="round m-press" data-dir="-1" aria-label="Previous screenshot"><svg class="ic"><use href="#i-left"/></svg></button>
    <a class="btn btn--wa m-press" href="{WA_MSG}" target="_blank" rel="noopener"><svg class="ic"><use href="#i-wa"/></svg> Ask about this</a>
    <button type="button" class="round m-press" data-dir="1" aria-label="Next screenshot"><svg class="ic"><use href="#i-right"/></svg></button>
  </div>
</div>

<script type="application/json" id="feed">{feed_json}</script>
<script>{JS}</script>
<script src="/assets/motion.js" defer></script>
</body>
</html>
'''

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write(page)
print(f'why-us/index.html: {N} screenshots, {k_live} service(s) with proof, {len(page) // 1024} KB')
