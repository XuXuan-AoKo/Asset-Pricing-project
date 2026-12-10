"""Rebuild only the published ten paths at four calendar boundaries from the author panel."""
import csv
import io
import json
from zipfile import ZipFile

import numpy as np
import pandas as pd

from audit_inputs import ntile
from replay_table1 import ROOT, DATES

FIELDS = ("RET", "LME", "OP", "Investment")
MONTHS = (196401, 198401, 199401, 201612)


def main():
    frames = {k: {} for k in MONTHS}
    shapes = {}
    with ZipFile(ROOT/"original/panels/AP_Tree_Portfolios.zip") as z:
        for key in FIELDS:
            with io.TextIOWrapper(z.open(f"characteristics/{key}.csv")) as f:
                reader = csv.reader(f)
                ids = [label.split(".")[1] for label in next(reader)[1:]]
                assert len(ids) == len(set(ids))
                months = []
                for row in reader:
                    month = int(row[0][:6])
                    months.append(month)
                    if month in frames:
                        assert len(row) == 1 + len(ids)
                        values = [np.nan if x == "NA" else float(x) for x in row[1:]]
                        frames[month][key] = pd.Series(values, index=ids)
                expected = pd.period_range("1963-01","2016-12",freq="M").strftime("%Y%m").astype(int)
                np.testing.assert_array_equal(months, expected)
                shapes[key] = [len(months),len(ids)]
    with ZipFile(ROOT/"original/demo/Data.zip") as z:
        factors = pd.read_csv(z.open("factor/tradable_factors.csv")).set_index("Date")
    public = pd.read_csv(ROOT/"original/panels/LME_OP_Investment_ports_10.csv").set_index("Date")
    np.testing.assert_array_equal(public.index, DATES)
    rows = []
    for month, fields in frames.items():
        # R intersect starts from the return columns, preserving their tie order.
        stocks = pd.DataFrame(fields).reindex(fields["RET"].index).dropna()
        for label in public.columns:
            variables, directions = label.split(".")
            members = stocks
            for var, direction in zip(variables, directions[1:]):
                field = FIELDS[int(var)]
                members = members[ntile(members[field].to_numpy(), 2) == int(direction)]
            gross = np.average(members.RET, weights=members.LME)
            rf = factors.loc[month,"rf"]
            published = public.loc[month,label]
            rows.append((month,label,len(members),gross,rf,published,gross-rf-published))
    out = ROOT/"data/cache"
    pd.DataFrame(rows, columns=["month","path","n_stocks","total_return","rf_decimal",
                               "published_value","excess_minus_published"]).to_csv(out/"public_node_checks.csv",index=False)
    (out/"public_panel_shapes.json").write_text(json.dumps(shapes,indent=2)+"\n")


if __name__ == "__main__":
    main()
