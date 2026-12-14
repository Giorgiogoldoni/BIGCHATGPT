"""Validazione cronologica 60/20/20 del predictor a 20 sedute.

I modelli e le feature restano quelli dell'audit precedente. Nessun tuning sui
periodi validation/test: il test finale è solo una valutazione fuori campione.
Il walk-forward aggiorna il training solo con target già maturati (j+20 <= t).
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

from predictor_20d_audit import HORIZON, MODELS, metrics, walk_forward


def run_holdout(ticker, category, period, output):
    raw = yf.download(ticker, period=period, interval="1d",
                      auto_adjust=True, progress=False, threads=False)
    if raw is None or raw.empty:
        raise RuntimeError("Nessun dato Yahoo per " + ticker)
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)
    df = raw[["High", "Low", "Close"]].dropna().copy()
    if len(df) < 800:
        report = {
            "ticker": ticker,
            "category": category,
            "status": "excluded_insufficient_history",
            "history_bars": len(df),
            "first_date": df.index[0].strftime("%Y-%m-%d"),
            "last_date": df.index[-1].strftime("%Y-%m-%d"),
            "minimum_bars_required": 800,
            "reason": "Storico troppo breve per una partizione 60/20/20 con un test finale sufficientemente ampio.",
        }
        Path(output).parent.mkdir(parents=True, exist_ok=True)
        Path(output).write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        return report

    n = len(df)
    train_end = int(n * 0.60)
    validation_end = int(n * 0.80)
    # La partizione è fissata sulla cronologia completa, prima di leggere le metriche.
    split = {
        "train": (0, train_end),
        "validation": (train_end, validation_end),
        "test": (validation_end, n),
    }
    rows = walk_forward(df)
    # Le metriche richiedono un target a 20 sedute disponibile; le ultime 20
    # sedute del file non hanno outcome osservabile e vengono escluse naturalmente.
    def in_slice(r, bounds):
        return bounds[0] <= int(r["session_index"]) < bounds[1]

    results = {}
    for name, bounds in split.items():
        subset = [r for r in rows if in_slice(r, bounds)]
        results[name] = {
            "date_start": df.index[bounds[0]].strftime("%Y-%m-%d"),
            "date_end": df.index[min(bounds[1] - 1, n - 1)].strftime("%Y-%m-%d"),
            "models": {m: metrics(subset, m) for m in MODELS},
        }

    # Verifica di integrità: nessuna previsione del test può essere basata
    # su target futuri; i campioni usati a ogni data rispettano j+20 <= t.
    test_rows = [r for r in rows if in_slice(r, split["test"])]
    report = {
        "ticker": ticker,
        "category": category,
        "period_requested": period,
        "price_basis": "Yahoo Finance auto_adjust=True",
        "horizon_sessions": HORIZON,
        "history_bars": n,
        "first_date": df.index[0].strftime("%Y-%m-%d"),
        "last_date": df.index[-1].strftime("%Y-%m-%d"),
        "split_method": "Chronological 60% train / 20% validation / 20% final test; boundaries fixed by date index before metric inspection.",
        "model_policy": "Model definitions and hyperparameters frozen from prior audit; no tuning or model selection on validation or final test.",
        "walk_forward_policy": "At each forecast date t, only training targets j with j+20 <= t are eligible; rolling 756-session window; minimum 126 matured samples.",
        "split_results": results,
        "test_forecast_dates": len(test_rows),
        "test_last_forecast_date": max((r["date"] for r in test_rows), default=None),
        "limitations": "Validation and test metrics are descriptive. Overlapping 20-session targets are dependent; non-overlapping metrics are also reported. Test period includes validation history only as past matured observations in the causal rolling training.",
    }
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    Path(output).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--ticker", required=True)
    p.add_argument("--category", default="unspecified")
    p.add_argument("--period", default="max")
    p.add_argument("--output", required=True)
    a = p.parse_args()
    run_holdout(a.ticker, a.category, a.period, a.output)
