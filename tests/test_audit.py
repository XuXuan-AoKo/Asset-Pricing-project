"""Small integrity and numerical regressions using the actual author data."""
from pathlib import Path
import sys
import unittest
from zipfile import ZipFile

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"src"))
from replay_table1 import DATES, node_path


class AuditChecks(unittest.TestCase):
    def test_public_archive_and_sample(self):
        name = "LME_OP_Investment_ports_10.csv"
        with ZipFile(ROOT/"original/panels/AP_Tree_Portfolios.zip") as z:
            self.assertEqual(z.read("AP-Tree 3 characteristics/"+name), (ROOT/"original/panels"/name).read_bytes())
        data = pd.read_csv(ROOT/"original/panels"/name)
        np.testing.assert_array_equal(data.Date, DATES)
        self.assertEqual(len(set(map(node_path, data.columns[1:]))), 10)

    def test_real_nodes(self):
        checks = pd.read_csv(ROOT/"data/cache/public_node_checks.csv", dtype={"path": str})
        self.assertEqual(len(checks), 40)
        self.assertEqual(len(checks.drop_duplicates(["month","path"])), 40)
        np.testing.assert_allclose(checks.total_return-checks.rf_decimal, checks.published_value, atol=1e-12, rtol=0)

    def test_archive_scores(self):
        scores = pd.read_csv(ROOT/"data/cache/archive_selection.csv")
        self.assertEqual(len(scores), 8)
        np.testing.assert_allclose(scores.recomputed_test_sr, scores.stored_test_sr, atol=1e-12)
        cv = scores[scores.weight_source.eq("cv_3")]
        np.testing.assert_allclose(cv.recomputed_cv3_valid_sr, cv.selection_valid_sr, atol=1e-12)

    def test_table_provenance(self):
        table = pd.read_csv(ROOT/"data/cache/archive_replay_comparison.csv")
        self.assertEqual(len(table), 52)
        self.assertEqual(table.archive_value.count(), 51)
        partial = table[table.replication_value.notna()]
        self.assertEqual(set(partial.metric), {"xs_r2_adj"})
        self.assertEqual(set(partial.factor_model), {"FF3","FF5","XSF"})
        self.assertTrue((partial.n_assets == 10).all())
        self.assertTrue(table.loc[table.status.eq("not_applicable"),"archive_value"].isna().all())


if __name__ == "__main__":
    unittest.main()
