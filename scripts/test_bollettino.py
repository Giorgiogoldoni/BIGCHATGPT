import unittest
from bollettino import AREA_CONFIG, area_view


class BollettinoTests(unittest.TestCase):
    def test_area_weights_sum_to_equity_budget(self):
        self.assertEqual(sum(v for k, v in AREA_CONFIG.items() if k != "Global"), 60)

    def test_candidate_area_requires_geografia_chatgpt_decision(self):
        rows = [{
            "ticker": "TEST.MI", "name": "Test ETF",
            "decision": "CANDIDATO ACQUISTO",
            "eligible_trend": True, "above_sma200": True,
            "absolute_momentum_positive": True,
            "momentum_3m": 5.0, "momentum_12m": 10.0,
            "composite_momentum": 7.0,
            "modified_sharpe_candidate": 12.0,
        }]
        result = area_view("Test", 10, rows)
        self.assertEqual(result["stance"], "CANDIDATI POSITIVI")
        self.assertEqual(result["buy_candidates"][0]["ticker"], "TEST.MI")

    def test_negative_majority_takes_priority_without_candidate(self):
        rows = [
            {"ticker": "A", "decision": "EVITARE PER ORA", "eligible_trend": False,
             "above_sma200": False, "absolute_momentum_positive": False},
            {"ticker": "B", "decision": "EVITARE PER ORA", "eligible_trend": False,
             "above_sma200": False, "absolute_momentum_positive": False},
            {"ticker": "C", "decision": "ATTENDERE CONFERMA", "eligible_trend": False,
             "above_sma200": True, "absolute_momentum_positive": True},
        ]
        result = area_view("Test", 10, rows)
        self.assertEqual(result["stance"], "PRUDENZA")

    def test_mixed_area_is_not_promoted_to_buy(self):
        rows = [{
            "ticker": "TEST.MI", "decision": "MANTENERE / NON INSEGUIRE",
            "eligible_trend": True, "above_sma200": True,
            "absolute_momentum_positive": True, "momentum_3m": -1.0,
        }]
        result = area_view("Test", 10, rows)
        self.assertEqual(result["stance"], "MISTA")
        self.assertEqual(result["buy_candidates"], [])


if __name__ == "__main__":
    unittest.main()
