#!/usr/bin/env python3
"""
SuperStreams channels -> Dispatcharr.

Creates (or updates, on a second run) the SuperStreams app's 125 channels in Dispatcharr: name, number, group,
logo and guide id (tvg_id), and links each one to the SuperStreams guide (XMLTV, the same feed the app uses;
its channel ids are the tvg_ids below). Streams are not attached: pick them in Dispatcharr afterwards.

Python 3 only, no packages to install. Run it on a computer that can reach Dispatcharr:

    python3 superstreams_to_dispatcharr.py --url http://192.168.0.10:9191 --api-key YOUR_KEY
    python3 superstreams_to_dispatcharr.py --url http://192.168.0.10:9191 --user admin --password secret

Use an admin account. Add --dry-run first to see what it would do without changing anything.
Running it again is safe: channels are found by tvg_id (or name) and updated, nothing is duplicated.
"""
import argparse, json, sys, time, urllib.error, urllib.parse, urllib.request

GUIDE_NAME = "SuperStreams Guide"
GUIDE_URL = "https://vivo.bemasiero.workers.dev/"

# number, name, tvg_id, group, logo  (Channels/ChannelCatalog.swift, the app's order)
CHANNELS = [
    [1, "Globo RBS TV", "globo", "TV Aberta", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/GLOBO_RBS_TV_POA.png"],
    [2, "Band RS", "band", "TV Aberta", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/BAND_RS.png"],
    [3, "SBT RS", "sbt", "TV Aberta", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/SBT_RS.png"],
    [4, "Record RS", "record-tv", "TV Aberta", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/RECORDTV_RS.png"],
    [5, "TV Pampa", "tv-pampa", "TV Aberta", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/TV_PAMPA.png"],
    [6, "Futura", "futura", "TV Aberta", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/FUTURA.png"],
    [7, "TV Cultura", "tv-cultura", "TV Aberta", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/TV_CULTURA.png"],
    [8, "TV Brasil", "tv-brasil", "TV Aberta", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/TV_BRASIL.png"],
    [9, "Canal Rural", "canal-rural", "TV Aberta", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/CANAL_RURAL.png"],
    [10, "SporTV", "sportv", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/SPORTV.png"],
    [11, "SporTV 2", "sportv-2", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/SPORTV_2.png"],
    [12, "SporTV 3", "sportv-3", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/SPORTV_3.png"],
    [13, "ESPN", "espn", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/ESPN_1.png"],
    [14, "ESPN 2", "espn-2", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/ESPN_2.png"],
    [15, "ESPN 3", "espn-3", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/ESPN_3.png"],
    [16, "ESPN 4", "espn-4", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/ESPN_4.png"],
    [17, "ESPN 5", "espn-5", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/ESPN_5.png"],
    [18, "ESPN 6", "espn-6", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/ESPN_6.png"],
    [19, "Fish TV", "fish-tv", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/FISH_TV.png"],
    [20, "Bandsports", "bandsports", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/BAND_SPORTS.png"],
    [21, "GE TV", "ge-tv", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/GE_TV.png"],
    [22, "Nsports", "nsports", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/NSPORTS_24HRS.png"],
    [23, "Xsports", "xsports", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/XSPORTS.png"],
    [24, "Off", "off", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/OFF.png"],
    [25, "SportyNet", "sportynet", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/SPORTYNET.png"],
    [26, "Premiere FC", "premiere-fc", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/PREMIERE_CLUBES.png"],
    [27, "Premiere 2", "premiere-2", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/PREMIERE_CLUBES.png"],
    [28, "Premiere 3", "premiere-3", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/PREMIERE_CLUBES.png"],
    [29, "Premiere 4", "premiere-4", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/PREMIERE_4.png"],
    [30, "Premiere 5", "premiere-5", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/PREMIERE_CLUBES.png"],
    [31, "Premiere 6", "premiere-6", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/PREMIERE_CLUBES.png"],
    [32, "Premiere 7", "premiere-7", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/PREMIERE_CLUBES.png"],
    [33, "Combate", "combate", "Esportes", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/COMBATE.png"],
    [34, "A&E", "ae", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/A_E.png"],
    [35, "Adult Swim", "adult-swim", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/ADULT_SWIM.png"],
    [36, "AMC", "amc", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/AMC.png"],
    [37, "AXN", "axn", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/AXN.png"],
    [38, "Canal Brasil", "canal-brasil", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/CANAL_BRASIL.png"],
    [39, "Cinemax", "cinemax", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/CINEMAX.png"],
    [40, "Eurochannel", "eurochannel", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/EUROCHANNEL.png"],
    [41, "Film & Arts", "film-arts", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/FILM_ARTS.png"],
    [42, "HBO", "hbo", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/HBO.png"],
    [43, "HBO 2", "hbo-2", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/HBO_2.png"],
    [44, "HBO Family", "hbo-family", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/HBO_FAMILY.png"],
    [45, "HBO Mundi", "hbo-mundi", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/HBO_MUNDI.png"],
    [46, "HBO Plus", "hbo-plus", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/HBO_PLUS.png"],
    [47, "HBO Pop", "hbo-pop", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/HBO_POP.png"],
    [48, "HBO Signature", "hbo-signature", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/HBO_SIGNATURE.png"],
    [49, "HBO Xtreme", "hbo-xtreme", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/HBO_XTREME.png"],
    [50, "Megapix", "megapix", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/MEGAPIX.png"],
    [51, "Prime Box Brazil", "prime-box-brazil", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/PRIME_BOX_BRASIL.png"],
    [52, "Sony", "sony", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/SONY_CHANNEL.png"],
    [53, "SONY Movies", "sony-movies", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/SONY_MOVIES.png"],
    [54, "Space", "space", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/SPACE.png"],
    [55, "Studio Universal", "studio-universal", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/STUDIO_UNIVERSAL.png"],
    [56, "TCM", "tcm", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/TCM.png"],
    [57, "Telecine Action", "telecine-action", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/TELECINE_ACTION.png"],
    [58, "Telecine Cult", "telecine-cult", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/TELECINE_CULT.png"],
    [59, "Telecine Fun", "telecine-fun", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/TELECINE_FUN.png"],
    [60, "Telecine Pipoca", "telecine-pipoca", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/TELECINE_PIPOCA.png"],
    [61, "Telecine Premium", "telecine-premium", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/TELECINE_PREMIUM.png"],
    [62, "Telecine Touch", "telecine-touch", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/TELECINE_TOUCH.png"],
    [63, "TNT", "tnt", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/TNT.png"],
    [64, "TNT Séries", "tnt-series", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/TNT_SERIES.png"],
    [65, "Universal Premiere", "universal-premiere", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/UNIVERSAL_PREMIERE.png"],
    [66, "Universal TV", "universal-tv", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/UNIVERSAL_CHANNEL.png"],
    [67, "USA", "usa", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/USA.png"],
    [68, "Warner", "warner", "Filmes e Séries", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/WARNER_CHANNEL.png"],
    [69, "Agro+", "agro", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/AGROMAIS.png"],
    [70, "Arte 1", "arte-1", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/ARTE_1.png"],
    [71, "Bis", "bis", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/BIS.png"],
    [72, "Curta!", "curta", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/CURTA.png"],
    [73, "Discovery Home & Health", "discovery-home-health", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/DISCOVERY_HOME_HEALTH.png"],
    [74, "Discovery Theater", "discovery-theater", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/DISCOVERY_THEATER.png"],
    [75, "Dog TV", "dog-tv", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/DOG_TV.png"],
    [76, "E!", "e", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/E.png"],
    [77, "Fashion TV", "fashion-tv", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/FASHION_TV.png"],
    [78, "Food Network", "food-network", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/FOOD_NETWORK.png"],
    [79, "Globoplay Novelas", "globoplay-novelas", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/GLOBOPLAY_NOVELAS.png"],
    [80, "GNT", "gnt", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/GNT.png"],
    [81, "HGTV", "hgtv", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/HGTV.png"],
    [82, "Lifetime", "lifetime", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/LIFETIME.png"],
    [83, "Modo Viagem", "modo-viagem", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/MODO_VIAGEM.png"],
    [84, "Multishow", "multishow", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/MULTISHOW.png"],
    [85, "Music Box Brazil", "music-box-brazil", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/MUSIC_BOX_BRASIL.png"],
    [86, "Sabor & Arte", "sabor-e-arte", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/SABOR_E_ARTE.png"],
    [87, "SIC Internacional", "sic-internacional", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/SIC_INTERNACIONAL.png"],
    [88, "Terra Viva", "terra-viva", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/TERRA_VIVA.png"],
    [89, "TNT Novelas", "tnt-novelas", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/TNT_NOVELAS.png"],
    [90, "Trace Brasil", "trace-brasil", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/TRACE_BRAZUCA.png"],
    [91, "Travel Box Brasil", "travel-box-brasil", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/TRAVEL_BOX_BRASIL.png"],
    [92, "Universal Reality", "universal-reality", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/UNIVERSAL_REALITY.png"],
    [93, "Woohoo", "woohoo", "Variedades", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/WOOHOO.png"],
    [94, "Globo News", "globo-news", "Notícias", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/GLOBO_NEWS.png"],
    [95, "Times Brasil", "times-brasil", "Notícias", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/CNBC_BRASIL.png"],
    [96, "CNN Brasil", "cnn-brasil", "Notícias", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/CNN_BRASIL.png"],
    [97, "CNN Brasil Money", "cnn-brasil-money", "Notícias", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/CNN_BRASIL_MONEY.png"],
    [98, "Bandnews", "bandnews", "Notícias", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/BAND_NEWS.png"],
    [99, "SBT News", "sbt-news", "Notícias", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/SBT_NEWS.png"],
    [100, "Record News", "record-news", "Notícias", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/RECORD_NEWS.png"],
    [101, "Jovem Pan News", "jovem-pan-news", "Notícias", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/JOVEM_PAN_NEWS.png"],
    [102, "Canal Uol", "canal-uol", "Notícias", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/CANAL_UOL.png"],
    [103, "BM&C", "bmc", "Notícias", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/BM_C.png"],
    [104, "BBC World", "bbc-world", "Notícias", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/BBC_WORLD_NEWS.png"],
    [105, "Bloomberg", "bloomberg", "Notícias", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/BLOOMBERG.png"],
    [106, "CNN International", "cnn-international", "Notícias", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/CNN_INTERNATIONAL.png"],
    [107, "DW", "dw", "Notícias", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/DW.png"],
    [108, "Fox News", "fox-news", "Notícias", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/FOX_NEWS.png"],
    [109, "Cartoon Network", "cartoon-network", "Infantil", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/CARTOON_NETWORK.png"],
    [110, "Cartoonito", "cartoonito", "Infantil", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/CARTOONITO.png"],
    [111, "Discovery Kids", "discovery-kids", "Infantil", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/DISCOVERY_KIDS.png"],
    [112, "DumDum", "dumdum", "Infantil", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/DUMDUM.png"],
    [113, "Gloob", "gloob", "Infantil", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/GLOOB.png"],
    [114, "Gloobinho", "gloobinho", "Infantil", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/GLOOBINHO.png"],
    [115, "Tooncast", "tooncast", "Infantil", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/TOONCAST.png"],
    [116, "TV Rá Tim Bum", "tv-ra-tim-bum", "Infantil", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/TV_RA_TIM_BUM.png"],
    [117, "Animal Planet", "animal-planet", "Documentários", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/ANIMAL_PLANET.png"],
    [118, "Discovery Channel", "discovery-channel", "Documentários", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/DISCOVERY_CHANNEL.png"],
    [119, "Discovery Science", "discovery-science", "Documentários", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/DISCOVERY_SCIENCE.png"],
    [120, "Discovery Turbo", "discovery-turbo", "Documentários", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/DISCOVERY_TURBO.png"],
    [121, "Discovery World", "discovery-world", "Documentários", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/DISCOVERY_WORLD.png"],
    [122, "History", "history", "Documentários", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/HISTORY_CHANNEL.png"],
    [123, "History 2", "history-2", "Documentários", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/HISTORY_CHANNEL_2.png"],
    [124, "Investigação Discovery", "investigacao-discovery", "Documentários", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/INVESTIGACAO_DISCOVERY.png"],
    [125, "TLC", "tlc", "Documentários", "https://raw.githubusercontent.com/bemasiero/channel_logos/main/white/TLC.png"]
]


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
        url = self.base + path
        data = json.dumps(body).encode() if body is not None else None
        headers = self.headers if auth else {"Content-Type": "application/json"}
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:500]
            raise RuntimeError(f"{method} {path} -> HTTP {e.code}: {detail}") from None

    def get(self, path):
        return self._call("GET", path)

    def write(self, method, path, body):
        if self.dry_run:
            print(f"  [dry run] {method} {path} {json.dumps(body, ensure_ascii=False)}")
            return {"id": -1}
        return self._call(method, path, body)

    def get_all(self, path):
        """A list endpoint, whether it answers with a plain array or with pages."""
        out = self.get(path)
        if isinstance(out, list):
            return out
        items = list(out.get("results", []))
        nxt = out.get("next")
        while nxt:
            p = urllib.parse.urlparse(nxt)
            page = self.get(p.path + ("?" + p.query if p.query else ""))
            items += page.get("results", [])
            nxt = page.get("next")
        return items


def ensure_guide(api, wait_seconds):
    sources = api.get_all("/api/epg/sources/")
    src = next((s for s in sources if (s.get("url") or "").rstrip("/") == GUIDE_URL.rstrip("/") or s.get("name") == GUIDE_NAME), None)
    if src:
        print(f"Guide: using existing EPG source '{src['name']}' (id {src['id']})")
    else:
        src = api.write("POST", "/api/epg/sources/", {"name": GUIDE_NAME, "source_type": "xmltv", "url": GUIDE_URL, "is_active": True})
        print(f"Guide: added EPG source '{GUIDE_NAME}' (id {src['id']})")
    if api.dry_run:
        return {}
    wanted = {c[2] for c in CHANNELS}
    found = {}
    deadline = time.time() + wait_seconds
    refreshed = False
    last, steady = -1, 0
    while True:
        found = {e["tvg_id"]: e["id"] for e in api.get_all("/api/epg/epgdata/")
                 if e.get("epg_source") == src["id"] and e.get("tvg_id") in wanted}
        # Done when every channel is there, or the guide has loaded and stopped growing for 30 s
        # (a few channels may simply not be in it).
        steady = steady + 1 if found and len(found) == last else 0
        last = len(found)
        if len(found) >= len(wanted) or steady >= 3 or time.time() > deadline:
            break
        if not refreshed:
            api._call("POST", "/api/epg/import/", {"id": src["id"]})
            print("Guide: downloading (this can take a minute or two)...")
            refreshed = True
        time.sleep(10)
    print(f"Guide: {len(found)} of {len(wanted)} channels found in the guide")
    missing = sorted(wanted - found.keys())
    if missing:
        print("  not in the guide (no programmes linked): " + ", ".join(missing))
    return found


def ensure_groups(api):
    groups = {g["name"]: g["id"] for g in api.get_all("/api/channels/groups/")}
    for name in dict.fromkeys(c[3] for c in CHANNELS):
        if name not in groups:
            groups[name] = api.write("POST", "/api/channels/groups/", {"name": name})["id"]
            print(f"Group: added '{name}'")
    return groups


def ensure_logos(api):
    try:
        logos = {l["url"]: l["id"] for l in api.get_all("/api/channels/logos/?no_pagination=true")}
    except RuntimeError:
        logos = {l["url"]: l["id"] for l in api.get_all("/api/channels/logos/")}
    added = 0
    for _, name, _, _, url in CHANNELS:
        if url and url not in logos:
            try:
                logos[url] = api.write("POST", "/api/channels/logos/", {"name": name, "url": url})["id"]
                added += 1
            except RuntimeError as e:
                print(f"  logo for {name} skipped: {e}")
    print(f"Logos: {added} added, {len(logos)} known")
    return logos


def main():
    ap = argparse.ArgumentParser(description="Create the SuperStreams channels in Dispatcharr.")
    ap.add_argument("--url", required=True, help="Dispatcharr address, e.g. http://192.168.0.10:9191")
    ap.add_argument("--api-key", help="API key (Dispatcharr: your user's API key)")
    ap.add_argument("--user", help="admin username (instead of an API key)")
    ap.add_argument("--password", help="admin password")
    ap.add_argument("--start-number", type=float, default=1, help="number of the first channel (default 1)")
    ap.add_argument("--no-guide", action="store_true", help="don't add the guide or link channels to it")
    ap.add_argument("--wait", type=int, default=300, help="seconds to wait for the guide to download (default 300)")
    ap.add_argument("--dry-run", action="store_true", help="show what would change, change nothing")
    a = ap.parse_args()
    if not a.api_key and not (a.user and a.password):
        ap.error("give --api-key, or --user and --password")

    api = API(a.url, a.api_key, a.user, a.password, a.dry_run)
    epg = {} if a.no_guide else ensure_guide(api, a.wait)
    groups = ensure_groups(api)
    logos = ensure_logos(api)

    existing = api.get_all("/api/channels/channels/")
    by_tvg = {c["tvg_id"]: c for c in existing if c.get("tvg_id")}
    by_name = {c["name"]: c for c in existing}

    created = updated = 0
    for number, name, tvg_id, group, logo in CHANNELS:
        body = {
            "name": name,
            "channel_number": a.start_number + number - 1,
            "tvg_id": tvg_id,
            "channel_group_id": groups.get(group),
        }
        if logo and logos.get(logo):
            body["logo_id"] = logos[logo]
        if tvg_id in epg:
            body["epg_data_id"] = epg[tvg_id]
        current = by_tvg.get(tvg_id) or by_name.get(name)
        try:
            if current:
                api.write("PATCH", f"/api/channels/channels/{current['id']}/", body)
                updated += 1
            else:
                api.write("POST", "/api/channels/channels/", body)
                created += 1
        except RuntimeError as e:
            print(f"  {name}: {e}")
    print(f"Channels: {created} added, {updated} updated" + (" (dry run, nothing changed)" if a.dry_run else ""))
    print("Next: attach your providers' streams to each channel in Dispatcharr.")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as e:
        sys.exit(f"Stopped: {e}")
