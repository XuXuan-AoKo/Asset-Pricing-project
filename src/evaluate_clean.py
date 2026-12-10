"""Evaluate the frozen Table I portfolios after all validation decisions are on disk."""
from zipfile import ZipFile

import numpy as np
import pandas as pd

from replay_table1 import DATES, ROOT, regression

CLEAN = ROOT/"data/cache/reference"


def evaluate():
    kinds = ["tree","ts32","ts64"]
    weights = pd.concat([pd.read_csv(CLEAN/f"{kind}_weights.csv") for kind in kinds])
    assert weights.groupby(["kind","k","window"]).ngroups == 8
    with ZipFile(ROOT/"original/demo/Data.zip") as z:
        factors = pd.read_csv(z.open("factor/tradable_factors.csv")).set_index("Date")
    np.testing.assert_array_equal(factors.index,DATES)
    base = {"FF3":["Mkt-RF","LME","BEME"], "FF5":["Mkt-RF","LME","BEME","OP","Investment"],
            "XSF":["Mkt-RF","LME","OP","Investment"], "FF11":list(factors.columns[:11])}
    legacy = dict(base, FF5=["Mkt-RF","LME","BEME","Investment","r12_2"],
                  XSF=["Mkt-RF","LME","Investment","r12_2"])
    rows, series = [], []
    for kind in kinds:
        ports = pd.read_csv(CLEAN/f"{kind}.csv")
        assert len(ports) == len(DATES) and np.isfinite(ports.to_numpy()).all()
        if kind == "tree":
            paths = []
            feature_names = {"1":"LME","2":"OP","3":"Investment"}
            for column in ports:
                order, branch = column.removeprefix("X").split(".")
                directions = branch[1:]
                fields = [feature_names[ch] for ch in order[:len(directions)]]
                sides = ["low" if ch=="1" else "high" for ch in directions]
                steps = [f"{field} {side}" for field,side in zip(fields,sides)]
                paths.append((column,order,branch,len(directions),"/".join(fields),
                              "/".join(sides)," then ".join(steps) if steps else "Market root"))
            pd.DataFrame(paths,columns=["node","tree_order","branch_code","depth","split_variables",
                                        "split_directions","conditional_path"]).to_csv(CLEAN/"tree_paths.csv",index=False)
            public = pd.read_csv(ROOT/"original/panels/LME_OP_Investment_ports_10.csv").set_index("Date")
            np.testing.assert_array_equal(public.index, DATES)
            rebuilt = ports[["X"+col for col in public]].to_numpy()
            np.testing.assert_allclose(rebuilt, public.to_numpy(), atol=1e-12, rtol=0)
        for (k,window), sol in weights.loc[weights.kind.eq(kind)].groupby(["k","window"]):
            assert len(sol) == k and sol.node.is_unique and sol.weight.ne(0).all()
            R = ports.loc[360:,sol.node].to_numpy()
            r = R @ sol.weight.to_numpy()
            series.extend(zip(DATES[360:],[kind]*len(r),[k]*len(r),[window]*len(r),r))
            for label, fmap in [("by_name",base),("R_column_positions",legacy)]:
                metrics = [("sr_monthly","",r.mean()/r.std(ddof=1))]
                for name,cols in fmap.items():
                    regression(metrics,R,r,factors.loc[199401:,cols],name)
                rows.extend(("AP Trees" if kind=="tree" else "TS",k,window,label,*m) for m in metrics)
    data = pd.DataFrame(rows,columns=["method","n_assets","window","factor_spec","metric","factor_model","value"])
    data.to_csv(CLEAN/"metrics.csv",index=False)
    pd.DataFrame(series,columns=["date","kind","k","window","sdf_portfolio_excess"]).to_csv(CLEAN/"test_returns.csv",index=False)
    prior = pd.read_csv(ROOT/"data/cache/archive_replay_comparison.csv",keep_default_na=False)
    keys = ["method","n_assets","metric","factor_model"]
    prior = prior.rename(columns={"replication_value":"published_nodes_value"}).drop(columns=["absolute_error","relative_error_pct"])
    for window,col in [("train240","replication_value"),("refit360","author_refit_value")]:
        sub = data[data.window.eq(window) & data.factor_spec.eq("by_name")][keys+["value"]].rename(columns={"value":col})
        prior = prior.merge(sub,on=keys,how="left",validate="one_to_one")
    target = pd.to_numeric(prior.paper_value)
    prior["absolute_error"] = (prior.replication_value-target).abs()
    prior["relative_error_pct"] = 100 * prior.absolute_error/target.abs().replace(0,np.nan)
    prior["author_refit_absolute_error"] = (prior.author_refit_value-target).abs()
    prior["author_refit_relative_error_pct"] = 100 * prior.author_refit_absolute_error/target.abs().replace(0,np.nan)
    prior["status"] = np.where(target.notna(),"computed_clean_train240","not_applicable")
    front = keys + ["unit","paper_value","replication_value","absolute_error","relative_error_pct",
                    "author_refit_value","author_refit_absolute_error","author_refit_relative_error_pct",
                    "published_nodes_value","archive_value","archive_absolute_error","archive_relative_error_pct","status"]
    prior[front].to_csv(ROOT/"results/tables/TableI.csv",index=False)


if __name__ == "__main__":
    evaluate()
