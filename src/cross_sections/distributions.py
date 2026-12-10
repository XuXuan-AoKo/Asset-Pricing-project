from common import *
def build():
    agg={}
    for y in range(1963,2017):
        for m in range(1,13):
            raw=np.load(CACHE/'stocks'/f'{y*100+m}.npy');a=raw[np.isfinite(raw).all(axis=1)]
            for name,j in [('BEME',2),('AC',8)]:
                for k in (5,20):
                    size=np.minimum((a[:,11]*k).astype(int),k-1); char=np.minimum((a[:,j]*k).astype(int),k-1)
                    ix=size*k+char; ok=a[:,0]>-1
                    block=np.stack([np.bincount(ix,minlength=k*k),np.bincount(ix[ok],minlength=k*k),np.bincount(ix[ok],weights=np.log1p(a[ok,0]),minlength=k*k)])
                    agg[name,k]=agg.get((name,k),0)+block
    fig,axes=plt.subplots(3,2,figsize=(10,10),layout='constrained');rows=[]
    for k in (5,20):
        for j,name in enumerate(['BEME','AC']):
            count,n,tot=agg[name,k].reshape(3,k,k);ret=100*tot/n
            for u,v in np.ndindex(k,k):
                rows.append([name,k,u+1,v+1,count[u,v],n[u,v],100*count[u,v]/count.sum(),ret[u,v]])
            if k==20:
                for i,values,title in [(0,100*count/count.sum(),'Frequency (%)'),(2,ret,'Mean monthly log return (%)')]:
                    im=axes[i,j].imshow(values.T,origin='lower',aspect='auto',extent=[0,1,0,1],cmap='viridis');fig.colorbar(im,ax=axes[i,j]);axes[i,j].set(xlabel='Size quantile',ylabel=f'{name} quantile',title=title)
            else:
                for q in range(5):axes[1,j].plot(range(1,6),ret[q],marker='.',label=f'Size Q{q+1}')
                uncond=100*tot.sum(0)/n.sum(0)
                for v,val in enumerate(uncond):rows.append([name,k,0,v+1,count[:,v].sum(),n[:,v].sum(),100*count[:,v].sum()/count.sum(),val])
                axes[1,j].plot(range(1,6),uncond,color='k',ls='--',label='Unconditional');axes[1,j].set(xlabel=f'{name} quintile',ylabel='Mean monthly log return (%)');axes[1,j].legend(fontsize=7,ncol=2)
    export(fig,'FigureC1',pd.DataFrame(rows,columns=['feature','grid','size_bin','feature_bin','stock_months','finite_log_returns','frequency_pct','mean_log_return_pct']))
if __name__=='__main__':build()
