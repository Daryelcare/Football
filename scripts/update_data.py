#!/usr/bin/env python3
"""Build Arsenal's match list (every competition, with goalscorers) from the
English Wikipedia season articles, and write it into index.html between the
/*DATA*/ ... /*END*/ markers.

Usage:  python3 scripts/update_data.py            # default seasons
        python3 scripts/update_data.py 2024-25 2025-26 2026-27
"""
import json, re, sys, time, pathlib, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
SEASONS = sys.argv[1:] or ["2024-25", "2025-26", "2026-27"]
URL = "https://en.wikipedia.org/w/index.php?title={}&action=raw"
UA = {"User-Agent": "ArsenalMemoryQuiz/1.0 (personal, non-commercial)"}
MONTHS = {m: i for i, m in enumerate(
    "January February March April May June July August September October November December".split(), 1)}

COMPS = {  # section heading -> short label
    "Pre-season and friendlies": "Friendly",
    "FA Community Shield": "Community Shield",
    "Premier League": "Premier League",
    "FA Cup": "FA Cup",
    "EFL Cup": "EFL Cup",
    "UEFA Champions League": "Champions League",
}


def fetch(season):
    title = f"{season.replace('-', '–')} Arsenal F.C. season"
    req = urllib.request.Request(URL.format(urllib.parse.quote(title.replace(" ", "_"))), headers=UA)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req) as r:
                return r.read().decode()
        except Exception:
            time.sleep(3 * (attempt + 1))
    raise SystemExit(f"could not fetch {title}")


def boxes(text):
    """Yield (heading, body) for every {{football box ...}} template."""
    heads = [(m.start(), m.group(2).strip()) for m in re.finditer(r"^(={2,})\s*(.*?)\s*\1\s*$", text, re.M)]
    for m in re.finditer(r"\{\{\s*[Ff]ootball ?box", text):
        depth, i = 0, m.start()
        while i < len(text):
            if text.startswith("{{", i): depth += 1; i += 2; continue
            if text.startswith("}}", i):
                depth -= 1; i += 2
                if depth == 0: break
                continue
            i += 1
        # nearest heading above that names a competition
        comp, near = None, None
        for pos, h in reversed([x for x in heads if x[0] < m.start()]):
            near = near or h
            if h in COMPS: comp = COMPS[h]; break
        yield comp, near, text[m.start() + 2:i - 2]


def fields(body):
    """Split a template body into its top-level |name = value fields."""
    out, depth, cur, i = [], 0, "", 0
    while i < len(body):
        two = body[i:i + 2]
        if two in ("{{", "[["): depth += 1; cur += two; i += 2; continue
        if two in ("}}", "]]"): depth -= 1; cur += two; i += 2; continue
        if body[i] == "|" and depth == 0: out.append(cur); cur = ""; i += 1; continue
        cur += body[i]; i += 1
    out.append(cur)
    f = {}
    for part in out[1:]:
        if "=" in part:
            k, v = part.split("=", 1)
            f[k.strip()] = v.strip()
    return f


def goal_tpl(m):
    args = [a.strip() for a in m.group(1).split("|")]
    parts, j = [], 0
    while j < len(args):
        if not args[j]: j += 1; continue
        mins = args[j] + "'"
        note = args[j + 1] if j + 1 < len(args) and not re.match(r"^\d", args[j + 1] or "x") else ""
        if note and "miss" in note.lower():
            j += 2; continue
        if note:
            mins += {"pen.": " pen", "pen": " pen", "o.g.": " og", "og": " og"}.get(note.lower(), "")
            j += 2
        else:
            j += 1
        parts.append(mins)
    return " " + ", ".join(parts)


def clean(s):
    s = re.sub(r"<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r"\{\{\s*goal\s*\|([^{}]*)\}\}", goal_tpl, s, flags=re.I)
    s = re.sub(r"\{\{\s*(?:own goal|og)\s*\}\}", " og", s, flags=re.I)
    s = re.sub(r"\{\{\s*(?:pengoal|penmiss|yel|sent off|red card|flagicon|flag)[^{}]*\}\}", "", s, flags=re.I)
    s = re.sub(r"\{\{\s*(?:abbr|nowrap|small|sortname)\s*\|([^|{}]*)[^{}]*\}\}", r"\1", s, flags=re.I)
    s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"\[https?://\S+\s*([^\]]*)\]", r"\1", s)
    s = re.sub(r"<br\s*/?>|\n\*?", "; ", s)
    s = re.sub(r"'''?|<[^>]+>", "", s)
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s*;\s*(;\s*)*", "; ", s).strip(" ;")
    return s


