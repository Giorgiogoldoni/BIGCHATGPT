"""Esegue il predictor su tutti i ticker di una categoria, senza interrompere il gruppo."""
import argparse
import json
import re
import time
from pathlib import Path

from predictor_20d_audit import run


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tickers", required=True, help="Ticker separati da virgola")
    parser.add_argument("--category", required=True)
    parser.add_argument("--period", default="5y")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    tickers = list(dict.fromkeys(t.strip() for t in args.tickers.split(",") if t.strip()))
    reports, failures = [], []
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "-", args.category.lower()).strip("-")

    for i, ticker in enumerate(tickers):
        try:
            report = run(ticker, args.period, out.parent / (slug + "_" + ticker.replace(".", "_") + ".json"), args.category)
            reports.append(report)
        except Exception as exc:
            failures.append({"ticker": ticker, "error": str(exc)[:500]})
            print("TICKER FAILED:", ticker, repr(exc), flush=True)
        if i + 1 < len(tickers):
            time.sleep(1.5)

    result = {
        "category": args.category,
        "period_requested": args.period,
        "requested_tickers": tickers,
        "successful_tickers": len(reports),
        "failed_tickers": failures,
        "reports": reports,
    }
    out.write_text(json.dumps(result, separators=(",", ":")), encoding="utf-8")
    print(json.dumps({
        "category": args.category,
        "requested": len(tickers),
        "successful": len(reports),
        "failed": failures,
        "output": str(out),
    }, indent=2))
    if not reports:
        raise SystemExit("Nessun ticker con storico valido nella categoria " + args.category)


if __name__ == "__main__":
    main()
