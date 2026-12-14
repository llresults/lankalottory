#!/usr/bin/env python3
"""Static site generator: reads data/ and writes the full website to dist/."""
import json, html, shutil
from datetime import datetime
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import urlparse, quote

ROOT = Path(__file__).parent
OUT = ROOT / "dist"
rd = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
cfg, lotteries = rd("data/site.json"), rd("data/lotteries.json")
SITE_URL = cfg["base_url"].rstrip("/")
BASE = urlparse(SITE_URL).path.rstrip("/")
ADS = (ROOT / "ads.html").read_text(encoding="utf-8") if (ROOT / "ads.html").exists() else ""
esc = html.escape
FAVICON = "data:image/svg+xml," + quote("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🎱</text></svg>")


def nice(d):
    return datetime.strptime(d, "%Y-%m-%d").strftime("%d %B %Y").lstrip("0")


def load_draws(slug):
    d = ROOT / "data/draws" / slug
    items = [json.loads(p.read_text(encoding="utf-8")) for p in d.glob("*.json")] if d.exists() else []
    num = lambda x: int(x["draw_no"]) if str(x["draw_no"]).isdigit() else 0
    return sorted(items, key=lambda x: (x["date"], num(x)), reverse=True)


def logo(l, size=56):
    for ext in ("png", "webp", "svg", "jpg", "jpeg", "gif"):
        if (ROOT / f"assets/logos/{l['slug']}.{ext}").exists():
            return (f'<img class="logo" src="{BASE}/assets/logos/{l["slug"]}.{ext}" '
                    f'alt="{esc(l["name"])} logo" width="{size}" height="{size}" loading="lazy">')
    return f'<span class="logo badge" style="--c:{l.get("color", "#29d3ff")}" aria-hidden="true">{esc(l["name"][0])}</span>'


def _ball(n):
    n = str(n)
    return f'<span class="ball{" wide" if len(n) > 3 else ""}">{esc(n)}</span>'


def balls(draw, cls=""):
    rows = draw.get("groups") or [draw["numbers"]]
    out = "".join(f'<div class="balls {cls}" aria-label="Winning numbers">{"".join(_ball(n) for n in r)}</div>' for r in rows)
    for e in draw.get("extras", []):
        out += f'<p class="meta">{esc(e["label"])}</p><div class="balls xt">{"".join(_ball(n) for n in e["values"])}</div>'
    return out


def plain(draw):
    return " ".join(map(str, draw["numbers"]))


def write(path, content):
    p = OUT / path.strip("/") / "index.html" if not path.endswith((".xml", ".txt", ".json", ".html")) else OUT / path.strip("/")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def crumbs(items):
    """items: [(name, path)]; returns (visible html, JSON-LD)."""
    vis = " › ".join(f'<a href="{BASE}{p}">{esc(n)}</a>' for n, p in items[:-1]) + (" › " if len(items) > 1 else "") + esc(items[-1][0])
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": f"{SITE_URL}{p}"} for i, (n, p) in enumerate(items)]}
    return f'<nav class="crumbs" aria-label="Breadcrumb">{vis}</nav>', ld


