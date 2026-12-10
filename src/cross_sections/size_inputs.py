"""Pre-test size ranks for Table III.A and source-universe capitalization for Table III.B."""
from panel import *
def prepare():
    d=CACHE/'size_filter';d.mkdir(exist_ok=True)
    for label in ('tree','ts32','ts64'):
        size=np.load(CACHE/'g16'/f'{label}_composition.npz')['size']
        np.savetxt(d/f'{label}_keep.txt',np.flatnonzero(size>.4)+1,fmt='%d')
    rows=[]
    with ZipFile(ARCHIVE) as z:
        with z.open('characteristics/LME.csv') as f:
            reader=csv.reader(io.TextIOWrapper(f));next(reader)
            for row in reader:
                date=int(row[0][:6])
                if date>=196401:
                    v=np.fromiter((float(x) for x in row[1:] if x!='NA'),float)
                    rows.append([date,v.sum(),len(v)])
    assert [r[0] for r in rows]==DATES
    pd.DataFrame(rows,columns=['date','market_cap','securities']).to_csv(d/'market.csv',index=False)
if __name__=='__main__':prepare()
