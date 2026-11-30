"""BörsenRadar: watchlist monitor. No orders, no financial recommendation.

Runs on GitHub Actions, writes docs/data.json, sends Telegram only for new
single-day drawdowns. The free Yahoo feed may be delayed or unavailable.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus
import html
import json
import math
import os
import sys

BASE = Path(__file__).resolve().parent
CONFIG_FILE = BASE / "config.json"
STATE_FILE = BASE / "state.json"
DATA_FILE = BASE / "docs" / "data.json"


def load_json(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default.copy()


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def numeric(value: Any) -> float | None:
    try:
        output = float(value)
        return output if math.isfinite(output) else None
    except (ValueError, TypeError):
        return None


def compute_change(current: Any, previous_close: Any) -> float | None:
    current = numeric(current)
    previous_close = numeric(previous_close)
    if current is None or previous_close is None or current <= 0 or previous_close <= 0:
        return None
    return round((current / previous_close - 1) * 100, 2)


def extract_quotes(raw: Any, entries: list[dict[str, str]], now: datetime, max_age_days: int) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse yfinance batch daily bars; latest daily bar updates intraday if offered.

    The date is a *session day*, not the precise last trade time. Avoid
    labeling prices as live or from a specific minute.
    """
    import pandas as pd

    results: list[dict[str, Any]] = []
    failures: list[str] = []
    symbols = [e["symbol"] for e in entries]
    for entry in entries:
        symbol = entry["symbol"]
        try:
            if isinstance(raw.columns, pd.MultiIndex):
                if symbol in raw.columns.get_level_values(0):
                    frame = raw[symbol]
                elif symbol in raw.columns.get_level_values(1):
                    frame = raw.xs(symbol, axis=1, level=1)
                else:
                    raise ValueError("Kein Kursdatensatz")
            else:
                if len(symbols) != 1:
                    raise ValueError("Unerwartetes Datenformat")
                frame = raw
            if "Close" not in frame.columns:
                raise ValueError("Kein Schlusskurs")
            valid = frame.dropna(subset=["Close"])
            if len(valid) < 2:
                raise ValueError("Weniger als zwei Handelstage")
            latest, prior = valid.iloc[-1], valid.iloc[-2]
            current, previous = numeric(latest["Close"]), numeric(prior["Close"])
            change = compute_change(current, previous)
            if change is None:
                raise ValueError("Ungültiger Preis")
            day = pd.Timestamp(valid.index[-1]).date().isoformat()
            age = (now.date() - datetime.fromisoformat(day).date()).days
            # A weekend or holiday can delay sessions; flag as stale, don't trigger.
            stale = age < 0 or age > max_age_days
            results.append({
                "symbol": symbol,
                "name": entry["name"],
                "market": entry["market"],
                "currency": "EUR" if entry["market"] == "DE" else "USD",
                "price": round(current, 4),
                "previous_close": round(previous, 4),
                "change_percent": change,
                "session_date": day,
                "stale": stale,
                "url": "https://finance.yahoo.com/quote/" + quote_plus(symbol),
            })
        except Exception as exc:  # one bad ticker must not stop all others
            failures.append(f"{symbol}: {type(exc).__name__}: {exc}")
    return results, failures


def load_market(entries: list[dict[str, str]], now: datetime, max_age_days: int) -> tuple[list[dict[str, Any]], list[str]]:
    import yfinance as yf
    symbols = [e["symbol"] for e in entries]
    raw = yf.download(
        tickers=symbols,
        period="5d",
        interval="1d",
        auto_adjust=True,
        threads=False,
        progress=False,
        timeout=18,
        group_by="ticker",
    )
    return extract_quotes(raw, entries, now, max_age_days)


def telegram_message(row: dict[str, Any], threshold: float) -> str:
    name = html.escape(row["name"])
    sym = html.escape(row["symbol"])
    pct = row["change_percent"]
    currency = row["currency"]
    url = html.escape(row["url"], quote=True)
    query = quote_plus(row["name"] + " Aktie Kurssturz Ursache")
    return (
        f"🚨 <b>BörsenRadar: auffälliger Kursverlust</b>\n\n"
        f"<b>{name} ({sym})</b>\n"
        f"📉 Veränderung ggü. vorherigem Handelstag: <b>{pct:+.2f} %</b>\n"
        f"💶 Letzter verfügbarer Kurs: <b>{row['price']:.2f} {currency}</b>\n"
        f"📅 Kursdatum: {row['session_date']}\n\n"
        "⚠️ <b>Keine bestätigte Kaufchance.</b> Ursache, Liquidität, Unternehmensmeldungen "
        "und mögliche weitere Verluste vor einem Kauf prüfen. Kurse können verzögert sein.\n\n"
        f"<a href=\"{url}\">Kurs ansehen</a> · "
        f"<a href=\"https://www.google.com/search?tbm=nws&amp;q={query}\">Nachrichten prüfen</a>"
    )