def goals(s):
    """Keep only scorer entries (cards share the field) -> [[name, "12', 40' pen"], ...]"""
    s = re.sub(r"<ref[^>]*/>|<ref.*?</ref>|<!--.*?-->", "", s, flags=re.S)
    out = []
    for line in re.split(r"<br\s*/?>|\n", s):
        if not re.search(r"\{\{\s*goal\s*\|", line, re.I):
            continue
        line = re.sub(r"\{\{\s*penmiss\s*\}\}\s*[\d+]+'?\s*,?", "", line, flags=re.I)
        line = re.sub(r"\{\{\s*(?:yel|sent off|red card|second yellow)[^{}]*\}\}", "", line, flags=re.I)
        c = clean(line).lstrip("*").strip()
        m = re.match(r"^(.*?)\s+(\d.*)$", c)
        if m:
            out.append([m.group(1).strip(" ,"), m.group(2).strip(" ,")])
    return out


def round_label(comp, rd, near=None):
    rd = re.sub(r"^(Semi|Quarter)-finals?,? (first|second) leg$", r"\1-final, \2 leg", rd)
    rd = {"Quarter-finals": "Quarter-final", "Semi-finals": "Semi-final", "3rd Round": "Third round", "4th Round": "Fourth round", "HKFF": "Hong Kong friendly"}.get(rd, rd)
    if re.fullmatch(r"(first|second) leg", rd, re.I) and near and near not in COMPS:
        return f"{near.rstrip('s') if near.endswith('finals') else near}, {rd.lower()}"
    if re.fullmatch(r"\d+", rd):
        return ("League phase, matchday " if comp == "Champions League" else "Matchday ") + rd
    return {"SFOF": "Singapore Festival of Football"}.get(rd, rd[:1].upper() + rd[1:])


def parse_date(s):
    s = clean(s)
    m = re.search(r"(\d{1,2}) (\w+) (\d{4})", s)
    if m and m.group(2) in MONTHS:
        return f"{m.group(3)}-{MONTHS[m.group(2)]:02d}-{int(m.group(1)):02d}"
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", s) or re.search(r"(\d{4})\|(\d{1,2})\|(\d{1,2})", s)
    if m: return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    return None


def team(s):
    s = clean(s)
    return re.sub(r"\s*\(.*?\)$", "", s).strip()


rows = []
for season in SEASONS:
    text = fetch(season)
    for comp, near, body in boxes(text):
        if not comp: continue
        f = fields(body)
        score = clean(f.get("score", ""))
        sm = re.search(r"(\d+)\s*[–-]\s*(\d+)", score)
        date = parse_date(f.get("date", ""))
        if not sm or not date: continue  # not played yet / postponed
        t1, t2 = team(f.get("team1", "")), team(f.get("team2", ""))
        if "Arsenal" not in t1 + t2: continue
        home = t1.startswith("Arsenal")
        stadium = clean(f.get("stadium", ""))
        row = {
            "s": season.replace("-", "/"), "c": comp, "rd": round_label(comp, clean(f.get("round", "")), near),
            "d": date, "h": home, "o": t2 if home else t1,
            "ft": [int(sm.group(1)), int(sm.group(2))],
            "g1": goals(f.get("goals1", "")), "g2": goals(f.get("goals2", "")),
            "v": stadium,
        }
        if re.search(r"a\.?e\.?t|extra time", body, re.I): row["aet"] = 1
        pens = re.search(r"(\d+)\s*[–-]\s*(\d+)", clean(f.get("penaltyscore", "")))
        if pens: row["pen"] = [int(pens.group(1)), int(pens.group(2))]
        rows.append(row)
    time.sleep(2)

# de-duplicate (a match can appear twice if the article repeats a box)
seen, uniq = set(), []
for r in sorted(rows, key=lambda r: r["d"]):
    k = (r["d"], r["o"])
    if k not in seen: seen.add(k); uniq.append(r)

html_path = ROOT / "index.html"
html = html_path.read_text()
block = "const MATCHES=[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in uniq) + "\n];"
html = re.sub(r"/\*DATA\*/.*?/\*END\*/", lambda _: "/*DATA*/" + block + "/*END*/", html, flags=re.S)
html = re.sub(r'(<span id="upd">)[^<]*', lambda m: m.group(1) + uniq[-1]["d"], html)
html_path.write_text(html)

from collections import Counter
print(len(uniq), "matches", uniq[0]["d"], "to", uniq[-1]["d"])
for (s, c), n in sorted(Counter((r["s"], r["c"]) for r in uniq).items()): print(f"  {s} {c}: {n}")
