#!/usr/bin/env python3
"""Collect NLB and DLB results into data/draws/<lottery>/<draw_no>.json.

Automatic (run by GitHub Actions):   python scraper/scrape.py
Manual fallback (always works):      python scraper/scrape.py add govisetha 4641 2026-12-12 G 03 04 69 79

Both official home/result pages show only the latest draw of each lottery, so
history builds up from the day the workflow starts running. Existing draws are
never overwritten. Anything the parsers cannot read is skipped and printed.
"""
import json, re, sys, urllib.request
from urllib.parse import quote, urljoin
from datetime import datetime
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "draws"
LOTS = {l["slug"] for l in json.loads((DATA.parent / "lotteries.json").read_text(encoding="utf-8"))}
UA = {"User-Agent": "Mozilla/5.0 (results-bot)"}
LOGOS = Path(__file__).resolve().parent.parent / "assets" / "logos"


def save_draw(slug, draw_no, date, numbers, extras=None, groups=None):
    """Validate, then write one draw. Never overwrites an existing draw."""
    if slug not in LOTS:
        raise ValueError(f"Unknown lottery: {slug}")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        raise ValueError(f"Bad date: {date}")
    if not str(draw_no).isdigit() or not numbers:
        raise ValueError("Bad draw number or empty numbers")
    path = DATA / slug / f"{draw_no}.json"
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = {"lottery": slug, "draw_no": str(draw_no), "date": date, "numbers": [str(n) for n in numbers]}
    if groups and len(groups) > 1:
        doc["groups"] = [[str(n) for n in g] for g in groups]
    if extras:
        doc["extras"] = extras
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    return True


def _get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode("utf-8", "replace")


def _store(rows):
    added = 0
    for slug, no, date, nums, extras, groups in rows:
        if slug not in LOTS or not (2 <= len(nums) <= 12):
            print(f"skipped (check parser): {slug} {no} {nums}")
            continue
        try:
            added += save_draw(slug, no, date, nums, extras, groups)
        except ValueError as e:
            print(f"skipped: {slug} {no}: {e}")
    return added


def _save_logos(found, base):
    """Download each lottery logo once into assets/logos/<slug>.<ext> (skips ones already there)."""
    saved = 0
    LOGOS.mkdir(parents=True, exist_ok=True)
    for slug, src in found.items():
        if slug not in LOTS or any(LOGOS.glob(f"{slug}.*")):
            continue
        ext = re.search(r"\.(png|jpe?g|webp|gif|svg)(?:\?|$)", src, re.I)
        if not ext:
            continue
        try:
            url = quote(urljoin(base, src), safe=":/%?&=#")
            data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()
        except Exception as e:
            print(f"logo skipped: {slug}: {e}")
            continue
        if len(data) > 300:
            (LOGOS / f"{slug}.{ext.group(1).lower()}").write_bytes(data)
            saved += 1
    return saved


def parse_nlb_logos(page):
    out = {}
    for b in LBOX.findall(page):
        slug = re.search(r'results/([a-z0-9\-]+)"[^>]*>\s*Read All', b)
        img = re.search(r'<img[^>]*src="([^"]+)"', b)
        if slug and img:
            out[slug.group(1)] = img.group(1)
    return out


def parse_dlb_logos(page):
    out = {}
    pat = re.compile(r'<p class="lottery_n_d">(.*?)</p>.*?<ul class="result_detail">(.*?)</ul>', re.S)
    for m in pat.finditer(re.sub(r"<!--.*?-->", "", page, flags=re.S)):
        name = re.match(r"\s*(.+?)\s+-\s+\d+", re.sub(r"\s+", " ", m.group(1)))
        img = re.search(r'<img[^>]*src="([^"]+)"[^>]*class="img-responsive lot_img"', m.group(2))
        if name and img:
            out[name.group(1).lower().replace(" ", "-")] = img.group(1)
    return out


# ---------------------------------------------------------------- NLB
NLB_RESULTS = "https://www.nlb.lk/results"
LBOX = re.compile(r'<li class="lbox">(.*?)</li>\s*(?=<li class="lbox">|</ul>)', re.S)


