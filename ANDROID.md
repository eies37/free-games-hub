# 📱 Installer Free Games Hub sur Android

Deux méthodes, du plus simple au plus « vraie app ».

## Méthode 1 — Termux + PWA (recommandé, 5 min, gratuit)

Le serveur Python tourne directement sur le téléphone (Python standard uniquement, aucune dépendance).

1. Installe **Termux** depuis F-Droid (recommandé) ou le Play Store.
2. Dans Termux :
   ```bash
   pkg update && pkg install python -y
   termux-setup-storage
   cd ~/storage/shared
   # copie le dossier free-games-monitor ici (USB, cloud, ou git clone)
   cd free-games-monitor
   python3 client.py
   ```
3. Ouvre **Chrome** sur le téléphone à l'adresse affichée par le serveur (`http://127.0.0.1:8765`, ou `http://<IP-WiFi>:8765` depuis un autre appareil du même réseau)
   - menu ⋮ → **« Ajouter à l'écran d'accueil »** → l'app s'installe comme une vraie app (icône, plein écran, hors-ligne partiel via le service worker).
4. Pour lancer le serveur automatiquement à chaque ouverture de Termux, ajoute dans `~/.bashrc` :
   ```bash
   cd ~/storage/shared/free-games-monitor && python3 client.py
   ```

> Astuce : branche le téléphone et l'ordinateur sur le même Wi-Fi, puis lance `python3 client.py` sur l'ordinateur et ouvre `http://<IP-locale-de-l'ordi>:8765` sur le téléphone — aucune installation sur Android.

## Méthode 2 — APK WebView (vraie app installable)

Le dossier est prêt à être enveloppé dans une WebView Android (Android Studio → New Project → No Activity, `WebView.loadUrl("http://127.0.0.1:8765")` + serveur embarqué, ou app qui pointe vers l'URL de ton PC sur le Wi-Fi). Aucun build APK n'est possible dans cet environnement, mais le dashboard PWA (méthode 1) offre la même expérience installée.

## 🔔 Alertes push sur Android

Telegram fonctionne très bien : `python3 free_games_monitor.py --notify` avec `TELEGRAM_BOT_TOKEN` et `TELEGRAM_CHAT_ID` — Termux peut l'exécuter en cron via **Termux:Tasker** ou simplement à chaque ouverture.
