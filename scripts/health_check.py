"""Controllo integrita' e freschezza dei dati pubblicati da BIGCHATGPT."""
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CHARTS = DATA / "charts"
NOW = datetime.now(timezone.utc)

def parse_date(value):
    if not value:
        return None
    try:
        s = str(value).replace(" UTC", "+00:00")
        d = datetime.fromisoformat(s)
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return d.astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None

def age_days(value):
    d = parse_date(value)
    return round((NOW - d).total_seconds() / 86400, 2) if d else None

def main():
    universe_path = DATA / "universo.json"
    universe = json.loads(universe_path.read_text(encoding="utf-8")) if universe_path.exists() else []
    rrg_path = DATA / "rrg.json"
    rrg_global = json.loads(rrg_path.read_text(encoding="utf-8")) if rrg_path.exists() else {}
    rrg_generated = rrg_global.get("generated")
    rrg_age = age_days(rrg_generated)
    results = []
    missing = []
    for item in universe:
        ticker = item.get("t", "")
        path = CHARTS / (ticker.replace(".", "_") + ".json")
        if not path.exists():
            missing.append(ticker)
            results.append({"ticker": ticker, "status": "MANCANTE", "quote_date": None,
                            "file_generated": None, "file_age_days": None,
                            "rrg_date": None, "rrg_generated": rrg_generated, "rrg_status": "MANCANTE"})
            continue
        try:
            chart = json.loads(path.read_text(encoding="utf-8"))
            quote_date = chart.get("u")
            file_generated = chart.get("gen")
            file_age = age_days(file_generated)
            rrg = chart.get("rrg") or {}
            rrg_date = rrg.get("date")
            rrg_age_days = age_days(rrg_date)
            problems = []
            if not chart.get("d"):
                problems.append("serie prezzi vuota")
            if not quote_date:
                problems.append("ultima quotazione non dichiarata")
            elif age_days(quote_date) is None or age_days(quote_date) > 5:
                problems.append("quotazione vecchia")
            if file_age is None or file_age > 1.5:
                problems.append("file non aggiornato")
            if not rrg_date:
                rrg_status = "MANCANTE"
                problems.append("RRG mancante")
            elif rrg_age_days is None or rrg_age_days > 10:
                rrg_status = "VECCHIO"
                problems.append("RRG vecchio")
            else:
                rrg_status = "OK"
            status = "ERRORE" if problems else "OK"
            results.append({"ticker": ticker, "status": status, "quote_date": quote_date,
                            "quote_age_days": age_days(quote_date), "file_generated": file_generated,
                            "file_age_days": file_age, "rrg_date": rrg_date,
                            "rrg_status": rrg_status, "rrg_generated": rrg_generated, "problems": problems})
        except Exception as exc:
            results.append({"ticker": ticker, "status": "ERRORE", "quote_date": None,
                            "file_generated": None, "file_age_days": None,
                            "rrg_date": None, "rrg_generated": rrg_generated, "rrg_status": "ERRORE",
                            "problems": [str(exc)[:180]]})
    errors = [x for x in results if x["status"] != "OK"]
    payload = {
        "generated": NOW.strftime("%Y-%m-%d %H:%M UTC"),
        "thresholds": {"quote_stale_days": 5, "file_stale_days": 1.5, "rrg_stale_days": 10},
        "rrg_snapshot_generated": rrg_generated,
        "rrg_global_status": "MANCANTE" if not rrg_generated else ("VECCHIO" if rrg_age is None or rrg_age > 1.5 else "OK"),
        "universe_count": len(universe), "checked_count": len(results),
        "ok_count": len(results) - len(errors), "error_count": len(errors),
        "missing_count": len(missing), "missing_tickers": missing,
        "errors": errors, "tickers": results
    }
    (DATA / "health.json").write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("HEALTH:", payload["ok_count"], "OK |", payload["error_count"], "con anomalie |",
          payload["missing_count"], "file mancanti | RRG globale:", payload["rrg_global_status"])
    if not universe or len(results) != len(universe):
        raise SystemExit("ERRORE: controllo copertura universo incompleto")
    if payload["missing_count"]:
        print("ATTENZIONE: file grafico mancanti:", ", ".join(missing[:20]))
    if payload["rrg_global_status"] == "MANCANTE":
        print("ATTENZIONE: snapshot RRG globale mancante")

if __name__ == "__main__":
    main()
