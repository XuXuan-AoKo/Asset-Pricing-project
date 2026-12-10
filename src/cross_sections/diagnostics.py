"""Evaluate two documented factor specifications on identical frozen AP10 returns."""
from common import CACHE,TAB,ROOT,PAIRS,ports,factors,ols,np,pd

def run():
    paper=pd.read_csv(ROOT/'paper/paper_bii.csv').set_index('id')
    rows=[]
    for i in range(1,len(PAIRS)+1):
        d=CACHE/f'g{i:02}';w=pd.read_csv(d/'tree_weights.csv').query('k==10')
        ret=ports(d,'tree')[360:,w.idx.to_numpy()-1]@w.weight.to_numpy()
        panel=factors.iloc[360:]
        for name,f in [('by_name',panel[['Mkt-RF','LME','BEME','OP','Investment']]),
                       ('original_R_positions',panel.iloc[:,[0,1,2,4,5]])]:
            a,e=ols(ret/ret.mean(),f)
            ref=paper.loc[i]
            rows.append((i,name,','.join(f.columns),a,a/e,ref.alpha_FF5,ref.t_FF5,
                         abs(a-ref.alpha_FF5),abs(a/e-ref.t_FF5)))
    pd.DataFrame(rows,columns=['id','spec','factors','alpha','t','paper_alpha','paper_t',
                               'abs_alpha_error','abs_t_error']).to_csv(TAB/'BII_FF5_diagnostic.csv',index=False)
if __name__=='__main__':run()
