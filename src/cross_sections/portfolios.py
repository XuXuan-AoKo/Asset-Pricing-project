"""Batch construction uses the original paths; the full clean R case and 36 independent author files are validation targets."""
import ctypes
import multiprocessing as mp
import sys
from panel import *
SO = ctypes.CDLL(str(CACHE/'nodes.so'))
ptr=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS')
SO.nodes.argtypes=[ptr,ctypes.c_int,ptr]
paths=pd.read_csv(CLEAN/'tree_paths.csv',dtype={'tree_order':str,'branch_code':str})
lookup={(r.tree_order[:r.depth],r.branch_code[1:]):i for i,r in enumerate(paths.itertuples())}
def visit(f='',s=''):
    yield lookup[f,s]
    for j in '123':
        if len(s)<4 and not(len(s)==3 and len(set(f+j))==1):
            for k in '12': yield from visit(f+j,s+k)
order=np.fromiter(visit(),int); assert len(set(order))==1507
def ntile(values,k):
    idx=np.argsort(values,kind='stable'); n=len(idx)
    labels=np.empty(n,dtype='i')
    labels[idx]=np.repeat(np.arange(k),n//k+(np.arange(k)<n%k))
    return labels
def groups(a,labels,k,rf):
    w=np.bincount(labels,weights=a[:,1],minlength=k)
    num=np.bincount(labels,weights=a[:,0]*a[:,1],minlength=k)
    size=np.bincount(labels,weights=a[:,-1]*a[:,1],minlength=k)
    freq=np.bincount(labels,minlength=k)/len(labels)
    return np.stack([np.divide(num,w,out=np.full(k,rf),where=w>0)-rf,
                     np.divide(size,w,out=np.full(k,np.nan),where=w>0),freq],axis=1)
with ZipFile(ROOT/'original/demo/Data.zip') as z: RF=pd.read_csv(z.open('factor/rf_factor.csv'),header=None).iloc[:,0].to_numpy()/100
def build(idx):
    pair=PAIRS[idx-1] if idx<=36 else (3,4)
    dest=CACHE/f'g{idx:02}'
    dest.mkdir(exist_ok=True)
    if (dest/'checked').exists(): return
    tree=[]; ts32=[]; ts64=[]
    market=pd.read_csv(CACHE/"size_filter/market.csv").set_index("date").market_cap if idx==38 else None
    for date,rf in zip(DATES,RF):
        raw=np.load(CACHE/'stocks'/f'{date}.npy')
        a=raw[:,[0,1,pair[0]+1,pair[1]+1,11]].T.copy().T
        mask=np.isfinite(a).all(axis=1)
        if idx==38: mask &= (a[:,1] > .0001*market.loc[date])
        a=np.ascontiguousarray(a[mask]); assert len(a)>=16; buf=np.empty((1507,3))
        assert SO.nodes(a,len(a),buf)==1507
        row=np.empty_like(buf);row[order]=buf;row[:,0]-=rf
        tree.append(row)
        tail=4*ntile(a[:,2],4)+ntile(a[:,3],4)
        for k,seq in [(2,ts32),(4,ts64)]:
            seq.append(groups(a,16*ntile(a[:,1],k)+tail,k*16,rf))
    arrays=[np.asarray(s) for s in [tree,ts32,ts64]]
    if idx<=36:
        with ZipFile(ARCHIVE) as z:
            pub=pd.read_csv(z.open(f'AP-Tree 3 characteristics/{pair_name(pair)}_ports_10.csv')).set_index('Date')
        assert list(pub.index)==DATES
        indices=paths.node.tolist()
        chosen=[indices.index('X'+c) for c in pub]
        diff=np.max(np.abs(arrays[0][:,chosen,0]-pub.to_numpy()))
        if idx==16:
            for s,lab in zip(arrays,['tree','ts32','ts64']):
                assert np.max(np.abs(s[:,:,0]-pd.read_csv(CLEAN/f'{lab}.csv').to_numpy()))<1e-11
        assert diff < 1e-10, (idx,diff)
    else: diff=np.nan
    for arr,name in zip(arrays,['tree','ts32','ts64']):
        # R reads contiguous blocks of T observations per portfolio.
        binfile = dest/f'{name}.bin'
        if (dest/"verified").exists():
            old=np.fromfile(binfile).reshape(-1,636).T
            assert np.max(abs(old-arr[:,:,0])) < 1e-11,(idx,name,"existing fitted inputs changed")
        arr[:,:,0].T.copy().tofile(binfile)
        np.savez(dest/f'{name}_composition.npz',size=np.nanmean(arr[:360,:,1],axis=0),
                 size_test=np.nanmean(arr[360:,:,1],axis=0),size_all=np.nanmean(arr[:,:,1],axis=0),
                 frac_test=arr[360:,:,2].mean(axis=0),frac_all=arr[:,:,2].mean(axis=0))
    (dest/'verified').write_text(f'{diff:.17g}\n')
    (dest/'checked').write_text(str(diff))
    print(idx,pair_name(pair),diff,flush=True)
if __name__=='__main__':
    jobs = [int(i) for i in sys.argv[1:]] or [16,*[i for i in range(1,37) if i!=16]]
    with mp.Pool(min(8,len(jobs))) as pool: pool.map(build,jobs,chunksize=1)
