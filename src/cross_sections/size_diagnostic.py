"""Isolate the effect of the reference universe used to rank size in Table III.A."""
import sys
from common import CACHE,TAB,DATES,np,pd,ports,metrics
from portfolios import SO,ntile,groups,order

OUT=CACHE/'size_filter_within'
def prepare():
    OUT.mkdir(exist_ok=True)
    samples={'tree':[],'ts32':[],'ts64':[]}
    for date in DATES[:360]:
        raw=np.load(CACHE/'stocks'/f'{date}.npy')
        a=raw[:,[0,1,4,5,11]]
        a=np.ascontiguousarray(a[np.isfinite(a).all(axis=1)])
        a[:,4]=(pd.Series(a[:,1]).rank().to_numpy()-1)/(len(a)-1)
        stats=np.empty((1507,3))
        assert SO.nodes(a,len(a),stats)==1507
        rank=np.empty(1507);rank[order]=stats[:,1];samples['tree'].append(rank)
        tail=4*ntile(a[:,2],4)+ntile(a[:,3],4)
        for k in (2,4):
            samples[f'ts{k*16}'].append(groups(a,16*ntile(a[:,1],k)+tail,16*k,0.)[:,1])
    for kind,v in samples.items():
        idx=np.flatnonzero(np.nanmean(v,axis=0)>.4)+1
        np.savetxt(OUT/f'{kind}_keep.txt',idx,fmt='%d')
def evaluate():
    rows=[]
    for kind in ['tree','ts32','ts64']:
        x=ports(CACHE/'g16',kind)
        for k,w in pd.read_csv(OUT/f'{kind}_weights.csv').groupby('k'):
            z=x[360:,w.idx.to_numpy()-1]
            rows.append(dict(model=f'AP{k}' if kind=='tree' else kind.upper(),
                             candidate_count=len(np.loadtxt(OUT/f'{kind}_keep.txt')),selected=k,
                             **metrics(z@w.weight,z,(3,4))))
    base=pd.read_csv(TAB/'TableIII.csv').query("panel=='A'")[['model','sr','sr_paper','alpha_FF5','t_FF5']]
    pd.DataFrame(rows).merge(base,on='model',suffixes=('_within','_market')).to_csv(TAB/'TableIII_size_rank_diagnostic.csv',index=False)
if __name__=='__main__':
    if 'evaluate' in sys.argv:evaluate()
    else:prepare()
