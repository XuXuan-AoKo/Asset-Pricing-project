"""Adapt dated author-wide panels to the R portfolio-creation input schema."""
import csv
from contextlib import ExitStack
import io
from zipfile import ZipFile

import numpy as np
import pandas as pd

from replay_table1 import ROOT, XS

FEATURES = ["LME", "OP", "Investment"]
NAMES = ["RET", *FEATURES]


def prepare():
    destination = ROOT/"data/cache/reference/annual"/XS
    destination.mkdir(parents=True, exist_ok=True)
    with ZipFile(ROOT/"original/panels/AP_Tree_Portfolios.zip") as z, ExitStack() as stack:
        readers, ids = {}, {}
        for name in NAMES:
            stream = stack.enter_context(io.TextIOWrapper(z.open(f"characteristics/{name}.csv")))
            readers[name] = csv.reader(stream)
            ids[name] = [s.split(".")[1] for s in next(readers[name])[1:]]
            assert len(set(ids[name])) == len(ids[name])
        for year in range(1963, 2017):
            observations = []
            for month in range(1,13):
                data = {}
                for name in NAMES:
                    row = next(readers[name])
                    assert int(row[0][:6]) == year*100+month and len(row) == len(ids[name])+1
                    if year >= 1964:
                        data[name] = pd.Series(np.array([np.nan if v=="NA" else float(v) for v in row[1:]]), index=ids[name])
                if year < 1964:
                    continue
                frame = pd.DataFrame(data).reindex(ids["RET"]).dropna()
                frame["size"] = frame["LME"]
                for name in FEATURES:
                    # Step1 ranks before intersecting the three valid-characteristic sets.
                    ranks = (data[name].rank(method="average") - 1) / (data[name].count() - 1)
                    frame[name] = ranks.reindex(frame.index)
                frame.index.name = "permno"
                frame = frame.reset_index().rename(columns={"RET":"ret"})
                observations.append(frame.assign(yy=year, mm=month, date=int(row[0])))
            if observations:
                file = destination/f"y{year}.csv"
                tmp = file.with_suffix(".tmp")
                cols = ["yy","mm","date","permno","ret",*FEATURES,"size"]
                pd.concat(observations, ignore_index=True).to_csv(tmp, columns=cols, index=False)
                tmp.replace(file)
        assert all(next(reader,None) is None for reader in readers.values())


if __name__ == "__main__":
    prepare()
