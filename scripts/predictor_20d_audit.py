"""Walk-forward audit del predictor prezzo a 20 sedute sull'universo ETF BIGCHATGPT.

Nessuna previsione usa dati futuri: al giorno t la regressione è addestrata
solo su osservazioni il cui rendimento a 20 sedute è già noto (j+20 <= t).
Prezzi Yahoo auto-adjusted; risultati solo diagnostici, non segnali operativi.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

HORIZON = 20
TRAIN_WINDOW = 756       # circa 3 anni di sedute
MIN_TRAIN = 126          # almeno 6 mesi di campioni maturati
ZSCORE_WINDOW = 252
MODELS = ("momentum", "trend", "combined")


def kama(close, n=10, fast=2, slow=30):
    values = close.to_numpy(dtype=float)
    out = np.full(len(values), np.nan)
    if len(values) <= n:
        return pd.Series(out, index=close.index)
    fast_sc, slow_sc = 2 / (fast + 1), 2 / (slow + 1)
    out[n] = values[n]
    for i in range(n + 1, len(values)):
        change = abs(values[i] - values[i - n])
        volatility = np.abs(np.diff(values[i - n:i + 1])).sum()
        er = change / volatility if volatility > 0 else 0.0
        sc = (er * (fast_sc - slow_sc) + slow_sc) ** 2
        out[i] = out[i - 1] + sc * (values[i] - out[i - 1])
    return pd.Series(out, index=close.index)


def make_features(df):
    close, high, low = df["Close"], df["High"], df["Low"]
    ret = close.pct_change()
    roc5, roc20 = close.pct_change(5), close.pct_change(20)
    k = kama(close)
    k_slope = k.pct_change(5)
    k_distance = close / k - 1
    # Donchian riferito alle 20 sedute precedenti: la barra corrente è esclusa.
    upper = high.shift(1).rolling(20, min_periods=20).max()
    lower = low.shift(1).rolling(20, min_periods=20).min()
    donchian = (close - lower) / (upper - lower).replace(0, np.nan) - 0.5
    prev_close = close.shift(1)
    tr = pd.concat([high - low, (high - prev_close).abs(),
                    (low - prev_close).abs()], axis=1).max(axis=1)
    atr_pct = tr.rolling(14, min_periods=14).mean() / close
    vol20 = ret.rolling(20, min_periods=20).std() * np.sqrt(HORIZON)

    raw = pd.DataFrame({
        "roc5": roc5, "roc20": roc20, "k_slope": k_slope,
        "k_distance": k_distance, "donchian": donchian,
    }, index=df.index)

    # Standardizzazione mobile causale, inclusa solo l'osservazione corrente.
    z = pd.DataFrame(index=df.index)
    for col in raw:
        mu = raw[col].rolling(ZSCORE_WINDOW, min_periods=60).mean()
        sd = raw[col].rolling(ZSCORE_WINDOW, min_periods=60).std()
        z[col] = ((raw[col] - mu) / sd.replace(0, np.nan)).clip(-3, 3)

    momentum = z[["roc5", "roc20"]].mean(axis=1)
    trend = z[["k_slope", "k_distance", "donchian"]].mean(axis=1)
    combined = 0.4 * momentum + 0.6 * trend
    features = pd.DataFrame({
        "momentum": momentum, "trend": trend, "combined": combined,
        "vol20": vol20, "atr_pct": atr_pct,
    }, index=df.index)
    return features.replace([np.inf, -np.inf], np.nan)


def walk_forward(df, train_window=TRAIN_WINDOW, min_train=MIN_TRAIN):
    feat = make_features(df)
    close = df["Close"].astype(float)
    future = close.shift(-HORIZON) / close - 1
    sma200 = close.rolling(200, min_periods=200).mean()
    return60 = close.pct_change(60)
    rows = []
    for i, date in enumerate(df.index):
        if not np.isfinite(future.iloc[i]):
            continue
        if not np.isfinite(sma200.iloc[i]) or not np.isfinite(return60.iloc[i]):
            regime = "unclassified"
        elif close.iloc[i] > sma200.iloc[i] and return60.iloc[i] > 0:
            regime = "bull"
        elif close.iloc[i] < sma200.iloc[i] and return60.iloc[i] < 0:
            regime = "bear"
        else:
            regime = "sideways"
        row = {"date": date.strftime("%Y-%m-%d"), "session_index": int(i),
               "close": float(close.iloc[i]), "regime": regime,
               "actual_return_20d": float(future.iloc[i])}
        for model in MODELS:
            score = feat[model].iloc[i]
            if not np.isfinite(score):
                continue
            # Target dei soli campioni già maturati alla data i.
            end = i - HORIZON + 1
            start = max(0, end - train_window)
            train_scores = feat[model].iloc[start:end].to_numpy(dtype=float)
            train_targets = future.iloc[start:end].to_numpy(dtype=float)
            good = np.isfinite(train_scores) & np.isfinite(train_targets)
            if good.sum() < min_train:
                continue
            x, y = train_scores[good], train_targets[good]
            # OLS a una variabile; nessun campione con outcome non ancora noto.
            xm, ym = float(x.mean()), float(y.mean())
            denom = float(np.sum((x - xm) ** 2))
            beta = float(np.sum((x - xm) * (y - ym)) / denom) if denom > 1e-12 else 0.0
            forecast = ym + beta * (float(score) - xm)
            row[model + "_forecast"] = forecast
            row[model + "_historical_mean"] = ym
            row[model + "_train_n"] = int(good.sum())
        if any(k.endswith("_forecast") for k in row):
            rows.append(row)
    return rows


def metrics(rows, model):
    key = model + "_forecast"
    sample = [r for r in rows if key in r]
    if not sample:
        return {"n": 0}
    actual = np.asarray([r["actual_return_20d"] for r in sample])
    pred = np.asarray([r[key] for r in sample])
    baseline = np.zeros_like(actual)
    mae = lambda a, b: float(np.mean(np.abs(a - b)) * 100)
    rmse = lambda a, b: float(np.sqrt(np.mean((a - b) ** 2)) * 100)
    historical_mean = np.asarray([r[model + "_historical_mean"] for r in sample])
    direction = float(np.mean((pred > 0) == (actual > 0)) * 100)
    mean_direction = float(np.mean((historical_mean > 0) == (actual > 0)) * 100)
    always_positive = float(np.mean(actual > 0) * 100)
    # Campione non sovrapposto: un punto ogni 20 sedute.
    non_overlap = [r for r in sample if int(r["session_index"]) % HORIZON == 0]
    a20 = np.asarray([r["actual_return_20d"] for r in non_overlap])
    p20 = np.asarray([r[key] for r in non_overlap])
    m20 = np.asarray([r[model + "_historical_mean"] for r in non_overlap])
    non_overlap_accuracy = (round(float(np.mean((p20 > 0) == (a20 > 0)) * 100), 2)
                            if len(non_overlap) else None)
    non_overlap_mean_accuracy = (round(float(np.mean((m20 > 0) == (a20 > 0)) * 100), 2)
                                 if len(non_overlap) else None)
    return {
        "n": len(sample), "non_overlapping_n": len(non_overlap),
        "direction_accuracy_pct": round(direction, 2),
        "historical_mean_direction_accuracy_pct": round(mean_direction, 2),
        "always_positive_direction_accuracy_pct": round(always_positive, 2),
        "mae_pct_points": round(mae(actual, pred), 4),
        "historical_mean_mae_pct_points": round(mae(actual, historical_mean), 4),
        "zero_forecast_mae_pct_points": round(mae(actual, baseline), 4),
        "rmse_pct_points": round(rmse(actual, pred), 4),
        "non_overlapping_direction_accuracy_pct": non_overlap_accuracy,
        "non_overlapping_historical_mean_direction_accuracy_pct": non_overlap_mean_accuracy,
        "mean_forecast_pct": round(float(pred.mean() * 100), 4),
        "mean_actual_pct": round(float(actual.mean() * 100), 4),
    }


def run(ticker, period, output, category="unspecified"):
    raw = yf.download(ticker, period=period, interval="1d",
                      auto_adjust=True, progress=False, threads=False)
    if raw is None or raw.empty:
        raise RuntimeError("Nessun dato Yahoo per " + ticker)
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)
    required = ["High", "Low", "Close"]
    missing = [c for c in required if c not in raw.columns]
    if missing:
        raise RuntimeError("Colonne mancanti: " + ", ".join(missing))
    df = raw[required].dropna().copy()
    if len(df) < HORIZON + ZSCORE_WINDOW + MIN_TRAIN:
        raise RuntimeError("Storico insufficiente: %d barre" % len(df))
    rows = walk_forward(df)
    report = {
        "ticker": ticker, "category": category, "period_requested": period,
        "price_basis": "Yahoo Finance auto_adjust=True (OHLC adjusted)",
        "horizon_sessions": HORIZON, "history_bars": len(df),
        "first_date": df.index[0].strftime("%Y-%m-%d"),
        "last_date": df.index[-1].strftime("%Y-%m-%d"),
        "train_window_sessions": TRAIN_WINDOW, "minimum_matured_training_samples": MIN_TRAIN,
        "walk_forward": "At t, training targets j are included only when j+20 <= t; rolling window 756 sessions.",
        "models": {m: metrics(rows, m) for m in MODELS},
        "regime_metrics": {m: {reg: metrics([r for r in rows if r.get("regime") == reg], m)
                               for reg in ("bull", "bear", "sideways")}
                           for m in MODELS},
        "forecast_rows": rows,
        "warning": "Pilot research; overlapping outcomes are reported separately from 20-session non-overlapping observations. No investment signal.",
    }
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    Path(output).write_text(json.dumps(report, separators=(",", ":")), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "forecast_rows"}, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ticker", default="IWMO.MI")
    parser.add_argument("--category", default="unspecified")
    parser.add_argument("--period", default="5y")
    parser.add_argument("--output", default="artifacts/predictor_20d_iwmo.json")
    args = parser.parse_args()
    run(args.ticker, args.period, args.output, args.category)
