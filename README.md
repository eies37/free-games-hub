# Free Games Monitor

Détecte automatiquement les jeux gratuits et promotions 100% sur **Epic Games Store**, **Steam**, **GOG** et via l'API **GamerPower** qui couvre toutes les autres plateformes : **STOVE, IndieGala, Prime Gaming, Ubisoft, itch.io, Xbox, PlayStation, Switch, Android, iOS**… Génère un rapport et peut envoyer une notification (Discord / Telegram) à chaque nouveauté.

> La réclamation des jeux reste manuelle (1 clic par lien) : aucune identifiant n'est requis, conformément aux CGU des plateformes.

## Installation

Aucune dépendance externe (Python 3.9+ standard uniquement) :

```bash
python3 free_games_monitor.py
```

## Utilisation

```bash
python3 free_games_monitor.py                  # rapport console + report.json + report.md
python3 free_games_monitor.py --include-f2p   # inclure aussi les free-to-play permanents
python3 free_games_monitor.py --notify       # notifier les nouveautés (voir ci-dessous)
```

## Notifications automatiques

```bash
export DISCORD_WEBHOOK_URL="https://discord.com/api/webhooks/..."
# ou
export TELEGRAM_BOT_TOKEN="..." TELEGRAM_CHAT_ID="..."
python3 free_games_monitor.py --notify
```

## Automatisation (cron)

Toutes les 6 heures :

```cron
0 */6 * * * cd /chemin/free-games-monitor && python3 free_games_monitor.py --notify >> run.log 2>&1
```

## 📦 APK Android

Le dossier `android/` contient une app WebView native (Kotlin) qui ouvre directement le site public.

- **APK sans rien installer** : à chaque push sur `main`, le workflow `.github/workflows/build-apk.yml` compile l'APK et le publie en artifact (onglet **Actions** → dernier run → **free-games-hub-apk**).
- **Build local** : ouvrir `android/` dans Android Studio → Build → APK, ou `gradle :app:assembleDebug`.
- L'app charge `https://eies37.github.io/free-games-hub/` (modifiable dans `MainActivity.kt`).

## 🌐 Version publique (GitHub Pages)

Le site statique est publié sur **https://eies37.github.io/free-games-hub/** : le workflow `.github/workflows/update-report.yml` régénère `report.json` toutes les 6 h sur la branche par défaut et le dashboard le lit en secours quand aucun serveur local n'est disponible. Active Pages dans *Settings → Pages → Branch: main, / (root)*.

## Automatisation (GitHub Actions)

Voir `.github/workflows/free-games.yml` : exécution toutes les 6 h, rapport en artifact et notification Discord via secret `DISCORD_WEBHOOK_URL`.

## Autres plateformes à surveiller manuellement

- **Prime Gaming** (Amazon) : [gaming.amazon.com](https://gaming.amazon.com) — nécessite un abonnement Prime
- **Ubisoft Connect** : [free.ubisoft.com](https://free.ubisoft.com)
- **Xbox Game Pass / PS Plus** : jeux inclus dans l'abonnement chaque mois
- Agrégateurs : [gg.deals/news/freebies](https://gg.deals/news/freebies/), [gamerpower.com/giveaways](https://www.gamerpower.com/giveaways), [freetokeep.gg](https://freetokeep.gg)
