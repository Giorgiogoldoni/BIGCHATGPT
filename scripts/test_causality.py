"""Test di causalita' dei 14 sistemi BIG: i segnali passati non devono cambiare
quando si aggiungono barre future. Eseguibile con: python -m unittest test_causality.py
"""
import unittest
import numpy as np
import pandas as pd

import systems as S
import core_engine as G


def serie_sintetica(n=1200, seed=20261113):
    """OHLCV deterministico, con trend, fasi laterali e shock di volatilita'."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2018-01-02", periods=n)
    regime = np.sin(np.arange(n) / 85.0) * 0.0007
    shocks = rng.normal(0.00015 + regime, 0.018, n)
    # Alcuni shock negativi/positivi controllati per stimolare i sistemi.
    shocks[180] -= 0.16
    shocks[181] += 0.09
    shocks[420] -= 0.12
    shocks[421] += 0.08
    shocks[760] += 0.13
    close = 100.0 * np.exp(np.cumsum(shocks))
    prev = np.r_[close[0], close[:-1]]
    open_ = prev * (1 + rng.normal(0, 0.004, n))
    spread_hi = rng.uniform(0.001, 0.025, n)
    spread_lo = rng.uniform(0.001, 0.025, n)
    high = np.maximum(open_, close) * (1 + spread_hi)
    low = np.minimum(open_, close) * (1 - spread_lo)
    volume = rng.integers(100_000, 2_000_000, n)
    return pd.DataFrame(
        {"Open": open_, "High": high, "Low": low, "Close": close, "Volume": volume},
        index=dates,
    )


class CausalityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = serie_sintetica()

    def test_past_entries_do_not_change_when_future_bars_are_added(self):
        full_events, _ = S.calcola(self.df)
        cutoffs = (250, 400, 600, 800, 1000)
        for end in cutoffs:
            prefix = self.df.iloc[:end]
            prefix_events, _ = S.calcola(prefix)
            last_date = str(prefix.index[-1].date())

            expected = [
                (e[0], e[1], round(float(e[3]), 4))
                for e in full_events if e[0] <= last_date
            ]
            observed = [
                (e[0], e[1], round(float(e[3]), 4))
                for e in prefix_events
            ]
            self.assertEqual(
                observed, expected,
                msg=("Segnali storici modificati aggiungendo barre future "
                     f"(prefisso fino a {last_date})."),
            )

    def test_past_exits_do_not_change_when_future_bars_are_added(self):
        _, full_meta = S.calcola(self.df)
        cutoffs = (250, 400, 600, 800, 1000)
        for end in cutoffs:
            prefix = self.df.iloc[:end]
            _, prefix_meta = S.calcola(prefix)
            last_date = str(prefix.index[-1].date())

            def closed_by_cutoff(meta):
                return sorted(
                    (t[0], t[1], round(float(t[2]), 4), t[3],
                     round(float(t[4]), 4), t[5])
                    for t in meta["tr"]
                    if t[3] is not None and t[3] <= last_date
                )

            self.assertEqual(
                closed_by_cutoff(prefix_meta), closed_by_cutoff(full_meta),
                msg=("Uscite storiche modificate aggiungendo barre future "
                     f"(prefisso fino a {last_date})."),
            )

    def test_core_can_emit_buy2_and_buy3(self):
        # BUY3 soddisfa anche le condizioni di BUY2: deve quindi avere priorita'.
        result = G.calc_segnale_array(
            close=[110.0, 110.0],
            kama=[100.0, 100.0],
            er_arr=[0.80, 0.20],
            baff_arr=[4, 2],
            ao_imp_arr=[False, False],
            sar_bull_arr=[True, True],
            cross_arr=[10, 10],
            mm_arr=[True, False],
            rsi_arr=[50, 50],
        )
        self.assertEqual(result, ["BUY3", "BUY2"])

    def test_psar_is_causal_from_first_bar(self):
        from az_engine import parabolic_sar

        idx = pd.bdate_range("2024-01-02", periods=8)
        high = pd.Series([101.0, 103.0, 104.0, 102.0, 105.0, 107.0, 106.0, 108.0], index=idx)
        low = pd.Series([99.0, 98.0, 100.0, 97.0, 101.0, 102.0, 100.0, 103.0], index=idx)
        close_a = pd.Series([100.0, 102.0, 101.0, 98.0, 103.0, 106.0, 102.0, 107.0], index=idx)
        close_b = pd.Series([100.0, 95.0, 103.0, 99.0, 100.0, 104.0, 105.0, 106.0], index=idx)

        sar_a, trend_a, flip_a = parabolic_sar(high, low, close_a)
        sar_b, trend_b, flip_b = parabolic_sar(high, low, close_b)
        np.testing.assert_allclose(sar_a.to_numpy(), sar_b.to_numpy())
        np.testing.assert_array_equal(trend_a.to_numpy(), trend_b.to_numpy())
        np.testing.assert_array_equal(flip_a.to_numpy(), flip_b.to_numpy())

        cut = 5
        sar_prefix, trend_prefix, flip_prefix = parabolic_sar(
            high.iloc[:cut], low.iloc[:cut], close_a.iloc[:cut]
        )
        np.testing.assert_allclose(sar_prefix.to_numpy(), sar_a.iloc[:cut].to_numpy())
        np.testing.assert_array_equal(trend_prefix.to_numpy(), trend_a.iloc[:cut].to_numpy())
        np.testing.assert_array_equal(flip_prefix.to_numpy(), flip_a.iloc[:cut].to_numpy())

    def test_kama_cloud_is_causal_and_has_valid_values(self):
        full = S.kama_cloud_series(self.df)
        cut = 800
        prefix = S.kama_cloud_series(self.df.iloc[:cut])
        for a, b in zip(full, prefix):
            np.testing.assert_allclose(a[:cut], b, equal_nan=True)
        self.assertTrue(np.isfinite(full[0]).any())
        self.assertTrue(np.isfinite(full[1]).any())
        events, _ = S.calcola(self.df)
        self.assertTrue(any(e[1] == "kc" for e in events) or
                        any(e[1] == "k5c" for e in events))

    def test_all_fourteen_systems_are_registered(self):
        ids = [s["id"] for s in S.SYSTEMS]
        self.assertEqual(len(ids), 14)
        self.assertEqual(len(set(ids)), 14)


if __name__ == "__main__":
    unittest.main(verbosity=2)
