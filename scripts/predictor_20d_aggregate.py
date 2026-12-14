"""Aggrega risultati multi-ETF per categoria, modello e regime."""
import argparse
import json
from pathlib import Path
from statistics import mean


MODELS = ("momentum", "trend", "combined")
REGIMES = ("bull", "bear", "sideways")


def avg(items, key):
    vals = [x.get(key) for x in items if isinstance(x.get(key), (int, float))]
    return round(mean(vals), 4) if vals else None


def summarize(reports):
    out = {}
    for model in MODELS:
        ms = [r.get("models", {}).get(model, {}) for r in reports]
        valid = [m for m in ms if m.get("n", 0)]
        out[model] = {
            "etfs": len(valid),
            "mean_mae_pct_points": avg(valid, "mae_pct_points"),
            "mean_historical_mae_pct_points": avg(valid, "historical_mean_mae_pct_points"),
            "mean_zero_mae_pct_points": avg(valid, "zero_forecast_mae_pct_points"),
            "mean_direction_accuracy_pct": avg(valid, "direction_accuracy_pct"),
            "mean_historical_direction_accuracy_pct": avg(valid, "historical_mean_direction_accuracy_pct"),
            "mean_always_positive_accuracy_pct": avg(valid, "always_positive_direction_accuracy_pct"),
            "mean_non_overlapping_accuracy_pct": avg(valid, "non_overlapping_direction_accuracy_pct"),
            "mae_wins_vs_historical_mean": sum(m["mae_pct_points"] < m["historical_mean_mae_pct_points"] for m in valid if m.get("historical_mean_mae_pct_points") is not None),
            "mae_wins_vs_zero": sum(m["mae_pct_points"] < m["zero_forecast_mae_pct_points"] for m in valid if m.get("zero_forecast_mae_pct_points") is not None),
            "direction_wins_vs_always_positive": sum(m["direction_accuracy_pct"] > m["always_positive_direction_accuracy_pct"] for m in valid if m.get("always_positive_direction_accuracy_pct") is not None),
        }
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", default="artifacts")
    parser.add_argument("--json", default="artifacts/predictor_20d_universe_summary.json")
    parser.add_argument("--markdown", default="artifacts/predictor_20d_universe_summary.md")
    args = parser.parse_args()

    files = sorted(Path(args.input_dir).glob("category_*.json"))
    categories, all_reports, failures = {}, [], []
    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        reports = data.get("reports", [])
        all_reports.extend(reports)
        failures.extend({"category": data.get("category"), **x} for x in data.get("failed_tickers", []))
        categories[data.get("category", path.stem)] = {
            "requested": len(data.get("requested_tickers", [])),
            "successful": len(reports),
            "failed": data.get("failed_tickers", []),
            "models": summarize(reports),
            "tickers": [{
                "ticker": r["ticker"], "history_bars": r["history_bars"],
                "first_date": r["first_date"], "last_date": r["last_date"],
                "models": r["models"], "regime_metrics": r.get("regime_metrics", {})
            } for r in reports]
        }

    overall = summarize(all_reports)
    regime_summary = {}
    for model in MODELS:
        regime_summary[model] = {}
        for regime in REGIMES:
            ms = [r.get("regime_metrics", {}).get(model, {}).get(regime, {}) for r in all_reports]
            valid = [m for m in ms if m.get("n", 0)]
            regime_summary[model][regime] = {
                "etf_regime_samples": len(valid),
                "mean_mae_pct_points": avg(valid, "mae_pct_points"),
                "mean_historical_mae_pct_points": avg(valid, "historical_mean_mae_pct_points"),
                "mean_zero_mae_pct_points": avg(valid, "zero_forecast_mae_pct_points"),
                "mean_direction_accuracy_pct": avg(valid, "direction_accuracy_pct"),
                "mean_historical_direction_accuracy_pct": avg(valid, "historical_mean_direction_accuracy_pct"),
                "mean_always_positive_accuracy_pct": avg(valid, "always_positive_direction_accuracy_pct"),
            }

    result = {
        "universe": "BIGCHATGPT core source, filtered to non-leveraged equity UCITS ETFs",
        "category_files": len(files),
        "successful_tickers": len(all_reports),
        "failed_tickers": failures,
        "overall_unweighted_etf_average": overall,
        "by_regime_unweighted_etf_average": regime_summary,
        "categories": categories,
    }
    Path(args.json).parent.mkdir(parents=True, exist_ok=True)
    Path(args.json).write_text(json.dumps(result, indent=2), encoding="utf-8")

    lines = [
        "# Predictor 20 sedute — audit esteso BIGCHATGPT",
        "",
        f"- ETF con storico valido: **{len(all_reports)}**",
        f"- Gruppi di categoria: **{len(categories)}**",
        f"- Ticker non disponibili/storico insufficiente: **{len(failures)}**",
        "- Orizzonte: 20 sedute; walk-forward causale; storico richiesto 5 anni.",
        "- Regimi: rialzista (prezzo > SMA200 e rendimento 60 sedute positivo), ribassista (prezzo < SMA200 e rendimento 60 sedute negativo), laterale (gli altri casi).",
        "- Medie non ponderate per ETF: ogni strumento ha lo stesso peso, indipendentemente dal numero di osservazioni.",
        "",
        "## Risultati complessivi",
        "",
        "| Modello | MAE modello | MAE media storica | MAE zero | Accuratezza | Sempre positivo | MAE win vs media | MAE win vs zero |",
        "|---|---:|---:|---:|---:|---:|---:|---:|"
    ]
    for model, m in overall.items():
        lines.append(f"| {model} | {m['mean_mae_pct_points']} | {m['mean_historical_mae_pct_points']} | {m['mean_zero_mae_pct_points']} | {m['mean_direction_accuracy_pct']}% | {m['mean_always_positive_accuracy_pct']}% | {m['mae_wins_vs_historical_mean']}/{m['etfs']} | {m['mae_wins_vs_zero']}/{m['etfs']} |")
    lines += ["", "## Risultati per categoria", "", "| Categoria | ETF validi | Trend MAE | Trend media storica | Trend accuratezza | Baseline sempre positiva |", "|---|---:|---:|---:|---:|---:|"]
    for category, data in categories.items():
        m = data["models"].get("trend", {})
        lines.append(f"| {category} | {data['successful']}/{data['requested']} | {m.get('mean_mae_pct_points')} | {m.get('mean_historical_mae_pct_points')} | {m.get('mean_direction_accuracy_pct')}% | {m.get('mean_always_positive_accuracy_pct')}% |")
    lines += ["", "## Analisi per regime di mercato", "", "| Modello | Regime | ETF-regime | MAE modello | MAE media storica | MAE zero | Accuratezza | Sempre positivo |", "|---|---|---:|---:|---:|---:|---:|---:|"]
    for model in MODELS:
        for regime in REGIMES:
            m = regime_summary[model][regime]
            lines.append(f"| {model} | {regime} | {m['etf_regime_samples']} | {m['mean_mae_pct_points']} | {m['mean_historical_mae_pct_points']} | {m['mean_zero_mae_pct_points']} | {m['mean_direction_accuracy_pct']}% | {m['mean_always_positive_accuracy_pct']}% |")
    lines += ["", "## Interpretazione e regola decisionale", "",
              "Un modello non viene promosso solo perché supera un benchmark in una singola categoria. Deve migliorare MAE rispetto alla media storica e al forecast zero, e mostrare un vantaggio direzionale stabile rispetto alla baseline sempre positiva, su più categorie e regimi. I risultati sono medie descrittive, non test di significatività; i rendimenti a 20 sedute sovrapposti non sono osservazioni indipendenti.",
              "",
              "I singoli ETF e le rispettive metriche sono disponibili nel file JSON associato. Le categorie con pochi ETF o con storico recente vanno considerate esplorative."]
    Path(args.markdown).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
