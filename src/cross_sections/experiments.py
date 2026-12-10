from common import *
from concurrent.futures import ProcessPoolExecutor
from scipy import linalg
from portfolios import paths
def rolling(x,s):
    # For each trailing 240-month sample compute all 247 forecasts; score each
    # candidate on the previous 120 one-step-ahead forecasts only.
    z=x*s; lm=np.r_[np.logspace(-5,-8,13),0.]; atten=np.arange(19)*.05
    forecast=[]
    for t in range(240,len(x)):
        window=z[t-240:t];mu=window.mean(axis=0);e,v=np.linalg.eigh(np.cov(window,rowvar=False))
        ok=e>1e-10;v=v[:,ok];e=e[ok]
        target=np.stack([mu,np.ones(len(mu))*mu.mean()],axis=1)
        rotated=(v.T@target)[None,:,:]/(e[None,:,None]+lm[:,None,None])
        numer=np.einsum('d,jdi->ji',z[t]@v,rotated)
        denom=np.einsum('d,jdi->ji',s@v,rotated)
        r=(numer[:,0,None]+numer[:,1,None]*atten)/np.abs(denom[:,0,None]+denom[:,1,None]*atten)
        forecast.append(r)
    forecast=np.array(forecast);series=[]
    for k in range(120,len(forecast)):
        scores=sr(forecast[k-120:k,:13,:]);j,i=np.unravel_index(np.argmax(scores),scores.shape)
        series.append([DATES[k+240],lm[j],atten[i],forecast[k,j,i],forecast[k,13,i],forecast[k,j,0],forecast[k,13,0]])
    return pd.DataFrame(series,columns=['date','lambda2','lambda0','both','mean_only','ridge_only','neither'])
def per_group(i):
    d=CACHE/f'g{i:02}';pair=PAIRS[i-1]
    if (d/'empirical.csv').exists(): return
    ap=ports(d,'tree');rows=[];basis={};original={};roll=[];pca=[];composite=[]
    def add(label,x,w,l0=np.nan,l2=np.nan):
        r=x[360:]@w; rows.append(dict(id=i,group=pair_name(pair),model=label,lambda0=l0,lambda2=l2,**metrics(r,x[360:],pair)))
        return r
    for label,source,ks in [('tree','tree',[10,40]),('ts32','ts32',[32]),('ts64','ts64',[64]),('nointer','tree',[10,40]),('vtree','tree',[10,40])]:
        x=ap if source=='tree' else ports(d,source)
        ww=pd.read_csv(d/f'{label}_weights.csv')
        for k in ks:
            key={'tree':f'AP{k}','nointer':f'No interaction {k}','vtree':f'V{k}'}.get(label,label.upper())
            a=ww[ww.k.eq(k)];ix=a.idx.to_numpy()-1;z=x[:,ix];w=a.weight.to_numpy()
            if label=='vtree':
                # Variance-only support is frozen. Recover a mean-aware robust MVE
                # on the final support. Validation support is estimated separately below.
                train_idx=pd.read_csv(d/'vtrain.csv').query('k==@k').idx.to_numpy()-1
                _,m,ridge=regression_grid(x[:,train_idx],slice(240),slice(240,360),slice(360))
                pre=z[:360];mu=pre.mean(0);ev,V=np.linalg.eigh(np.cov(pre,rowvar=False));ok=ev>1e-10
                w=V[:,ok]@((V[:,ok].T@(mu+m*mu.mean()))/(ev[ok]+ridge));w/=abs(w.sum())
                add(key,z,w,m,ridge)
            else:
                y=add(key,z,w,a.lambda0.iloc[0],a.lambda2.iloc[0])
                if label in ['tree','ts32','ts64']:
                    basis[key]=z;original[key]=y
                    scales=2.**(-paths.depth.to_numpy()[ix]/2) if label=='tree' else np.ones(k)
                    roll.append(rolling(z,scales).assign(model=key))
    xf=factors[fmap(pair)['XSF']].to_numpy();w,m,v=regression_grid(xf,slice(240),slice(240,360),slice(360))
    add('XSF',xf,w,m,v)
    for key in ['AP40','TS32','TS64']:
        x=basis[key];pre=x[:360];mu=pre.mean(0)
        # RP-PCA of R' (I+gamma*11'/T) R /T with risk-premium weight 10.
        gram=pre.T@pre/len(pre)+10*np.outer(mu,mu);_,v=np.linalg.eigh(gram);f=x@v[:,-5:]
        w=linalg.solve(np.cov(f[:360],rowvar=False),f[:360].mean(0),assume_a='pos')
        row=dict(id=i,model=key,sr=sr(f[360:]@w))
        for name in ['AP40','TS32']:
            a,se=ols(original[name],f[360:]);row['t_'+name]=a/se
        pca.append(row)
    pd.DataFrame(pca).to_csv(d/'rppca.csv',index=False);pd.concat(roll).to_csv(d/'rolling.csv',index=False)
    pd.DataFrame(rows).to_csv(d/'empirical.csv',index=False)
if __name__=='__main__':
    with ProcessPoolExecutor(5) as p: list(p.map(per_group,range(1,37)))
