# BörsenRadar 📉 – Aktien-Kursalarm für Handy und PC

Ein **funktionsfähiges Hobbyprojekt**: Etwa alle 30 Minuten werden an Werktagen ausgewählte Aktien kontrolliert. Bei einem auffälligen Rückgang (standardmäßig **−15 % oder stärker gegenüber dem Schlusskurs des vorigen Handelstags**) sendet der Scanner eine **Telegram-Nachricht**. Zusätzlich gibt es eine installierbare **Web-App (PWA)** als Übersicht für Handy und PC.

**Es werden keine Aktien gekauft.** Eine Meldung bedeutet nicht, dass eine Kurserholung wahrscheinlich oder ein Kauf sinnvoll ist.

## Was ist dabei?

- Modernes Handy-/PC-Dashboard (Dateien in `docs/`), mit Suche, Merkliste und Filter.
- 35 voreingestellte Aktien aus Deutschland und den USA, darunter `DEZ.DE` (Deutz), `TMV.DE`, `NDA.DE`, `NVDA`, `TSLA` usw.
- `scan.py` prüft Tagesveränderungen und verschickt nur **einen Alarm je Aktie und Handelstag**, nicht bei jedem Durchlauf.
- GitHub Actions startet das Programm automatisch; dein PC kann ausgeschaltet sein.
- Telegram liefert die Nachricht auf dein Handy und bei installiertem Telegram Desktop auch auf den PC.
- Keine kostenpflichtige Börsen-API und keine Verbindung zu deinem Trade-Republic-Konto nötig.

## A. Erst die Demo ansehen (Windows)

1. ZIP entpacken.
2. Python installieren, falls noch nicht vorhanden: https://www.python.org/downloads/ (bei Windows bei Bedarf **Add python.exe to PATH** wählen).
3. Die Datei `start_demo.bat` doppelklicken.
4. Im Browser öffnet sich `http://localhost:8000/?demo=1`. Alle Beispielkurse sind **frei erfunden und als Demo gekennzeichnet**.

Für macOS/Linux im Projektordner `./start_demo.sh` ausführen und die angezeigte Adresse öffnen. Die Demo sendet keine Benachrichtigungen.

## B. Telegram-Bot einrichten

1. Telegram auf dem Handy installieren und, wenn du möchtest, auch **Telegram Desktop** auf dem PC.
2. In Telegram den offiziellen Bot `@BotFather` suchen.
3. `/newbot` senden und einen Botnamen sowie einen Bot-Benutzernamen vergeben. Du erhältst einen geheimen **Bot-Token**.
4. Deinen neuen Bot öffnen und `/start` senden.
5. Im privaten Browserfenster `https://api.telegram.org/botDEIN_TOKEN/getUpdates` aufrufen und `DEIN_TOKEN` durch deinen Token ersetzen. In der JSON-Antwort steht bei `message.chat.id` eine Zahl: das ist deine **Chat-ID**. Wenn `result` leer ist, sende dem Bot eine weitere Nachricht und lade die Seite neu.
6. **Token nicht an andere weitergeben**, nicht in den Programmcode schreiben und nicht in öffentliche GitHub-Dateien eintragen. Schließe das Browserfenster nach der Abfrage.

Die offizielle Bot-API findest du unter https://core.telegram.org/bots/api .

## C. Kostenlos dauerhaft ausführen (GitHub)

Das ist eine einmalige Einrichtung. Anschließend läuft der Scanner in GitHub Actions, ohne dass dein PC eingeschaltet sein muss.

