"""Genera il Bollettino BIGCHATGPT usando esclusivamente motori dei repository *ChatGPT."""
import json
import datetime as dt
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
GEO_BULLETIN_URL = "https://raw.githubusercontent.com/Giorgiogoldoni/geografiachatgpt/main/data/bollettino_geografico.json"

AREA_CONFIG = {
    "America del Nord": 15,
    "Europa": 12,
    "Asia e Pacifico": 15,
    "Centro e Sud America": 10,
    "Medio Oriente e Africa": 8,
    "Global": 0,
}


def load_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return default


def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "BIGCHATGPT-bulletin/2.0"})
    with urllib.request.urlopen(req, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def num(value):
    try:
        x = float(value)
        return x if x == x and abs(x) != float("inf") else None
    except (TypeError, ValueError):
        return None


def avg(rows, key):
    values = [num(r.get(key)) for r in rows]
    values = [v for v in values if v is not None]
    return round(sum(values) / len(values), 2) if values else None


def compact_geo(row):
    return {k: row.get(k) for k in (
        "ticker", "name", "isin", "geography", "module", "group", "decision",
        "momentum_1m", "momentum_3m", "momentum_6m", "momentum_12m",
        "composite_momentum", "return_68d", "volatility_annual",
        "modified_sharpe_candidate", "price", "sma200", "distance_sma200",
        "above_sma200", "absolute_momentum_positive", "eligible_trend",
        "observations", "price_date", "reason"
    )}


def area_view(name, weight, rows):
    rows = sorted(rows, key=lambda r: (
        num(r.get("modified_sharpe_candidate"))
        if num(r.get("modified_sharpe_candidate")) is not None else -1e12
    ), reverse=True)
    positive = sum(bool(r.get("eligible_trend")) for r in rows)
    negative = sum(
        not bool(r.get("above_sma200")) and not bool(r.get("absolute_momentum_positive"))
        for r in rows
    )
    candidates = [r for r in rows if r.get("decision") == "CANDIDATO ACQUISTO"]
    if candidates:
        stance = "CANDIDATI POSITIVI"
        reason = "Sono presenti candidati con prezzo sopra SMA200 e momentum annuale e trimestrale positivo."
    elif rows and negative / len(rows) >= 0.5:
        stance = "PRUDENZA"
        reason = "Prevalgono strumenti sotto SMA200 con momentum annuale negativo."
    elif positive:
        stance = "MISTA"
        reason = "Il filtro di lungo periodo è superato da alcuni strumenti, ma manca conferma completa sul momentum a 3 mesi."
    else:
        stance = "ATTENDERE"
        reason = "Non emerge una confluenza sufficiente dei filtri quantitativi."
    return {
        "name": name, "weight": weight, "count": len(rows),
        "green": positive, "red": negative,
        "avg_score": avg(rows, "composite_momentum"),
        "avg_perf7": avg(rows, "momentum_1m"),
        "avg_perf30": avg(rows, "momentum_3m"),
        "avg_stress": None, "stance": stance, "reason": reason,
        "leaders": [compact_geo(r) for r in rows[:8]],
        "buy_candidates": [compact_geo(r) for r in candidates],
    }


def build():
    DATA.mkdir(exist_ok=True)

    # La sola fonte geografica ammessa è il motore indipendente di GeografiaChatGPT.
    geo_archive = fetch_json(GEO_BULLETIN_URL)
    editions = geo_archive.get("editions") or []
    if not editions:
        raise RuntimeError("Archivio GeografiaChatGPT vuoto: bollettino non generato.")
    geo = max(editions, key=lambda x: (x.get("date", ""), x.get("generated_at", "")))
    if not geo.get("snapshot_rows") or not geo.get("engine_generated_at"):
        raise RuntimeError("Edizione GeografiaChatGPT incompleta: rifiuto dati non verificabili.")

    geo_rows = geo.get("snapshot_rows") or []
    by_module = {name: [r for r in geo_rows if r.get("module") == name]
                 for name in AREA_CONFIG}
    areas = [area_view(name, weight, by_module[name])
             for name, weight in AREA_CONFIG.items() if name != "Global"]
    global_rows = [compact_geo(r) for r in geo_rows if str(r.get("group", "")).startswith("global|")]
    factor_rows = [compact_geo(r) for r in (geo.get("factors") or [])]

    trend_counts = {
        "VERDE": sum(bool(r.get("eligible_trend")) for r in geo_rows),
        "ROSSO": sum(not bool(r.get("above_sma200")) and not bool(r.get("absolute_momentum_positive")) for r in geo_rows),
    }
    trend_counts["GRIGIO"] = max(0, len(geo_rows) - trend_counts["VERDE"] - trend_counts["ROSSO"])
    positive_share = trend_counts["VERDE"] / max(1, len(geo_rows))
    if positive_share >= 0.60:
        risk_label = "QUADRO FAVOREVOLE"
        risk_text = "La maggioranza degli strumenti supera il filtro di trend: prezzo sopra SMA200 e momentum a 12 mesi positivo."
    elif positive_share < 0.35:
        risk_label = "PRUDENZA"
        risk_text = "Una quota contenuta degli strumenti supera il filtro di trend. Evitare di anticipare i segnali."
    else:
        risk_label = "QUADRO MISTO"
        risk_text = "La partecipazione al trend è intermedia: selettività e conferme sui diversi orizzonti restano importanti."

    big = load_json(DATA / "index.json", {}) or {}
    score = load_json(DATA / "score.json", {}) or {}
    audit = load_json(DATA / "reversion_audit.json", {}) or {}
    big_rows = big.get("righe", [])
    recent_signals = []
    for row in big_rows:
        dates = row.get("s") or {}
        if dates:
            recent_signals.append({
                "ticker": row.get("t"), "name": row.get("n"),
                "date": max(str(d) for d in dates.values()), "count": len(dates)
            })
    recent_signals.sort(key=lambda r: r["date"], reverse=True)

    score_rows = [r for r in score.get("rows", []) if r.get("eligible") is True]
    score_rows.sort(key=lambda r: num(r.get("score")) if num(r.get("score")) is not None else -999, reverse=True)

    mr = {"trades": 0, "open": 0, "closed": 0}
    smr = {"trades": 0, "open": 0, "closed": 0}
    for row in audit.get("tickers", []):
        target = mr if row.get("system") == "mr" else smr if row.get("system") == "smr" else None
        if target is None:
            continue
        trades = row.get("trades") or []
        target["trades"] += len(trades)
        target["open"] += sum(t.get("status") == "open" for t in trades)
        target["closed"] += sum(t.get("status") == "closed" for t in trades)

    today = dt.datetime.now(ZoneInfo("Europe/Rome")).date().isoformat()
    generated = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    price_date = geo.get("price_date") or "non disponibile"
    summary = (
        f"GeografiaChatGPT: {len(geo_rows)} strumenti geografici calcolati sui dati disponibili al {price_date}; "
        f"{trend_counts['VERDE']} superano il filtro di trend, {trend_counts['GRIGIO']} sono intermedi e "
        f"{trend_counts['ROSSO']} non superano né il filtro SMA200 né il momentum annuale. "
        f"Il motore BIGCHATGPT monitora inoltre {len(big_rows)} ETF."
    )

    payload = {
        "date": today, "generated": generated,
        "geo_updated": geo.get("engine_generated_at"),
        "geo_source": "GeografiaChatGPT · geografia-motore",
        "geo_price_date": price_date,
        "risk_label": risk_label, "risk_text": risk_text,
        "summary": summary, "trend_counts": trend_counts, "areas": areas,
        "global": global_rows, "factors": factor_rows,
        "big": {"generated": big.get("gen"), "universe": len(big_rows),
                "recent_signals": recent_signals[:12]},
        "top20": {
            "generated": score.get("generated"), "period": score.get("period"),
            "rows": [{k: r.get(k) for k in (
                "t", "name", "score", "score20", "score40", "score60",
                "roc20", "roc40", "roc60", "rsi14", "adx14", "atr_pct", "date", "coverage"
            )} for r in score_rows[:20]]
        },
        "mean_reversion": {"generated": audit.get("generated"), "mr": mr, "smr": smr},
        "method": {
            "geography": "GeografiaChatGPT: momentum 1/3/6/12 mesi, momentum composito 40/30/30 e filtro trend prezzo > SMA200 + momentum 12 mesi positivo.",
            "global": "Gli ETF Global sono separati dalle classifiche geografiche.",
            "factors": "I fattori sono classificati separatamente dai Paesi e dalle aree.",
            "big": "BIGCHATGPT: segnali dei sistemi Trend, Momentum, Indicatori, Inversione e Breakout.",
            "top20": "Score tecnico 0–100 sui tre orizzonti 20/40/60 sedute; non è una previsione di rendimento.",
            "decision": "CANDIDATO ACQUISTO richiede prezzo sopra SMA200, momentum 12 mesi positivo e momentum 3 mesi positivo. È una classificazione quantitativa, non un ordine automatico.",
            "provenance": "Sono ammessi esclusivamente dati e segnali prodotti dai repository il cui nome termina con ChatGPT. Nessun feed o segnale RAPTOR è ammesso."
        },
    }
    (DATA / "bollettino.json").write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )

    # Non riutilizzare lo storico precedente: conteneva edizioni con dati RAPTOR.
    # Da questa versione l'archivio riparte esclusivamente da fonti *ChatGPT.
    history = [payload]
    (DATA / "bollettino_storico.json").write_text(
        json.dumps({"updated": generated, "issues": history}, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8"
    )
    print("Bollettino generato:", today, "| fonte geografica: GeografiaChatGPT",
          "| strumenti geografici:", len(geo_rows), "| storico pulito:", len(history))


if __name__ == "__main__":
    build()
