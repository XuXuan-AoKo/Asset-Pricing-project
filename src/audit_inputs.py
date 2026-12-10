"""Read-only provenance checks on the supplied archives, using their actual rows."""
from collections import Counter
from zipfile import ZipFile
import json

import numpy as np
import pandas as pd

from replay_table1 import DATES, ROOT, XS, node_path


def ntile(values, k):
    # dplyr ntile assigns larger buckets first and breaks ties in input order.
    order = np.argsort(values, kind="stable")
    labels = np.empty(len(values), dtype=int)
    for i, group in enumerate(np.array_split(order, k), start=1):
        labels[group] = i
    return labels


def main():
    with ZipFile(ROOT/"original/demo/Data.zip") as z:
        def read(path, **kw):
            with z.open(path) as file:
                return pd.read_csv(file, **kw)

        factors = read("factor/tradable_factors.csv")
        rf = read("factor/rf_factor.csv", header=None).iloc[:, 0] / 100
        np.testing.assert_array_equal(factors.Date, DATES)
        np.testing.assert_allclose(factors.rf, rf, rtol=0, atol=1e-14)
        offsets, nrows, ndups, incomplete, nonpositive = Counter(), 0, 0, 0, 0
        first_date = last_date = None
        date_keys = []
        for year in range(1964, 2017):
            df = read(f"data_chunk_files_quantile/{XS}/y{year}.csv")
            nrows += len(df)
            ndups += df.duplicated(["yy", "mm", "permno"]).sum()
            incomplete += df.isna().any(axis=1).sum()
            nonpositive += (df["size"] <= 0).sum()
            dates = df[["yy", "mm", "date"]].drop_duplicates().sort_values(["yy", "mm"])
            assert len(dates) == 12 and dates.yy.eq(year).all()
            np.testing.assert_array_equal(dates.mm, np.arange(1,13))
            dates_raw = pd.to_datetime(dates.date.astype(str), format="%Y%m%d")
            delta = 12*(dates.yy - dates_raw.dt.year) + dates.mm - dates_raw.dt.month
            offsets.update(delta.tolist())
            date_keys.extend(dates.date)
            if year == 1964:
                first_date = int(dates.date.iloc[0])
                first = df[df.mm == 1].copy()
            last_date = int(dates.date.iloc[-1])
        tree = read(f"tree_portfolio_quantile/{XS}/level_all_excess_combined_filtered.csv")
        unfiltered = read(f"tree_portfolio_quantile/{XS}/level_all_excess_combined.csv", nrows=0)
        raw_tree = read(f"tree_portfolio_quantile/{XS}/1111ret.csv")
        public = pd.read_csv(ROOT/"original/panels/LME_OP_Investment_ports_10.csv")
        np.testing.assert_array_equal(public.Date, DATES)
        tree_ids = {node_path(col): col for col in tree}
        assert len(tree_ids) == tree.shape[1]
        selected_demo = read(f"TreeGridSearch/{XS}/Selected_Ports_10.csv")
        public_cols = public.drop(columns="Date").columns
        matching = tree.loc[:, [tree_ids[node_path(c)] for c in public_cols]]
        overlap = set(map(node_path, public_cols)) & set(map(node_path, selected_demo))
        rate = float(np.average(first.ret, weights=first["size"]))
        np.testing.assert_allclose(rate, raw_tree["1"].iat[0], atol=1e-12)
        np.testing.assert_allclose(raw_tree["1"]-rf, tree["X1111.1"], atol=1e-12)
        lower_half = ntile(first.LME.to_numpy(),2) == 1
        split_ret = np.average(first.ret[lower_half], weights=first["size"][lower_half])
        np.testing.assert_allclose(split_ret, raw_tree["11"].iat[0], atol=1e-12)
        cells = {}
        for n, q, folder in [(32,2,"ts_portfolio"),(64,4,"ts64_portfolio")]:
            groups = [ntile(first[name].to_numpy(),k) for name,k in zip(["LME","OP","Investment"],[q,4,4])]
            ids = 16*(groups[0]-1) + 4*(groups[1]-1) + groups[2]
            reconstructed = [np.average(first.ret[ids==i], weights=first["size"][ids==i])-rf.iat[0]
                             if np.any(ids==i) else 0 for i in range(1,n+1)]
            published = read(f"{folder}/{XS}/excess_ports.csv")
            cells[n] = {"shape":list(published.shape),"first_month_max_abs_delta":float(
                np.max(np.abs(published.iloc[0].to_numpy()-reconstructed))),"empty_first_month":int(n-len(set(ids)))}
        audit = {
            "source":"original/demo/Data.zip","stock_month_rows":nrows,"duplicated_stock_month_keys":int(ndups),
            "incomplete_rows":int(incomplete),"nonpositive_size_rows":int(nonpositive),
            "raw_date_bounds":[first_date,last_date],"distinct_dates":len(set(date_keys)),
            "label_minus_raw_month_counts":dict(offsets),"factor_columns":list(factors),
            "calendar_first_split_boundaries":[int(DATES[i]) for i in (0,239,240,359,360,635)],
            "factor_rf_max_abs_delta":float(np.max(np.abs(factors.rf-rf))),
            "first_month_stocks":len(first),"first_root_vw_total":rate,"first_root_ew_total":float(first.ret.mean()),
            "first_root_excess":float(tree["X1111.1"].iat[0]),"public_root_first":float(public["1111.1"].iat[0]),
            "public_vs_demo_node_max_abs_delta_as_supplied":float(np.max(np.abs(public[public_cols].to_numpy()-matching.to_numpy()))),
            "public_and_demo_selected_ids_in_common":sorted(overlap),"ts_cells":cells,
            "node_columns_before_filter":len(unfiltered.columns),"node_shape_after_filter":list(tree.shape),
            "depth_counts":dict(Counter(len(name.split(".")[1])-1 for name in tree)),
            "filtered_nonfinite":int((~np.isfinite(tree)).sum().sum()),
            "same_grid_files_1_1_and_4_13":{
                fold:z.read(f"TreeGridSearch/{XS}/results_{fold}_l0_1_l2_1.csv")==
                     z.read(f"TreeGridSearch/{XS}/results_{fold}_l0_4_l2_13.csv") for fold in ["cv_3","full"]},
        }
    (ROOT/"data/cache/input_checks.json").write_text(json.dumps(audit,indent=2)+"\n")


if __name__ == "__main__":
    main()
