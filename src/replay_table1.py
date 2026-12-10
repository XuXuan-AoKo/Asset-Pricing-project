"""Replay saved R fits in Data.zip. No tree construction or model fitting."""
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
XS = "LME_OP_Investment"
DESIGN = pd.read_csv(ROOT/"experiments/design.csv").iloc[0]
PERIOD = pd.period_range(DESIGN.first_month, DESIGN.last_month, freq="M")
DATES = PERIOD.strftime("%Y%m").astype(int).to_numpy()
CASES = [
    ("AP Trees", 10, "TreeGridSearch", "tree_portfolio_quantile", "level_all_excess_combined_filtered.csv"),
    ("AP Trees", 40, "TreeGridSearch", "tree_portfolio_quantile", "level_all_excess_combined_filtered.csv"),
    ("TS", 32, "TSGridSearch", "ts_portfolio", "excess_ports.csv"),
    ("TS", 64, "TS64GridSearch", "ts64_portfolio", "excess_ports.csv"),
]


def node_path(column):
    seq, branch = column.removeprefix("X").split(".")
    return seq[:len(branch)-1] + "." + branch


def choose(archive, group, count):
    """Read only validation scores and cardinalities from 247 pretest paths."""
    scores = []
    for j in range(1, 14):
        for i in range(1, 20):
            name = f"{group}/{XS}/results_cv_3_l0_{i}_l2_{j}.csv"
            path = pd.read_csv(archive.open(name), usecols=["portsN", "valid_SR"])
            hits = path[path.portsN == count]
            if hits.empty or not np.isfinite(hits.valid_SR.iloc[0]):
                raise ValueError(f"No valid first solution for K={count} in {name}")
            scores.append((float(hits.valid_SR.iloc[0]), i, j))
    best = max(s[0] for s in scores)
    ties = [(i, j) for score, i, j in scores if score == best]
    return best, ties


def adjusted_fit(returns, alphas, design_rank):
    n = returns.shape[1]
    if n <= design_rank:
        return np.nan
    means = returns.mean(axis=0)
    return 100 * (1 - n / (n-design_rank) * (alphas @ alphas) / (means @ means))


def regression(rows, returns, sdf, x, name):
    """Classical OLS (intercept included), adjusted uncentered cross-sectional fit."""
    design = np.column_stack((np.ones(len(x)), x))
    response = np.column_stack((sdf / sdf.mean(), returns))
    beta, _, rank, _ = np.linalg.lstsq(design, response, rcond=None)
    if rank != design.shape[1]:
        raise ValueError(f"Rank-deficient factor matrix: {name}")
    errors = response[:, 0] - design @ beta[:, 0]
    variance = errors @ errors / (len(x) - rank)
    intercept_se = np.sqrt(variance * np.linalg.inv(design.T @ design)[0, 0])
    rows.extend([("alpha", name, beta[0, 0]), ("t_alpha", name, beta[0, 0] / intercept_se)])
    n = returns.shape[1]
    if n > rank:
        rows.append(("xs_r2_adj", name, adjusted_fit(returns, beta[0, 1:], rank)))