def parse_nlb_results(page):
    """[(slug, draw_no, 'YYYY-MM-DD', numbers, extras, groups)] from nlb.lk/results."""
    out = []
    for b in LBOX.findall(page):
        h4 = re.search(r"<h4>(.*?)</h4>", b, re.S)
        slug = re.search(r'results/([a-z0-9\-]+)"[^>]*>\s*Read All', b)
        bb = re.search(r'<div class="BB">(.*?)</div>', b, re.S)
        if not (h4 and slug and bb):
            continue
        spans = [re.sub(r"<[^>]+>", "", x).strip() for x in re.findall(r"<span>(.*?)</span>", h4.group(1), re.S)]
        if len(spans) < 3:
            continue
        date = datetime.strptime(spans[2], "%A %B %d, %Y").strftime("%Y-%m-%d")
        groups, extras, label = [], [], None
        for m in re.finditer(r'<span>(.*?)</span>|<ol class="B">(.*?)</ol>', bb.group(1), re.S):
            if m.group(1) is not None:
                label = m.group(1).strip()
                continue
            vals = [v.strip() for v in re.findall(r"<li [^>]*>(.*?)</li>", m.group(2), re.S) if v.strip()]
            if label:
                extras.append({"label": label, "values": vals})
                label = None
            elif vals:
                groups.append(vals)
        out.append((slug.group(1), spans[1], date, [n for g in groups for n in g], extras, groups))
    return out


def fetch_nlb():
    page = _get(NLB_RESULTS)
    _save_logos(parse_nlb_logos(page), NLB_RESULTS)
    return _store(parse_nlb_results(page))


# ---------------------------------------------------------------- DLB
DLB_HOME = "https://dlb.lk/"
ZODIAC = {"mesha": "ARIES", "vrushabha": "TAURUS", "rishaba": "TAURUS", "mithuna": "GEMINI", "kataka": "CANCER",
          "kadaka": "CANCER", "simha": "LEO", "kanya": "VIRGO", "thula": "LIBRA", "tula": "LIBRA",
          "vushchika": "SCORPIO", "vrischika": "SCORPIO", "dhanu": "SAGITTARIUS", "makara": "CAPRICORN",
          "kumbha": "AQUARIUS", "meena": "PISCES"}   # only "vushchika" is confirmed from a real page


def parse_dlb(page):
    """[(slug, draw_no, 'YYYY-MM-DD', numbers, extras, groups)] from the dlb.lk home page."""
    page = re.sub(r"<!--.*?-->", "", page, flags=re.S)
    out = []
    pat = re.compile(r'<p class="lottery_n_d">(.*?)</p>.*?<ul class="result_detail">(.*?)</ul>', re.S)
    for m in pat.finditer(page):
        head = re.match(r"\s*(.+?)\s+-\s+(\d+)\s*\|\s*(\d{4}-[A-Za-z]{3}-\d{2})", re.sub(r"\s+", " ", m.group(1)))
        if not head:
            continue
        vals = []
        for li in re.findall(r"<li[^>]*>(.*?)</li>", m.group(2), re.S):
            h6 = re.search(r"<h6[^>]*>(.*?)</h6>", li, re.S)
            img = re.search(r'src="[^"]*?/\d*([A-Za-z]+)\.\w+"[^>]*alt="zodiac_sign"', li)
            if h6 and h6.group(1).strip():
                vals.append(h6.group(1).strip())
            elif img:
                vals.append(ZODIAC.get(img.group(1).lower(), img.group(1).upper()))
        date = datetime.strptime(head.group(3), "%Y-%b-%d").strftime("%Y-%m-%d")
        out.append((head.group(1).lower().replace(" ", "-"), head.group(2), date, vals, [], [vals]))
    return out


def fetch_dlb():
    page = _get(DLB_HOME)
    _save_logos(parse_dlb_logos(page), DLB_HOME)
    return _store(parse_dlb(page))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "add":
        slug, no, date, *nums = sys.argv[2:]
        print("saved" if save_draw(slug, no, date, nums) else "already exists")
    else:
        for name, fn in (("NLB", fetch_nlb), ("DLB", fetch_dlb)):
            try:
                print(f"{name}: {fn()} new")
            except Exception as e:   # one site failing must not stop the other
                print(f"{name}: failed ({e})")