def page(path, title, desc, body, ld=None):
    url = f"{SITE_URL}{path}"
    lds = ld if isinstance(ld, list) else ([ld] if ld else [])
    ld_tag = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in lds)
    ga = cfg.get("ga_id")
    ga_tag = (f'<script async src="https://www.googletagmanager.com/gtag/js?id={ga}"></script>'
              f'<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}'
              f'gtag("js",new Date());gtag("config","{ga}")</script>') if ga else ""
    return f'''<!doctype html>
<html lang="en" data-base="{BASE}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(cfg["name"])}">
<meta property="og:locale" content="en_LK">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="theme-color" content="#0a1020">
<link rel="icon" href="{FAVICON}">
<link rel="alternate" type="application/rss+xml" title="{esc(cfg["name"])} feed" href="{BASE}/feed.xml">
<link rel="stylesheet" href="{BASE}/assets/style.css">
{ld_tag}{ga_tag}
</head>
<body>
<header class="top"><a class="brand" href="{BASE}/"><span class="dot"></span>{esc(cfg["name"])}</a>
<nav><a href="{BASE}/">Home</a><a href="{BASE}/about/">About</a><a href="{BASE}/privacy/">Privacy</a><a href="{BASE}/contact/">Contact</a></nav></header>
<main>{body}</main>
<footer><p>{esc(cfg["name"])} is an independent information website. It is <strong>not</strong> the official website of the National Lotteries Board (NLB) or the Development Lotteries Board (DLB). Results are unofficial: always confirm with the official result sheet at <a href="https://www.nlb.lk" rel="noopener nofollow">nlb.lk</a> or <a href="https://www.dlb.lk" rel="noopener nofollow">dlb.lk</a>. Logos and names belong to their owners. Participants must be 18 or older.</p>
<p><a href="{BASE}/feed.xml">RSS feed</a> · &copy; {esc(cfg["name"])}</p></footer>
<script src="{BASE}/assets/app.js" defer></script>
</body></html>'''


def ad():
    return f'<aside class="ad" aria-label="Advertisement">{ADS}</aside>' if ADS.strip() else ""


def sample_note(draw):
    return '<p class="note">Sample data for layout testing. Not a real result.</p>' if draw.get("sample") else ""


