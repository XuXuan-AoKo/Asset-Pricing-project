from pathlib import Path
import unittest

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT/"data/cache/reference"


@unittest.skipUnless((CLEAN/"metrics.csv").is_file(), "Requires the completed clean fit")
class CleanResults(unittest.TestCase):
    def test_grid_selection_and_weight_counts(self):
        for kind, counts in [("tree",[10,40]),("ts32",[32]),("ts64",[64])]:
            scores = pd.read_csv(CLEAN/f"{kind}_validation.csv")
            weights = pd.read_csv(CLEAN/f"{kind}_weights.csv")
            for k in counts:
                grid = scores[scores.k == k]
                self.assertEqual(len(grid.drop_duplicates(["lambda0","lambda2"])), 247)
                selected = grid.loc[grid.validation_sr.idxmax()]
                for tag in ["train240","refit360"]:
                    w = weights[(weights.k==k) & (weights.window==tag)]
                    self.assertEqual(len(w),k)
                    self.assertTrue(w.node.is_unique)
                    self.assertTrue(w.weight.ne(0).all())
                    np.testing.assert_allclose(w.lambda0,selected.lambda0)
                    np.testing.assert_allclose(w.lambda2,selected.lambda2,atol=0)
                    np.testing.assert_allclose(abs(w.weight.sum()),1,atol=1e-10)

    def test_reports_use_all_test_months(self):
        s = pd.read_csv(CLEAN/"test_returns.csv")
        t = pd.read_csv(ROOT/"results/tables/TableI.csv")
        self.assertEqual(t.replication_value.count(),51)
        self.assertEqual(t.author_refit_value.count(),51)
        for (kind,k,tag),g in s.groupby(["kind","k","window"]):
            dates = pd.period_range("1994-01","2016-12",freq="M").strftime("%Y%m").astype(int)
            np.testing.assert_array_equal(g.date,dates)
            col = "replication_value" if tag=="train240" else "author_refit_value"
            r = g.sdf_portfolio_excess
            expected = t[(t.metric=="sr_monthly") & (t.n_assets==k)][col].item()
            self.assertAlmostEqual(r.mean()/r.std(ddof=1),expected,places=12)
