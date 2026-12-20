"""Détecte automatiquement les jeux gratuits et promotions 100% sur Epic, Steam et GOG."""

import argparse
import json
import os
import re
import sys
import urllib.request
import urllib.error
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

EPIC_API = "https://store-site-backend-static.uecg.epicgames.com/freeGamesPromotions?locale=fr-FR&country=FR&allowCountries=FR"
STEAM_SEARCH = (
    "https://store.steampowered.com/search/results/?query&start=0&count=100"
    "&dynamic_data=&sort_by=0&maxprice=free&category1=998&force_infinite=1&ndl=1"
)
GOG_FREE = "https://www.gog.com/games/ajax/filtered?mediaType=game&page=1&price=free&sort=popularity"
GOG_HOME = "https://www.gog.com/"
GAMERPOWER_API = "https://www.gamerpower.com/api/giveaways"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
}


def http_get(url, extra_headers=None, timeout=30):
    req = urllib.request.Request(url, headers={**HEADERS, **(extra_headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def fetch_epic():
    data = json.loads(http_get(EPIC_API))
    games = []
    for el in data.get("data", {}).get("Catalog", {}).get("searchStore", {}).get("elements", []):
        promos = el.get("promotions", {}).get("promotionalOffers") or []
        if not promos:
            continue
        for p in promos:
            start = p.get("startDate", "")
            end = p.get("endDate", "")
            price = el.get("price", {}).get("totalPrice", {})
            original = price.get("fmtPrice", {}).get("originalPrice", "")
            slug = el.get("catalogNs", {}).get("mappings", [{}])[0].get("pageSlug") or el.get("urlSlug", "")
            url = f"https://store.epicgames.com/fr/p/{slug}" if slug else "https://store.epicgames.com/fr/free-games"
            games.append({
                "platform": "Epic Games Store",
                "title": el.get("title", "?"),
                "price": original or "Gratuit",
                "url": url,
                "start": start[:10],
                "end": end[:10],
                "type": "100% gratuit (à réclamer)",
            })
    return games


def fetch_steam():
    raw = http_get(STEAM_SEARCH, extra_headers={"X-Requested-With": "XMLHttpRequest"})
    promos, f2p = [], []
    try:
        payload = json.loads(raw)
        items = payload.get("items", [])
    except json.JSONDecodeError:
        items = []
        for m in re.finditer(
            r'data-ds-appid="(\d+)".*?class="title">([^<]+)</a>.*?discount_pct">(-\d+%)</span>.*?discount_original_price">([^<]+)</span>',
            raw, re.S):
            items.append({"appid": m.group(1), "name": m.group(2).strip(),
                          "discount_pct": m.group(3), "original_price": m.group(4)})
    for it in items:
        pct = it.get("discount_pct")
        orig = it.get("original_price", 0) or 0
        entry = {
            "platform": "Steam",
            "title": it.get("name", "?"),
            "price": it.get("original_price_str") or f"{orig/100:.2f}€" if isinstance(orig, (int, float)) else str(orig),
            "url": f"https://store.steampowered.com/app/{it.get('appid')}",
            "type": "Promotion 100% (durée limitée)" if pct == 100 and orig > 0 else "Free-to-play",
        }
        if pct == 100 and orig > 0:
            promos.append(entry)
        elif pct in (None, 0) and orig == 0:
            f2p.append(entry)
    return promos, f2p


def fetch_gog():
    games = []
    try:
        data = json.loads(http_get(GOG_FREE))
        for p in data.get("products", []):
            games.append({
                "platform": "GOG",
                "title": p.get("title", "?"),
                "price": "Gratuit (permanent)",
                "url": "https:" + p.get("url", "") if p.get("url", "").startswith("//") else p.get("url", "https://www.gog.com"),
                "type": "Gratuit permanent",
            })
    except Exception:
        pass
    try:
        home = http_get(GOG_HOME)
        if "/giveaway/claim" in home or "giveaway" in home.lower():
            m = re.search(r'<meta property="og:title" content="([^"]+)"', home)
            games.append({
                "platform": "GOG",
                "title": m.group(1) if m else "Jeu offert (giveaway en cours)",
                "price": "100% gratuit (à réclamer)",
                "url": "https://www.gog.com/giveaway/claim",
                "type": "Giveaway GOG en cours",
            })
    except Exception:
        pass
    return games


def fetch_gamerpower():
    data = json.loads(http_get(GAMERPOWER_API))
    games = []
    for g in data:
        if str(g.get("status", "")).lower() != "active":
            continue
        platforms = g.get("platforms") or ""
        m = re.search(r"\(([^)]+)\)", g.get("title", ""))
        platform = platforms if platforms else (m.group(1) if m else "Autre")
        title = re.sub(r"\s*\(([^)]+)\)\s*(Giveaway|giveaway)?\s*$", "", g.get("title", "?")).strip()
        games.append({
            "platform": platform,
            "title": title or g.get("title", "?"),
            "price": g.get("worth", "Gratuit"),
            "url": g.get("open_giveaway_url") or g.get("gamerpower_url") or "https://www.gamerpower.com/giveaways",
            "end": (g.get("end_date") or "")[:10],
            "type": "100% gratuit (à réclamer)",
        })
    return games


def send_discord(webhook, message):
    body = json.dumps({"content": message}).encode()
    req = urllib.request.Request(webhook, data=body, headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=15)


def send_telegram(token, chat_id, message):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    body = urllib.parse.urlencode({"chat_id": chat_id, "text": message}).encode()
    urllib.request.urlopen(url, data=body, timeout=15)


def main():
    ap = argparse.ArgumentParser(description="Détecte les jeux gratuits et promos 100% (Epic, Steam, GOG).")
    ap.add_argument("--out", default="report.json", help="Fichier JSON de sortie")
    ap.add_argument("--state", default="state.json", help="Fichier d'état pour détecter les nouveautés")
    ap.add_argument("--markdown", default="report.md", help="Rapport Markdown")
    ap.add_argument("--include-f2p", action="store_true", help="Inclure aussi les jeux free-to-play permanents")
    ap.add_argument("--notify", action="store_true", help="Envoyer une notification (Discord/Telegram) pour les nouveautés")
    args = ap.parse_args()

    offers = []
    errors = []
    for name, fn in [("Epic", fetch_epic), ("Steam", fetch_steam), ("GOG", fetch_gog), ("GamerPower (toutes plateformes)", fetch_gamerpower)]:
        try:
            result = fn()
            if name == "Steam":
                offers.extend(result[0])
                if args.include_f2p:
                    offers.extend(result[1])
            else:
                offers.extend(result)
        except Exception as e:
            errors.append(f"{name}: {e}")

    def key(o):
        return f"{o['platform']}|{o['title']}"

    state_path = Path(args.state)
    seen = set(state_path.read_text().splitlines()) if state_path.exists() else set()
    new_offers = [o for o in offers if key(o) not in seen]
    state_path.write_text("\n".join(sorted(seen | {key(o) for o in offers})))

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "count": len(offers),
        "new_count": len(new_offers),
        "offers": offers,
        "errors": errors,
    }
    Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2))

    lines = [f"# Jeux gratuits & promos 100% — {report['generated_at'][:10]}", ""]
    if new_offers:
        lines.append(f"## 🆕 Nouveautés détectées ({len(new_offers)})")
        for o in new_offers:
            lines.append(f"- **{o['title']}** ({o['platform']}) — {o['type']} — {o.get('end','')} — [Réclamer]({o['url']})")
        lines.append("")
    lines.append(f"## Toutes les offres en cours ({len(offers)})")
    for o in offers:
        lines.append(f"- **{o['title']}** ({o['platform']}) — {o['type']} — {o.get('end','')} — [Réclamer]({o['url']})")
    if errors:
        lines.append("\n## Erreurs")
        lines.extend(f"- {e}" for e in errors)
    Path(args.markdown).write_text("\n".join(lines) + "\n")

    print(f"{len(offers)} offre(s) trouvée(s), {len(new_offers)} nouveauté(s). Rapport: {args.markdown}")
    for o in new_offers:
        print(f"  🆕 {o['platform']}: {o['title']} -> {o['url']}")

    if args.notify and new_offers:
        text = "🎮 Nouveaux jeux gratuits détectés :\n" + "\n".join(
            f"• {o['title']} ({o['platform']}) : {o['url']}" for o in new_offers[:10])
        hook = os.environ.get("DISCORD_WEBHOOK_URL")
        tg_token = os.environ.get("TELEGRAM_BOT_TOKEN")
        tg_chat = os.environ.get("TELEGRAM_CHAT_ID")
        try:
            if hook:
                send_discord(hook, text)
            if tg_token and tg_chat:
                send_telegram(tg_token, tg_chat, text)
        except Exception as e:
            print(f"Notification échouée: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
