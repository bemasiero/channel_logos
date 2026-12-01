#!/usr/bin/env python3
"""
Attach provider streams to the SuperStreams channels in Dispatcharr.

For each of the 125 channels (found by tvg_id), finds every matching provider stream
and attaches them in failover order:
    FHD -> HD -> SD  (H.264 first)
    then H265 versions
    then 4K versions
Subtitled ([LEG]) and foreign duplicates ([USA], [ARG]...) are skipped, unless the
channel only exists abroad (BBC World, Bloomberg, Fox News, DW).

Run inside the network that reaches Dispatcharr:
    python3 attach_streams.py --url http://dispatcharr:9191 --user admin --password secret --dry-run

Running it again is safe: each channel's stream list is replaced by the fresh match,
so new provider streams (or a second provider account) get picked up.
Use --keep-manual to keep streams you attached by hand that the script doesn't match.
"""
import argparse, json, re, sys, unicodedata, urllib.error, urllib.parse, urllib.request

# Provider names that differ from the app's channel names. Everything else is matched by name.
# "UK:..." / "DE:..." means the stream with that country prefix, e.g. "[UK] BBC News HD".
ALIASES = {
    "globo": ["GLOBO RBS TV POA", "GLOBO TV RBS PORTO ALEGRE"],
    "record-tv": ["RECORDTV RS", "RECORDTV GUAIBA"],
    "espn": ["ESPN 1"],
    "nsports": ["NSPORTS 24HRS"],
    "sportynet": ["SPORTYNET 1"],
    "premiere-fc": ["PREMIERE CLUBES"],
    "prime-box-brazil": ["PRIME BOX BRASIL"],
    "sony": ["SONY CHANNEL"],
    "universal-tv": ["UNIVERSAL CHANNEL"],
    "warner": ["WARNER CHANNEL"],
    "agro": ["AGROMAIS"],
    "music-box-brazil": ["MUSIC BOX BRASIL"],
    "sabor-e-arte": ["SABOR E ARTE"],
    "trace-brasil": ["TRACE BRAZUCA"],
    "travel-box-brasil": ["TRAVEL BOX BRASIL", "TRAVEL BOX BRAZIL"],
    "investigacao-discovery": ["INVESTIGACAO DISCOVERY", "INVESTIGACAO DISCOVERY CHANNEL"],
    "times-brasil": ["TIMES BRASIL", "CNBC BRASIL"],
    "cnn-international": ["CNN INTERNACIONAL"],
    "history": ["HISTORY CHANNEL"],
    "history-2": ["HISTORY CHANNEL 2"],
    "bbc-world": ["UK:BBC NEWS HD"],
    "bloomberg": ["UK:BLOOMBERG TV"],
    "fox-news": ["UK:FOX NEWS"],
    "dw": ["DE:DW DEUTSCHE WELLE"],
}

