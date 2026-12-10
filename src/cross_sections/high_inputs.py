from portfolios import *
def traditional():
    dest=CACHE/'high';dest.mkdir(exist_ok=True)
    if (dest/'DS25.bin').exists():return
    sets={k:[] for k in ['Quintile','Decile','DS6','DS25']}
    for date,rf in zip(DATES,RF):
        raw=np.load(CACHE/'stocks'/f'{date}.npy')
        row={k:[] for k in sets}
        for j in range(10):
            a=raw[np.isfinite(raw[:,1+j])]
            for label,num in [('Quintile',5),('Decile',10)]:
                row[label].extend(groups(a,ntile(a[:,1+j],num),num,rf)[:,0])
            if j:
                for label,s,f in [('DS6',2,3),('DS25',5,5)]:
                    bins=f*ntile(a[:,1],s)+ntile(a[:,j+1],f)
                    row[label].extend(groups(a,bins,s*f,rf)[:,0])
        for k in sets:sets[k].append(row[k])
    for k in sets:np.array(sets[k]).T.copy().tofile(dest/f'{k}.bin')
def combined():
    dest=CACHE/'high'
    for name in ['tree','vtree']:
        for k in [10,40]:
            data=[];meta=[]
            for i in range(1,37):
                d=CACHE/f'g{i:02}';w=pd.read_csv(d/f'{name}_weights.csv');idx=w[w.k.eq(k)].idx.to_numpy()-1
                x=np.fromfile(d/'tree.bin').reshape(-1,636)[idx]
                data.extend(x);meta.extend((i,int(j+1),paths.node.iloc[j],paths.depth.iloc[j]) for j in idx)
            label=f'{name}{k}'
            np.array(data).tofile(dest/f'{label}.bin')
            pd.DataFrame(meta,columns=['group','idx','node','depth']).to_csv(dest/f'{label}_sources.csv',index=False)
if __name__=='__main__':
    traditional()
    if 'combine' in sys.argv:combined()
