"""Validate annual inputs and count empty triple-sort cells before return evaluation."""
import pandas as pd

from audit_inputs import ntile
from replay_table1 import DATES, ROOT, XS


def main():
    base = ROOT/"data/cache/reference"
    rows = []
    for year in range(1964,2017):
        frame = pd.read_csv(base/"annual"/XS/f"y{year}.csv")
        assert frame.notna().all().all() and frame.yy.eq(year).all()
        assert not frame.duplicated(["date","permno"]).any()
        assert (frame["size"]>0).all()
        assert (frame[["LME","OP","Investment"]].min()>=0).all()
        assert (frame[["LME","OP","Investment"]].max()<=1).all()
        for month, stocks in frame.groupby("mm"):
            date = year*100+month
            assert (stocks.date//100 == date).all()
            op = ntile(stocks.OP.to_numpy(),4)
            inv = ntile(stocks.Investment.to_numpy(),4)
            missing = []
            for q in (2,4):
                size = ntile(stocks.LME.to_numpy(),q)
                ids = (size-1)*16 + 4*(op-1) + inv
                missing.append(16*q-len(set(ids)))
            rows.append((date,len(stocks),stocks.ret.min(),stocks.ret.max(),*missing))
    checks = pd.DataFrame(rows,columns=["month","n_stocks","min_ret","max_ret","empty_ts32","empty_ts64"])
    assert checks.month.tolist() == DATES.tolist()
    checks.to_csv(base/"monthly_universe.csv",index=False)
    print(checks[["n_stocks","empty_ts32","empty_ts64"]].agg(["sum","min","max"]).to_string())


if __name__ == "__main__":
    main()