1. Kostenloses GitHub-Konto anlegen: https://github.com/ .
2. Ein neues Repository namens `boersenradar` anlegen. Für die GitHub-Pages-Web-App als **öffentliches Repository**. Prüfe, dass **keine geheimen Daten** in den Dateien stehen; eine öffentliche Webseite kann jeder sehen.
3. Alle Dateien des entpackten Projektordners **inklusive `.github/workflows/monitor.yml`** in das Repository hochladen. Einfach geht das mit *GitHub Desktop* (https://desktop.github.com/) oder git; achte darauf, auch den versteckten `.github`-Ordner mitzunehmen.
4. Im Repository zu **Settings → Secrets and variables → Actions → New repository secret** gehen. Nacheinander zwei Geheimnisse anlegen:
   - `TELEGRAM_BOT_TOKEN` = dein Bot-Token von BotFather
   - `TELEGRAM_CHAT_ID` = die Chat-ID aus `getUpdates`
5. Unter **Settings → Actions → General → Workflow permissions** die Berechtigung **Read and write permissions** ermöglichen, sofern in deinem Repository nötig; die Workflow-Datei verlangt `contents: write`, um die neuen Kursdaten zu speichern.
6. Im Tab **Actions** den Workflow **BörsenRadar Kursprüfung** öffnen, **Run workflow** anklicken und zunächst **„Nur Telegram-Testnachricht senden“** aktivieren. Du solltest eine als Test markierte Telegram-Nachricht bekommen.
7. Den Workflow nochmals manuell ohne gesetztes Häkchen ausführen. Nach dem Lauf sollten `docs/data.json` und die Seite aktualisiert sein. Das ist kein Alarm, solange kein Kursverlust die Schwelle erreicht.
8. Unter **Settings → Pages → Build and deployment → Deploy from a branch → `main` → `/docs` → Save** auswählen. GitHub zeigt anschließend die Web-App-Adresse an, beispielsweise `https://DEINNAME.github.io/boersenradar/`.

**Auf Handy installieren:** Die Web-App im Chrome-Browser öffnen → Menü `⋮` → *Zum Startbildschirm hinzufügen* / *App installieren* (wenn angeboten). **Am PC:** In Chrome oder Edge auf das Installationssymbol rechts in der Adressleiste klicken, falls angeboten. Die Web-App ist ein Dashboard; **Benachrichtigungen kommen über Telegram**, auch wenn die Webseite geschlossen ist.

## D. Aktien und Grenze anpassen

In `config.json` kannst du einstellen:

```json
"threshold_percent": -15,
"watchlist": [
  {"symbol":"DEZ.DE", "name":"Deutz", "market":"DE"},
  {"symbol":"NVDA", "name":"Nvidia", "market":"US"}
]
```

`-15` bedeutet: Alarm bei **15 % Tagesminus oder stärker**. Passe die Watchlist an. Für deutsche Aktien lautet das Yahoo-Symbol häufig `.DE`, für US-Aktien meist das Börsenkürzel. Das muss im Einzelfall geprüft werden.

Die Kurse werden über **yfinance/Yahoo Finance** abgerufen. Dabei können einzelne Symbole fehlen, Kurse verspätet oder Daten nicht erreichbar sein. Der Scanner überprüft nur Aktien in dieser **vordefinierten Watchlist**, nicht alle Aktien weltweit. Die 35 Werte können mehr oder weniger werden, je nachdem wie du die Datei änderst.

## E. Wenn du keine Nachrichten bekommst

- Ist der Bot gestartet (`/start`) und stimmen die beiden GitHub-Secrets?
- Wurde die **Testnachricht** erfolgreich gesendet?
- Läuft der Workflow unter **Actions** erfolgreich? Gibt es Fehler beim API-Abruf?
- Ist die Schwelle erreicht? Bei −15 % gibt es bewusst selten Alarm.
- Ein Wert wird **höchstens einmal pro Aktie und Handelstag** gemeldet.
- GitHub kann geplante Workflows verzögert oder in Ausnahmefällen gar nicht ausführen. Bei längerer Inaktivität des Repositorys können Zeitpläne deaktiviert werden.
- Deutsche und amerikanische Handelsplätze haben unterschiedliche Öffnungszeiten; es gibt außerhalb der Handelszeiten keine neuen regulären Kurse.

## Wichtige Grenzen

- Der Workflow ist auf **17 und 47 Minuten nach jeder Stunde von 06 bis 23 Uhr UTC, montags bis freitags** eingestellt. In Deutschland entspricht das je nach Sommer-/Winterzeit ungefähr 07/08 bis 00/01 Uhr. Es ist ein **ungefährer 30-Minuten-Check**, kein Echtzeit-Push.
- Daten von Yahoo Finance können verzögert sein. Verifiziere vor einem möglichen Kauf den ausführbaren Kurs **direkt beim Broker**. Der Abruf über `yfinance` ist kein offiziell garantiertes Datenprodukt und kann sich ändern.
- Die Überwachung vergleicht den **letzten verfügbaren Tageswert** mit dem **vorherigen Handelstag**. Sie erkennt nicht zuverlässig jede zwischenzeitliche Schwankung, die innerhalb eines halben Stundenfensters wieder verschwindet.
- Benachrichtigungen enthalten **keine Prognose über eine Erholung**. Ob ein Einbruch eine Überreaktion oder ein dauerhaftes Problem ist, muss separat geprüft werden.
- Bei einem öffentlichen GitHub-Pages-Dashboard sind die dort gezeigten Watchlist-Daten öffentlich zugänglich. Beachte Nutzungs- und Weitergabebedingungen deines Marktdatenanbieters. Für ausschließlich private Nutzung kannst du auf die öffentliche Webseite verzichten und nur Telegram-Nachrichten nutzen.
- Die Zeitpläne unterliegen GitHub-Actions-Kontingenten. Kostenpflichtige GitHub-Funktionen sind für die Grundversion nicht erforderlich, sofern du im kostenlosen Kontingent bleibst.

## Lokal testen / Entwicklung

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python scan.py --dry-run
python -m http.server 8000 --directory docs
```

Die Zugangsdaten sind lokal als Umgebungsvariablen `TELEGRAM_BOT_TOKEN` und `TELEGRAM_CHAT_ID` hinterlegbar. Nicht einchecken.
