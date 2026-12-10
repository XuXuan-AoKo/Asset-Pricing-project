"""Build a dated, compact stock panel once for all remaining experiments."""
from contextlib import ExitStack
from pathlib import Path
from zipfile import ZipFile
import csv, io, itertools
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT/'data/cache/cross_sections'
CLEAN = ROOT/'data/cache/reference'
FIG = ROOT/'results/figures'
TAB = ROOT/'results/tables'
FEATURES = ['LME','BEME','r12_2','OP','Investment','ST_Rev','LT_Rev','AC','IdioVol','LTurnover']
PAIRS = list(itertools.combinations(range(1,10),2))
DESIGN = pd.read_csv(ROOT/"experiments/design.csv").iloc[0]
DATES = pd.period_range(DESIGN.first_month, DESIGN.last_month, freq="M").strftime("%Y%m").astype(int).tolist()
ARCHIVE = ROOT/'original/panels/AP_Tree_Portfolios.zip'
def pair_name(pair):
    return '_'.join(FEATURES[i] for i in (0,*pair))
def prepare():
    dest = CACHE/'stocks'
    dest.mkdir(exist_ok=True)
    if all((dest/f'{date}.npy').exists() for date in [y*100+m for y in range(1963,2017) for m in range(1,13)]): return
    with ZipFile(ARCHIVE) as z, ExitStack() as s:
        names = ['RET', *FEATURES]
        readers = [csv.reader(s.enter_context(io.TextIOWrapper(z.open(f'characteristics/{name}.csv')))) for name in names]
        cols = [[k.rsplit('.',1)[1] for k in next(r)[1:]] for r in readers]
        assert all(len(set(c)) == len(c) for c in cols)
        mapping = [pd.Index(cols[0]).get_indexer(c) for c in cols]
        for rows in zip(*readers,strict=True):
            date = int(rows[0][0][:6])
            assert all(int(row[0][:6])==date for row in rows)
            fn = dest/f'{date}.npy'
            if fn.exists(): continue
            a = np.full((len(cols[0]),12),np.nan)
            for j,(row,ix) in enumerate(zip(rows,mapping)):
                raw = np.asarray([float(v) if v!='NA' else np.nan for v in row[1:]])
                if j==1:
                    rank=pd.Series(raw).rank()
                    a[ix[ix>=0],11]=((rank-1)/(rank.count()-1)).to_numpy()[ix>=0]
                if j>=2:
                    rank=pd.Series(raw).rank()
                    raw=((rank-1)/(rank.count()-1)).to_numpy()
                a[ix[ix>=0],j]=raw[ix>=0]
            x = np.ascontiguousarray(a[np.isfinite(a[:,0]) & np.isfinite(a[:,1])])
            tmp=fn.with_suffix('.tmp.npy')
            np.save(tmp,x); tmp.replace(fn)
            if date%100==12: print(date,len(x),flush=True)
if __name__=='__main__': prepare()