# (tvg_id, name) in the app's order. Same tvg_ids as superstreams_to_dispatcharr.py.
CHANNELS = [
    ("globo", "Globo RBS TV"),
    ("band", "Band RS"),
    ("sbt", "SBT RS"),
    ("record-tv", "Record RS"),
    ("tv-pampa", "TV Pampa"),
    ("futura", "Futura"),
    ("tv-cultura", "TV Cultura"),
    ("tv-brasil", "TV Brasil"),
    ("canal-rural", "Canal Rural"),
    ("sportv", "SporTV"),
    ("sportv-2", "SporTV 2"),
    ("sportv-3", "SporTV 3"),
    ("espn", "ESPN"),
    ("espn-2", "ESPN 2"),
    ("espn-3", "ESPN 3"),
    ("espn-4", "ESPN 4"),
    ("espn-5", "ESPN 5"),
    ("espn-6", "ESPN 6"),
    ("fish-tv", "Fish TV"),
    ("bandsports", "Bandsports"),
    ("ge-tv", "GE TV"),
    ("nsports", "Nsports"),
    ("xsports", "Xsports"),
    ("off", "Off"),
    ("sportynet", "SportyNet"),
    ("premiere-fc", "Premiere FC"),
    ("premiere-2", "Premiere 2"),
    ("premiere-3", "Premiere 3"),
    ("premiere-4", "Premiere 4"),
    ("premiere-5", "Premiere 5"),
    ("premiere-6", "Premiere 6"),
    ("premiere-7", "Premiere 7"),
    ("combate", "Combate"),
    ("ae", "A&E"),
    ("adult-swim", "Adult Swim"),
    ("amc", "AMC"),
    ("axn", "AXN"),
    ("canal-brasil", "Canal Brasil"),
    ("cinemax", "Cinemax"),
    ("eurochannel", "Eurochannel"),
    ("film-arts", "Film & Arts"),
    ("hbo", "HBO"),
    ("hbo-2", "HBO 2"),
    ("hbo-family", "HBO Family"),
    ("hbo-mundi", "HBO Mundi"),
    ("hbo-plus", "HBO Plus"),
    ("hbo-pop", "HBO Pop"),
    ("hbo-signature", "HBO Signature"),
    ("hbo-xtreme", "HBO Xtreme"),
    ("megapix", "Megapix"),
    ("prime-box-brazil", "Prime Box Brazil"),
    ("sony", "Sony"),
    ("sony-movies", "SONY Movies"),
    ("space", "Space"),
    ("studio-universal", "Studio Universal"),
    ("tcm", "TCM"),
    ("telecine-action", "Telecine Action"),
    ("telecine-cult", "Telecine Cult"),
    ("telecine-fun", "Telecine Fun"),
    ("telecine-pipoca", "Telecine Pipoca"),
    ("telecine-premium", "Telecine Premium"),
    ("telecine-touch", "Telecine Touch"),
    ("tnt", "TNT"),
    ("tnt-series", "TNT Séries"),
    ("universal-premiere", "Universal Premiere"),
    ("universal-tv", "Universal TV"),
    ("usa", "USA"),
    ("warner", "Warner"),
    ("agro", "Agro+"),
    ("arte-1", "Arte 1"),
    ("bis", "Bis"),
    ("curta", "Curta!"),
    ("discovery-home-health", "Discovery Home & Health"),
    ("discovery-theater", "Discovery Theater"),
    ("dog-tv", "Dog TV"),
    ("e", "E!"),
    ("fashion-tv", "Fashion TV"),
    ("food-network", "Food Network"),
    ("globoplay-novelas", "Globoplay Novelas"),
    ("gnt", "GNT"),
    ("hgtv", "HGTV"),
    ("lifetime", "Lifetime"),
    ("modo-viagem", "Modo Viagem"),
    ("multishow", "Multishow"),
    ("music-box-brazil", "Music Box Brazil"),
    ("sabor-e-arte", "Sabor & Arte"),
    ("sic-internacional", "SIC Internacional"),
    ("terra-viva", "Terra Viva"),
    ("tnt-novelas", "TNT Novelas"),
    ("trace-brasil", "Trace Brasil"),
    ("travel-box-brasil", "Travel Box Brasil"),
    ("universal-reality", "Universal Reality"),
    ("woohoo", "Woohoo"),
    ("globo-news", "Globo News"),
    ("times-brasil", "Times Brasil"),
    ("cnn-brasil", "CNN Brasil"),
    ("cnn-brasil-money", "CNN Brasil Money"),
    ("bandnews", "Bandnews"),
    ("sbt-news", "SBT News"),
    ("record-news", "Record News"),
    ("jovem-pan-news", "Jovem Pan News"),
    ("canal-uol", "Canal Uol"),
    ("bmc", "BM&C"),
    ("bbc-world", "BBC World"),
    ("bloomberg", "Bloomberg"),
    ("cnn-international", "CNN International"),
    ("dw", "DW"),
    ("fox-news", "Fox News"),
    ("cartoon-network", "Cartoon Network"),
    ("cartoonito", "Cartoonito"),
    ("discovery-kids", "Discovery Kids"),
    ("dumdum", "DumDum"),
    ("gloob", "Gloob"),
    ("gloobinho", "Gloobinho"),
    ("tooncast", "Tooncast"),
    ("tv-ra-tim-bum", "TV Rá Tim Bum"),
    ("animal-planet", "Animal Planet"),
    ("discovery-channel", "Discovery Channel"),
    ("discovery-science", "Discovery Science"),
    ("discovery-turbo", "Discovery Turbo"),
    ("discovery-world", "Discovery World"),
    ("history", "History"),
    ("history-2", "History 2"),
    ("investigacao-discovery", "Investigação Discovery"),
    ("tlc", "TLC"),
]

QUALITY = {"FHD": 0, "HD": 1, "": 2, "SD": 3}


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().upper()
    return re.sub(r"[^A-Z0-9:]", "", s)


