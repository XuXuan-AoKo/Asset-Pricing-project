from common import *
from portfolios import ntile
from scipy.stats import t as student_t
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable
from matplotlib.patches import Rectangle
D=CACHE/'g16'
pathinfo=pd.read_csv(CLEAN/'tree_paths.csv',dtype={'tree_order':str,'branch_code':str})
def case():
    orig=pd.read_csv(CLEAN/'tree_weights.csv').query("window=='refit360' and k==10").set_index('node')
    weights=pd.read_csv(D/'tree_weights.csv')
    idx=weights[weights.k.eq(10)].idx.to_numpy()-1
    assert set(orig.index)==set(pathinfo.node.iloc[idx])
    np.testing.assert_allclose(orig.loc[pathinfo.node.iloc[idx],'weight'],weights[weights.k.eq(10)].weight,atol=1e-8)
    src=pd.read_csv(CLEAN/'annual/LME_OP_Investment/y1964.csv').query('mm==1')
    feats=['LME','OP','Investment'];bounds=[]
    for node,weight in orig.weight.items():
        row=pathinfo.set_index('node').loc[node];s=src
        for feature,side in zip(row.tree_order,row.branch_code[1:]):
            s=s.iloc[ntile(s[feats[int(feature)-1]].to_numpy(),2)==int(side)-1]
        bounds.append([node,weight,row.conditional_path,*s[feats].min(),*s[feats].max()])
    bounds=pd.DataFrame(bounds,columns=['node','weight','path','size_min','op_min','inv_min','size_max','op_max','inv_max'])
    def sliced(ax,v,zs,mono=False):
        x=np.linspace(0,1,51);xx,yy=np.meshgrid(x,x)
        for z,layer in zip(zs,v):
            ax.contourf(xx,yy,layer,zdir='z',offset=z,levels=np.linspace(-1.01,1.01,15),cmap='Blues' if mono else 'RdBu_r',vmin=-1,vmax=1)
        ax.set(xlim=(0,1),ylim=(0,1),zlim=(0,1),xlabel='Size',ylabel='OP',zlabel='Investment')
        ax.tick_params(labelsize=6)
    x=np.linspace(0,1,51);xx,yy=np.meshgrid(x,x)
    def mask(row,zs):
        return np.stack([(xx>=row.size_min)&(xx<=row.size_max)&(yy>=row.op_min)&(yy<=row.op_max)&(z>=row.inv_min)&(z<=row.inv_max) for z in zs])
    fig=plt.figure(figsize=(15,6.8));zs=np.linspace(.1,.95,4)
    for j,r in enumerate(bounds.itertuples()):
        ax=fig.add_subplot(2,5,j+1,projection='3d');sliced(ax,mask(r,zs).astype(float),zs,True);ax.set_title(r.node[1:],fontsize=9)
    export(fig,'Figure11',bounds)
    zs=np.linspace(.1,.9,4);v=sum(row.weight*mask(row,zs) for row in bounds.itertuples())
    ts=pd.read_csv(CLEAN/'ts64_weights.csv').query("window=='refit360'").set_index('node')
    tw=ts.loc[[f'V{i}' for i in range(1,65)]].weight.to_numpy().reshape(4,4,4)
    b=np.stack([tw[np.minimum((xx*4).astype(int),3),np.minimum((yy*4).astype(int),3),int(z*4)] for z in zs])
    fig=plt.figure(figsize=(10,4.5));data=[]
    for j,(name,val) in enumerate([('AP10',v),('TS64',b)]):
        norm=val/np.max(abs(val));ax=fig.add_subplot(1,2,j+1,projection='3d');sliced(ax,norm,zs);ax.set_title(name)
        for i,z in enumerate(zs):
            data.append(pd.DataFrame(dict(model=name,investment=z,size=xx.ravel(),op=yy.ravel(),weight=val[i].ravel(),normalized=norm[i].ravel())))
    fig.colorbar(ScalarMappable(norm=Normalize(-1,1),cmap='RdBu_r'),ax=fig.axes,shrink=.6,label='Normalized SDF weight')
    export(fig,'Figure12',pd.concat(data))
    grid=pd.read_csv(D/'tree_grid.csv');heat=grid[grid.k.eq(10)].merge(pd.read_csv(D/'tree_heat_test.csv'),on=['i','j'])
    series=[]
    for k,w in weights.groupby('k'):
        z=ports(D,'tree')[:,w.idx-1]@w.weight
        series.append(dict(k=k,validation=w.valid.iloc[0],test=sr(z[360:])))
    series=pd.DataFrame(series);fig,axes=plt.subplots(2,2,figsize=(10,7),layout='constrained')
    for j,(lab,col) in enumerate([('Validation','valid'),('Test','test')]):
        ax,ax2=axes[j];ax.plot(series.k,series['validation' if j==0 else 'test']);ax.set(xlabel='Number of portfolios',ylabel=f'{lab} monthly SR')
        mat=heat.pivot(index='lambda2',columns='lambda0',values=col); im=ax2.contourf(mat.columns,np.log10(mat.index),mat,levels=24,cmap='viridis');fig.colorbar(im,ax=ax2)
        best=heat.loc[heat.valid.idxmax()];ax2.plot(best.lambda0,np.log10(best.lambda2),'r.');ax2.set(xlabel='Mean shrinkage',ylabel='log10 ridge',title=lab)
    export(fig,'Figure10',pd.concat([series.assign(panel='A/C'),heat.assign(panel='B/D')],ignore_index=True))
    rows=[];models=fmap((3,4))
    for kind,ii in [('tree',idx),('ts64',np.arange(64))]:
        x=ports(D,kind)[360:,ii];c=np.load(D/f'{kind}_composition.npz')
        for j,i in enumerate(ii):
            node=(pathinfo.node.iloc[i][1:] if kind=='tree' else f'{i//16+1}{i%16//4+1}{i%4+1}')
            rec=dict(method='AP10' if kind=='tree' else 'TS64',node=node,frac_pct=100*c['frac_test'][i],size=c['size_test'][i],frac_full_pct=100*c['frac_all'][i],size_full=c['size_all'][i])
            for lab,cols in models.items():
                a,e=ols(100*x[:,j],factors[cols].iloc[360:]);rec.update({f'alpha_{lab}':a,f'se_{lab}':e,f't_{lab}':a/e})
            rows.append(rec)
    allstats=pd.DataFrame(rows);allstats.to_csv(TAB/'node_statistics.csv',index=False)
    critical=student_t.ppf([.95,.975,.995],276-1-len(models['XSF']))
    for level,q in zip([90,95,99],critical):
        allstats[f'XSF_lo{level}']=allstats.alpha_XSF-q*allstats.se_XSF
        allstats[f'XSF_hi{level}']=allstats.alpha_XSF+q*allstats.se_XSF
    fig,axes=plt.subplots(2,1,figsize=(13,6),layout='constrained')
    for ax,(label,g) in zip(axes,allstats.groupby('method',sort=False)):
        xx=np.arange(len(g));aa=g.alpha_XSF.to_numpy();ee=g.se_XSF.to_numpy()
        ax.errorbar(xx,aa,yerr=critical[1]*ee,fmt='none',color='#243c53',capsize=2)
        for i,(a,e) in enumerate(zip(aa,ee)):ax.add_patch(Rectangle((i-.28,a-critical[0]*e),.56,2*critical[0]*e,facecolor='#a5c5d2',edgecolor='#243c53'))
        ax.scatter(xx,aa,s=8,color='black');ax.plot(xx,aa+critical[2]*ee,':',color='#406b8b');ax.plot(xx,aa-critical[2]*ee,':',color='#406b8b');ax.axhline(0,color='#b63c28',lw=.8)
        ax.set_xticks(xx,g.node,rotation=90,fontsize=6);ax.set_ylabel('Monthly alpha (%)');ax.set_title(label)
    export(fig,'FigureC8',allstats)
    tstop=allstats[allstats.method.eq('TS64')].t_FF11.abs().nlargest(10).index
    allstats['selected']=allstats.method.eq('AP10')|allstats.index.isin(tstop)
    paper=pd.read_csv(ROOT/'paper/paper_ii.csv',dtype={'node':str})
    result=allstats.merge(paper,on=['method','node'],how='left',indicator=True,suffixes=('','_paper'))
    result=result[result.selected|result._merge.eq('both')].drop(columns='_merge')
    for col in paper.columns[2:]: result[col+'_error']=result[col]-result[col+'_paper']
    result.to_csv(TAB/'TableII.csv',index=False)
if __name__=='__main__':case()
