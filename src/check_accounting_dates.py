"""Count changes in raw accounting levels for stocks observed in consecutive months."""
import csv
import io
from collections import defaultdict
from zipfile import ZipFile

import numpy as np
import pandas as pd

from replay_table1 import ROOT


def main():
    totals = defaultdict(lambda: np.zeros(2, dtype=np.int64))
    with ZipFile(ROOT/"original/panels/AP_Tree_Portfolios.zip") as z:
        for key in ["OP","Investment"]:
            with io.TextIOWrapper(z.open(f"characteristics/{key}.csv")) as f:
                rows = csv.reader(f)
                next(rows)
                prev = None
                for row in rows:
                    date = int(row[0][:6])
                    x = np.array([np.nan if s=="NA" else float(s) for s in row[1:]])
                    if date>=196401:
                        common = np.isfinite(x) & np.isfinite(prev)
                        changed = ~np.isclose(x[common],prev[common],rtol=1e-10,atol=1e-12)
                        totals[key,date%100] += [common.sum(),changed.sum()]
                    prev = x
    result = pd.DataFrame([(key,mo,*counts) for (key,mo),counts in totals.items()],
                          columns=["field","calendar_month","adjacent_observed_pairs","changed_pairs"])
    result.to_csv(ROOT/"data/cache/reference/accounting_updates.csv",index=False)
    print(result.pivot(index="calendar_month",columns="field",values="changed_pairs").to_string())


if __name__ == "__main__":
    main()
