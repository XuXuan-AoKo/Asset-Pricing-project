"""Check independently distributed returns and author portfolio identities; no benchmark enters estimation."""
from panel import *
def check():
    (CACHE/"high").mkdir(exist_ok=True)
    rows=[];high=[];pub_inputs=[];meta=[]
    info=pd.read_csv(CLEAN/'tree_paths.csv');names=info.node.tolist()
    short=['Size','Val','Mom','Prof','Inv','SRev','LRev','Acc','IVol','Turn']
    with ZipFile(ARCHIVE) as z:
        for i,p in enumerate(PAIRS,1):
            d=CACHE/f'g{i:02}';x=np.fromfile(d/'tree.bin').reshape(-1,636)
            pub=pd.read_csv(z.open(f'AP-Tree 3 characteristics/{pair_name(p)}_ports_10.csv')).set_index('Date')
            assert list(pub.index)==DATES
            ix=np.array([names.index('X'+n) for n in pub]);w=pd.read_csv(d/'tree_weights.csv').query('k==10')
            rows.append([i,pair_name(p),np.abs(pub.to_numpy().T-x[ix]).max(),len(set(ix)&set(w.idx-1))])
            pub_inputs.extend(pub.to_numpy().T);meta.extend((i,n) for n in pub)
        for k in (10,40):
            pub=pd.read_csv(z.open(f'AP-Tree 10 characteristics/Char10_Tree{k}_ports_60.csv')).set_index('Date')
            assert list(pub.index)==DATES
            for node in pub:
                _,a,b,path=node.split('_');i=PAIRS.index((short.index(a),short.index(b)))+1
                ix=names.index('X'+path);x=np.memmap(CACHE/f'g{i:02}/tree.bin',dtype=float,mode='r').reshape(-1,636)[ix]
                high.append([k,i,node,np.max(abs(x-pub[node]))])
    np.array(pub_inputs).tofile(CACHE/'high/public10.bin')
    pd.DataFrame(meta,columns=['id','node']).to_csv(CACHE/'high/public10_sources.csv',index=False)
    pd.DataFrame(rows,columns=['id','group','max_abs_node_return_error','selected_overlap']).to_csv(TAB/'public_nodes_validation.csv',index=False)
    pd.DataFrame(high,columns=['source_k','id','node','max_abs_node_return_error']).to_csv(TAB/'public_high_validation.csv',index=False)
if __name__=='__main__':check()
