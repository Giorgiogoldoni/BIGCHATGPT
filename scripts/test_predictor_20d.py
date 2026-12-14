import unittest
import numpy as np
import pandas as pd

from predictor_20d_audit import HORIZON, make_features, walk_forward


def sample_frame(n=1450):
    rng = np.random.default_rng(42)
    idx = pd.bdate_range("2019-01-02", periods=n)
    r = rng.normal(0.0003, 0.012, n)
    close = 100 * np.exp(np.cumsum(r))
    high = close * (1 + rng.uniform(0.001, 0.015, n))
    low = close * (1 - rng.uniform(0.001, 0.015, n))
    return pd.DataFrame({"High": high, "Low": low, "Close": close}, index=idx)


class PredictorAuditTests(unittest.TestCase):
    def test_features_are_causal(self):
        df = sample_frame(500)
        full = make_features(df)
        prefix = make_features(df.iloc[:350])
        pd.testing.assert_frame_equal(
            full.iloc[:350], prefix, check_exact=False, rtol=1e-10, atol=1e-10
        )

    def test_training_targets_are_matured_before_prediction(self):
        df = sample_frame()
        rows = walk_forward(df)
        self.assertTrue(rows)
        # La prima previsione utile non può arrivare prima di un campione
        # minimo di target maturati, oltre all'orizzonte di 20 sedute.
        first = pd.Timestamp(rows[0]["date"])
        self.assertGreaterEqual((first - df.index[0]).days, 140)

    def test_forecast_does_not_change_when_future_data_is_appended(self):
        df = sample_frame()
        full = walk_forward(df)
        cut = 1200
        prefix = walk_forward(df.iloc[:cut])
        full_by_date = {r["date"]: r for r in full}
        prefix_by_date = {r["date"]: r for r in prefix}
        common = set(prefix_by_date) & set(full_by_date)
        self.assertTrue(common)
        for date in common:
            self.assertEqual(prefix_by_date[date]["regime"], full_by_date[date]["regime"])
            for model in ("momentum", "trend", "combined"):
                key = model + "_forecast"
                if key in prefix_by_date[date]:
                    self.assertAlmostEqual(
                        prefix_by_date[date][key], full_by_date[date][key], places=12
                    )

    def test_non_overlapping_sample_uses_fixed_session_grid(self):
        df = sample_frame()
        rows = walk_forward(df)
        sample = [r for r in rows if "trend_forecast" in r]
        selected = [int(r["session_index"]) for r in sample if int(r["session_index"]) % HORIZON == 0]
        self.assertGreater(len(selected), 0)
        self.assertTrue(all((b - a) == HORIZON for a, b in zip(selected, selected[1:])))

    def test_horizon_is_twenty_sessions(self):
        self.assertEqual(HORIZON, 20)


if __name__ == "__main__":
    unittest.main(verbosity=2)