def row_list(items):
    """items: [(lottery, draw)] -> list with logo, name, draw no and the winning numbers in each row."""
    out = ""
    for l, d in items:
        out += (f'<li class="rrow"><a class="rhead" href="{BASE}/{l["slug"]}/draw-{d["draw_no"]}/">{logo(l, 40)}'
                f'<span><strong>{esc(l["name"])}</strong> <small>Draw {esc(str(d["draw_no"]))} · {esc(nice(d["date"]))}</small></span></a>'
                f'{balls(d, "sm")}</li>')
    return f'<ul class="rlist">{out}</ul>'


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "assets", OUT / "assets")
    urls, index, all_draws = [("/", "daily")], [], []
    by_org = {"NLB": [], "DLB": []}
    picks = []

    for l in lotteries:
        draws = load_draws(l["slug"])
        picks.append(f'<label class="pick"><input type="radio" name="lot" value="{l["slug"]}" required>'
                     f'{logo(l, 44)}<span>{esc(l["name"])}<small>{esc(l.get("name_si", ""))}</small></span></label>')
        if not draws:
            continue
        latest = draws[0]
        lp = f'/{l["slug"]}/'
        urls.append((lp, "daily"))
        all_draws += [(l, d) for d in draws]
        by_org[l["org"]].append(f'''<a class="card" href="{BASE}{lp}draw-{latest["draw_no"]}/">
<div class="chead">{logo(l)}<div><h3>{esc(l["name"])}</h3><p>{esc(l.get("name_si", ""))}</p></div></div>
<p class="meta">Draw {esc(str(latest["draw_no"]))} · {esc(nice(latest["date"]))}</p>{balls(latest)}</a>''')

        aka = l.get("aliases", [])
        aka_html = f'<p class="muted">Also searched as: {esc(", ".join(aka))}</p>' if aka else ""
        cb, cld = crumbs([("Home", "/"), (l["name"], lp)])
        intro = (f'<p>Latest {esc(l["name"])} ({esc(l.get("name_si", ""))}) results from the {l["org"]}, with every draw we have recorded. '
                 f'Open a draw to check your ticket.</p>')
        write(lp, page(lp, f'{l["name"]} Results ({l.get("name_si", "")}) - Latest & Past Draws | {cfg["name"]}',
                       f'Latest {l["name"]} ({l.get("name_si", "")}) lottery results and past draws. Check any draw by number or date.',
                       f'{cb}<h1>{logo(l, 64)} {esc(l["name"])} results</h1>{aka_html}{intro}{ad()}{row_list([(l, d) for d in draws])}', cld))

        for i, d in enumerate(draws):
            dp = f'{lp}draw-{d["draw_no"]}/'
            urls.append((dp, "monthly"))
            index.append({"l": l["slug"], "n": str(d["draw_no"]), "d": d["date"], "u": dp})
            title = f'{l["name"]} Draw {d["draw_no"]} Result - {nice(d["date"])} | {l.get("name_si", "")}'
            desc = f'{l["name"]} ({l.get("name_si", "")}) draw {d["draw_no"]} result for {nice(d["date"])}. Winning numbers: {plain(d)}.'
            cb, cld = crumbs([("Home", "/"), (l["name"], lp), (f'Draw {d["draw_no"]}', dp)])
            art = {"@context": "https://schema.org", "@type": "Article", "headline": title, "datePublished": d["date"],
                   "inLanguage": "en", "mainEntityOfPage": f"{SITE_URL}{dp}", "publisher": {"@type": "Organization", "name": cfg["name"]}}
            share = quote(f'{l["name"]} draw {d["draw_no"]} ({nice(d["date"])}) result: {plain(d)}\n{SITE_URL}{dp}')
            nav = ""
            if i + 1 < len(draws):
                nav += f'<a href="{BASE}{lp}draw-{draws[i + 1]["draw_no"]}/">← Previous draw ({esc(str(draws[i + 1]["draw_no"]))})</a> '
            if i > 0:
                nav += f'<a href="{BASE}{lp}draw-{draws[i - 1]["draw_no"]}/">Next draw ({esc(str(draws[i - 1]["draw_no"]))}) →</a>'
            body = f'''{cb}<article><h1>{logo(l, 64)} {esc(l["name"])} · Draw {esc(str(d["draw_no"]))}</h1>
<p class="meta">{esc(l.get("name_si", ""))} · <a href="{BASE}/date/{d["date"]}/">{esc(nice(d["date"]))}</a></p>{sample_note(d)}{balls(d)}
<p><a class="btn" href="https://wa.me/?text={share}" rel="noopener nofollow">Share on WhatsApp</a></p>{ad()}
<form id="check" class="panel"><h2>Check your ticket</h2>
<label>Your ticket numbers / letter<input name="ticket" placeholder="e.g. A 12 34 56 78" autocomplete="off" required></label>
<button>Check</button><p id="check-out" role="status"></p></form>
<script id="win" type="application/json">{json.dumps(d["numbers"])}</script>
<p class="muted">This only matches the numbers you type against the winning numbers. Prize rules differ for each lottery, so confirm with the official result sheet.</p>
<p class="pn">{nav}</p><p><a href="{BASE}{lp}">All {esc(l["name"])} draws</a></p></article>'''
            write(dp, page(dp, title, desc, body, [art, cld]))

    # results by date
    dates = sorted({d["date"] for _, d in all_draws}, reverse=True)
    for dt in dates:
        dp = f"/date/{dt}/"
        urls.append((dp, "monthly"))
        items = sorted([(l, d) for l, d in all_draws if d["date"] == dt], key=lambda x: (x[0]["org"] != "NLB", x[0]["name"]))
        cb, cld = crumbs([("Home", "/"), (f"Results {nice(dt)}", dp)])
        write(dp, page(dp, f"Sri Lanka Lottery Results - {nice(dt)} (NLB & DLB) | {cfg['name']}",
                       f"All NLB and DLB lottery results for {nice(dt)}: {', '.join(l['name'] for l, _ in items)}.",
                       f'{cb}<h1>Lottery results · {esc(nice(dt))}</h1>{ad()}{row_list(items)}', cld))

    latest_date = dates[0] if dates else ""
    sections = "".join(f'<section><h2>{t} lotteries</h2><div class="grid">{"".join(by_org[o])}</div></section>'
                       for o, t in (("NLB", "NLB"), ("DLB", "DLB")) if by_org[o])
    day_links = "".join(f'<a href="{BASE}/date/{dt}/">{esc(nice(dt))}</a>' for dt in dates[:14])
    faq = [("Are these the official results?", "No. This is an independent website. We copy results from the official NLB and DLB pages, but you must always confirm a prize with the official result sheet."),
           ("How do I check an older draw?", "Choose the lottery, then enter the draw number or the draw date. Every draw has its own page."),
           ("How do I check my ticket?", "Open the draw page and type your ticket numbers into the checker. It compares them with the winning numbers in your browser.")]
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}
    site_ld = {"@context": "https://schema.org", "@type": "WebSite", "name": cfg["name"], "url": f"{SITE_URL}/"}
    faq_html = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in faq)
    home = f'''<section class="hero"><h1>Sri Lanka Lottery Results · {esc(nice(latest_date)) if latest_date else "Today"}</h1>
<p>ශ්‍රී ලංකාවේ NLB සහ DLB ලොතරැයි ප්‍රතිඵල. Latest winning numbers for every active lottery, on one page.</p></section>
{sections}{ad()}
<form id="search" class="panel"><h2>Find an older draw</h2>
<div class="picks">{"".join(picks)}</div>
<div class="row"><label>Draw number<input name="drawno" inputmode="numeric" placeholder="e.g. 4641"></label>
<label>or draw date<input name="date" type="date"></label></div>
<button>Show result</button><p id="search-out" role="status"></p></form>
<section><h2>Results by date</h2><div class="days">{day_links}</div></section>
<section class="faq"><h2>Questions</h2>{faq_html}</section>'''
    write("/", page("/", f'Sri Lanka Lottery Results Today - NLB & DLB | {cfg["name"]}',
                    f'NLB and DLB lottery results for {nice(latest_date)} and every past draw. Govisetha, Mahajana Sampatha, Mega Power, Lagna Wasana, Super Ball and more. ලොතරැයි ප්‍රතිඵල.' if latest_date else 'Sri Lanka lottery results.',
                    home, [site_ld, faq_ld]))

    about = "<h1>About</h1><p>We publish NLB and DLB lottery results for convenience. We are not affiliated with either board. Results are collected from the boards' public result pages; mistakes can happen, so check the official sheet before claiming a prize.</p>"
    priv = "<h1>Privacy policy</h1><p>This site does not ask you to sign in. Ticket numbers you type are checked in your browser and are not sent to us. Advertising partners and analytics may use cookies to show ads and measure traffic; you can control cookies in your browser settings.</p>"
    cont = f"<h1>Contact</h1><p>Found a mistake in a result? Email us at {esc(cfg.get('contact_email', 'your-email@example.com'))}.</p>"
    for p, t, b in (("/about/", "About", about), ("/privacy/", "Privacy Policy", priv), ("/contact/", "Contact", cont)):
        urls.append((p, "yearly"))
        write(p, page(p, f'{t} | {cfg["name"]}', f'{t} for {cfg["name"]}.', b))

    (OUT / "search-index.json").write_text(json.dumps(index, separators=(",", ":")), encoding="utf-8")
    sm = "".join(f"<url><loc>{SITE_URL}{u}</loc><changefreq>{c}</changefreq></url>" for u, c in urls)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n")
    newest = sorted(all_draws, key=lambda x: (x[1]["date"], x[1]["draw_no"]), reverse=True)[:30]
    items = "".join(
        f'<item><title>{esc(l["name"])} draw {esc(str(d["draw_no"]))} - {esc(nice(d["date"]))}</title>'
        f'<link>{SITE_URL}/{l["slug"]}/draw-{d["draw_no"]}/</link><guid>{SITE_URL}/{l["slug"]}/draw-{d["draw_no"]}/</guid>'
        f'<pubDate>{format_datetime(datetime.strptime(d["date"], "%Y-%m-%d").replace(hour=20))}</pubDate>'
        f'<description>{esc(plain(d))}</description></item>' for l, d in newest)
    write("feed.xml", f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{esc(cfg["name"])}</title><link>{SITE_URL}/</link>'
                      f'<description>Latest NLB and DLB lottery results</description>{items}</channel></rss>')
    write("404.html", page("/404.html", "Page not found", "Page not found.", f'<h1>Page not found</h1><p><a href="{BASE}/">Back to the latest results</a></p>'))
    print(f"Built {len(index)} draw pages, {len(dates)} date pages, {len(urls)} URLs -> {OUT}")


if __name__ == "__main__":
    main()
