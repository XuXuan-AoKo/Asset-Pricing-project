"""Independent checks of selected cardinalities, held-out returns and fold counts."""
from panel import CACHE,FIG,TAB,DATES,np,pd

def check():
    output=pd.read_csv(TAB/'cross_sections.csv').set_index(['id','model'])
    tol=1e-9
    max_sr_error=0.0
    for i in range(1,37):
        d=CACHE/f'g{i:02}'
        assert (d/'checked').is_file()
        for kind,models in [('tree',[(10,'AP10'),(40,'AP40')]),('ts32',[(32,'TS32')]),('ts64',[(64,'TS64')])]:
            a=np.memmap(d/f'{kind}.bin',mode='r',dtype='float64').reshape(-1,636)
            assert np.isfinite(a).all()
            w=pd.read_csv(d/f'{kind}_weights.csv')
            grid=pd.read_csv(d/f'{kind}_grid.csv')
            for k,name in models:
                row=w[w.k.eq(k)];assert len(row)==k and row.idx.is_unique and row.weight.ne(0).all()
                g=grid[grid.k.eq(k)]
                assert len(g)==247 and abs(g.valid.max()-row.valid.iloc[0])<tol
                y=row.weight.to_numpy()@a[row.idx.to_numpy()-1,360:]
                err=abs(y.mean()/y.std(ddof=1)-output.loc[(i,name),'sr'])
                assert err<tol
                max_sr_error=max(max_sr_error,err)
            cv=pd.read_csv(d/f'cv_{kind}.csv')
            assert cv.groupby('fold').size().to_dict()=={1:247,2:247,3:247}
        roll=pd.read_csv(d/'rolling.csv')
        assert set(roll.model) == {'AP10','AP40','TS32','TS64'}
        assert all(list(g.date)==DATES[360:] for _,g in roll.groupby('model'))
    assert pd.read_csv(TAB/'TableBII.csv').id.nunique()==36
    assert len(pd.read_csv(TAB/'TableIII.csv'))==8
    assert np.all(pd.read_csv(TAB/'ten_feature_grid.csv').groupby('model').k.nunique()==46)
    for name in ['Figure6','Figure7','Figure8','FigureC2','FigureC3','FigureC4','FigureC7']:
        f=pd.read_csv(FIG/f'{name}.csv')
        assert f.groupby(['panel','model']).id.nunique().eq(36).all()
    print(f'36 groups; 144 fixed-return SR checks; maximum discrepancy {max_sr_error:.3g}.')
    print('108 threefold grids, 39,744 held-out monthly rolling returns and all high-dimensional K grids checked.')
if __name__=='__main__':check()