def replay():
    diagnostics, metrics, supports = [], [], []
    with ZipFile(ROOT / "original/demo/Data.zip") as archive:
        # Freeze all choices before loading returns, factors or the published benchmarks.
        frozen = [(case, *choose(archive, case[2], case[1])) for case in CASES]
        factors = pd.read_csv(archive.open("factor/tradable_factors.csv"))
        np.testing.assert_array_equal(factors.Date, DATES)
        models = {
            "FF3": ["Mkt-RF", "LME", "BEME"],
            "FF5": ["Mkt-RF", "LME", "BEME", "OP", "Investment"],
            "XSF": ["Mkt-RF", "LME", "OP", "Investment"],
            "FF11": list(factors.columns[1:12]),
        }
        source_models = dict(models, FF5=list(factors.columns[[1, 2, 3, 5, 6]]),
                             XSF=list(factors.columns[[1, 2, 5, 6]]))
        for (method, n, group, folder, member), valid_sr, ties in frozen:
            i, j = ties[0]
            ports = pd.read_csv(archive.open(f"{folder}/{XS}/{member}"))
            labels = list(ports.columns)
            if method == "AP Trees":
                ports.columns = [node_path(s) for s in labels]
            assert len(ports) == 636 and ports.columns.is_unique
            assert np.isfinite(ports.to_numpy()).all()
            for tag in ("cv_3", "full"):
                source = f"{group}/{XS}/results_{tag}_l0_{i}_l2_{j}.csv"
                path = pd.read_csv(archive.open(source))
                sol = path[path.portsN == n].iloc[0]
                weight_names = path.columns[path.columns.get_loc("portsN")+1:]
                np.testing.assert_array_equal(weight_names, ports.columns)
                weights = sol[weight_names].to_numpy(dtype=float)
                idx = np.flatnonzero(weights)
                assert len(idx) == n and np.isfinite(weights).all()
                for h in idx:
                    supports.append((method, n, tag, source, labels[h], weight_names[h], weights[h]))
                selected = ports.iloc[:, idx].to_numpy()
                r = selected @ weights[idx]
                test = r[360:]
                sr = test.mean() / test.std(ddof=1)
                validation = r[240:360]
                diagnostics.append((method, n, tag, i, j, valid_sr, ties, source, sr, sol.test_SR,
                                    validation.mean()/validation.std(ddof=1) if tag == "cv_3" else np.nan))
                for spec, factor_map in [("by_name", models), ("R_column_positions", source_models)]:
                    rows = [("sr_monthly", "", sr)]
                    for name, cols in factor_map.items():
                        regression(rows, selected[360:], test, factors.loc[360:, cols], name)
                    metrics.extend((method, n, tag, spec, *row) for row in rows)
        # Standalone publication file contains dated, selected nodes but no SDF weights.
        public = pd.read_csv(ROOT/"original/panels/LME_OP_Investment_ports_10.csv")
        np.testing.assert_array_equal(public.Date, factors.Date)
        returns = public.loc[360:].drop(columns="Date").to_numpy()
        assert returns.shape == (276, 10) and np.isfinite(returns).all()
        public_fits = {}
        for name, cols in models.items():
            x = np.column_stack((np.ones(len(returns)), factors.loc[360:,cols]))
            coef, _, rank, _ = np.linalg.lstsq(x, returns, rcond=None)
            assert rank == x.shape[1]
            public_fits[name] = adjusted_fit(returns, coef[0], rank)
    out = ROOT / "data/cache"
    pd.DataFrame(diagnostics, columns=["method","n_assets","weight_source","l0_index","l2_index",
        "selection_valid_sr","tied_indices","source_file","recomputed_test_sr","stored_test_sr",
        "recomputed_cv3_valid_sr"]).to_csv(out/"archive_selection.csv",index=False)
    pd.DataFrame(supports,columns=["method","n_assets","weight_source","source_file","return_column",
        "weight_column","weight"]).to_csv(out/"archive_weights.csv",index=False)
    measures = pd.DataFrame(metrics, columns=["method","n_assets","weight_source","factor_spec",
                                               "metric","factor_model","archive_value"])
    measures.to_csv(out/"archive_metrics.csv", index=False)
    return measures, public_fits


def comparison(measures, public_fits):
    published = pd.read_csv(ROOT/"paper/table1_published.csv", keep_default_na=False)
    published["paper_value"] = pd.to_numeric(published.paper_value)
    use = measures.query("weight_source == 'full' and factor_spec == 'by_name'")
    keys = ["method", "n_assets", "metric", "factor_model"]
    table = published.merge(use[keys + ["archive_value"]], on=keys, how="left", validate="one_to_one")
    table["replication_value"] = np.nan
    table["status"] = np.where(table.paper_value.isna(), "not_applicable", "pending_clean_fit")
    public_rows = (table.method == "AP Trees") & (table.n_assets == 10) & (table.metric == "xs_r2_adj") & table.paper_value.notna()
    table.loc[public_rows, "replication_value"] = table.loc[public_rows, "factor_model"].map(public_fits)
    table.loc[public_rows, "status"] = "published_nodes_evaluation_only"
    table["absolute_error"] = (table.replication_value - table.paper_value).abs()
    table["relative_error_pct"] = 100 * table.absolute_error / table.paper_value.abs().replace(0, np.nan)
    table["archive_absolute_error"] = (table.archive_value - table.paper_value).abs()
    table["archive_relative_error_pct"] = 100 * table.archive_absolute_error / table.paper_value.abs().replace(0, np.nan)
    table.to_csv(ROOT/"data/cache/archive_replay_comparison.csv", index=False)



if __name__ == "__main__":
    comparison(*replay())