def send_telegram(message: str, token: str, chat_id: str) -> None:
    import requests
    response = requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat_id, "text": message, "parse_mode": "HTML", "disable_web_page_preview": True},
        timeout=20,
    )
    response.raise_for_status()
    body = response.json()
    if not body.get("ok"):
        raise RuntimeError("Telegram hat den Versand nicht bestätigt")


def prepare_alerts(
    rows: list[dict[str, Any]], state: dict[str, Any], threshold: float, minimum_price: float
) -> list[tuple[str, dict[str, Any]]]:
    sent = state.get("sent", {})
    out = []
    for row in rows:
        if row.get("stale") or row["price"] < minimum_price or row["change_percent"] > threshold:
            continue
        alert_id = row["symbol"] + "|" + row["session_date"]
        if alert_id not in sent:
            out.append((alert_id, row))
    return out


def purge_old_state(state: dict[str, Any], now: datetime) -> dict[str, Any]:
    cutoff = (now.date() - timedelta(days=30)).isoformat()
    state["sent"] = {
        k: v for k, v in state.get("sent", {}).items()
        if k.rsplit("|", 1)[-1] >= cutoff
    }
    state["recent_alerts"] = [
        a for a in state.get("recent_alerts", [])
        if str(a.get("session_date", "")) >= cutoff
    ][:80]
    return state


def main() -> int:
    p = argparse.ArgumentParser(description="BörsenRadar Watchlist-Scanner")
    p.add_argument("--dry-run", action="store_true", help="Nicht an Telegram senden")
    p.add_argument("--test-telegram", action="store_true", help="Nur eine eindeutig gekennzeichnete Testnachricht senden")
    args = p.parse_args()
    if args.test_telegram:
        token = os.getenv("TELEGRAM_BOT_TOKEN", "")
        chat_id = os.getenv("TELEGRAM_CHAT_ID", "")
        if not token or not chat_id:
            print("Telegram-Secrets fehlen.", file=sys.stderr)
            return 1
        send_telegram("✅ <b>BörsenRadar – Testnachricht</b>\nDie Verbindung funktioniert. Dies ist <b>kein echtes Kurssignal</b>.", token, chat_id)
        print("Testnachricht versendet.")
        return 0
    now = datetime.now(timezone.utc)
    config = load_json(CONFIG_FILE, {})
    entries = config.get("watchlist", [])
    threshold = float(config.get("threshold_percent", -15))
    minimum_price = float(config.get("min_price", 1))
    age = int(config.get("max_quote_age_days", 4))
    if not entries or not -99 <= threshold < 0:
        print("Ungültige Konfiguration", file=sys.stderr)
        return 1

    state = purge_old_state(load_json(STATE_FILE, {"sent": {}, "recent_alerts": []}), now)
    errors: list[str] = []
    try:
        rows, errors = load_market(entries, now, age)
    except Exception as exc:
        rows = []
        errors = [f"Kursdatenanbieter vorübergehend nicht verfügbar: {type(exc).__name__}: {exc}"]
    alerts = prepare_alerts(rows, state, threshold, minimum_price)
    token, chat_id = os.getenv("TELEGRAM_BOT_TOKEN", ""), os.getenv("TELEGRAM_CHAT_ID", "")
    sent_this_run = 0
    for alert_id, row in alerts:
        if args.dry_run or not (token and chat_id):
            print(f"MÖGLICHER ALARM (nicht gesendet): {row['name']} {row['change_percent']:+.2f}%")
            continue
        try:
            send_telegram(telegram_message(row, threshold), token, chat_id)
        except Exception as exc:
            errors.append(f"Telegram für {row['symbol']}: {type(exc).__name__}: {exc}")
            continue
        sent_this_run += 1
        state["sent"][alert_id] = now.isoformat()
        state["recent_alerts"].insert(0, {
            "symbol": row["symbol"], "name": row["name"],
            "change_percent": row["change_percent"], "session_date": row["session_date"],
            "detected_at": now.isoformat(),
        })
    write_json(STATE_FILE, state)
    result = {
        "status": "ok" if rows and not errors else "partial" if rows else "error",
        "updated_at": now.isoformat(),
        "source": "Yahoo Finance (via yfinance) – Zeitverzögerung möglich",
        "threshold_percent": threshold,
        "watchlist_count": len(entries),
        "quotes": sorted(rows, key=lambda x: x["change_percent"]),
        "recent_alerts": state["recent_alerts"][:30],
        "errors": errors[:25],
        "alerts_sent_this_run": sent_this_run,
    }
    write_json(DATA_FILE, result)
    print(f"Geprüft: {len(rows)}/{len(entries)} | neue Alarme: {sent_this_run} | Fehler: {len(errors)}")
    # Let the action persist any partial dashboard even when the feed is down.
    return 0


if __name__ == "__main__":
    sys.exit(main())