def parse(name):
    """'SPORTV [FHD][H265]' -> key 'SPORTV', tags; '[UK] BBC News HD' -> key 'UK:BBCNEWSHD'."""
    m = re.match(r"\s*\[([A-Z]{2,3})\]\s*(.*)", name)
    country, rest = (m.group(1), m.group(2)) if m else ("", name)
    tags = {t.strip().upper() for t in re.findall(r"\[([^\]]*)\]", rest)}
    base = re.sub(r"\[[^\]]*\]", "", rest).strip()
    return norm((country + ":" if country else "") + base), tags


def order(tags):
    """FHD, HD, SD first; then H265; then 4K."""
    tier = 2 if ("4K" in tags or "UHD" in tags) else 1 if "H265" in tags else 0
    q = next((QUALITY[t] for t in ("FHD", "HD", "SD") if t in tags), QUALITY[""])
    return (tier, q)


class API:
    def __init__(self, base, api_key=None, user=None, password=None, dry_run=False):
        self.base = base.rstrip("/")
        self.dry_run = dry_run
        self.headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if api_key:
            self.headers["X-API-Key"] = api_key
        else:
            tok = self._call("POST", "/api/accounts/token/", {"username": user, "password": password}, auth=False)
            self.headers["Authorization"] = "Bearer " + tok["access"]

    def _call(self, method, path, body=None, auth=True):
        data = json.dumps(body).encode() if body is not None else None
        headers = self.headers if auth else {"Content-Type": "application/json"}
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                raw = r.read()
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"{method} {path} -> HTTP {e.code}: {e.read().decode(errors='replace')[:500]}") from None

    def get_all(self, path):
        out = self._call("GET", path)
        if isinstance(out, list):
            return out
        items = list(out.get("results", []))
        nxt = out.get("next")
        while nxt:
            p = urllib.parse.urlparse(nxt)
            page = self._call("GET", p.path + ("?" + p.query if p.query else ""))
            items += page.get("results", [])
            nxt = page.get("next")
        return items


def main():
    ap = argparse.ArgumentParser(description="Attach provider streams to the SuperStreams channels.")
    ap.add_argument("--url", required=True)
    ap.add_argument("--api-key")
    ap.add_argument("--user")
    ap.add_argument("--password")
    ap.add_argument("--keep-manual", action="store_true", help="keep unmatched streams already on a channel (after the matched ones)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if not a.api_key and not (a.user and a.password):
        ap.error("give --api-key, or --user and --password")

    api = API(a.url, a.api_key, a.user, a.password, a.dry_run)

    print("Reading streams...")
    index = {}
    skipped = 0
    for s in api.get_all("/api/channels/streams/?page_size=5000"):
        name = s.get("name") or ""
        if "#" in name:
            continue  # separators like "##### USA #####"
        key, tags = parse(name)
        if "LEG" in tags:
            skipped += 1
            continue  # subtitled versions
        index.setdefault(key, []).append((order(tags), name.lower(), s["id"], name))
    print(f"  {sum(len(v) for v in index.values())} streams indexed ({skipped} subtitled skipped)")

    channels = {c.get("tvg_id"): c for c in api.get_all("/api/channels/channels/?page_size=1000") if c.get("tvg_id")}

    done, empty, missing = 0, [], []
    for tvg_id, name in CHANNELS:
        ch = channels.get(tvg_id)
        if not ch:
            missing.append(name)
            continue
        hits = []
        for alias in ALIASES.get(tvg_id, [name]):
            hits += index.get(norm(alias), [])
        hits.sort()
        ids = list(dict.fromkeys(h[2] for h in hits))
        if a.keep_manual:
            ids += [i for i in (ch.get("streams") or []) if isinstance(i, int) and i not in ids]
        if not ids:
            empty.append(name)
            continue
        print(f"{name}: " + " > ".join(h[3] for h in hits))
        if not a.dry_run:
            api._call("PATCH", f"/api/channels/channels/{ch['id']}/", {"streams": ids})
        done += 1

    print()
    print(f"Channels with streams: {done}" + (" (dry run, nothing changed)" if a.dry_run else ""))
    if empty:
        print("No stream found for: " + ", ".join(empty))
    if missing:
        print("Channel not in Dispatcharr (run superstreams_to_dispatcharr.py first): " + ", ".join(missing))


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as e:
        sys.exit(f"Stopped: {e}")
