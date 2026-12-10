// Conditional binary ntile uses a total ordering on (characteristic, original stock row).
// Visitation is shared across identical prefixes of the authors' 81 depth-four trees.
#include <algorithm>
#include <array>
#include <vector>
#include <numeric>
#include <cmath>
using Rows=std::vector<int>;
struct Builder {
    const double *a; int n; double market; double *out; int col=0;
    double value(int i,int j) const {return a[5*i+j];}
    void visit(Rows ids,int depth,int first,bool mixed){
        double w=0,ret=0,rank=0;
        for(int i:ids){double s=value(i,1); w+=s;ret+=s*value(i,0);rank+=s*value(i,4);}
        out[col*3]=ret/w;out[col*3+1]=rank/w;out[col*3+2]=double(ids.size())/n; ++col;
        if(depth==4)return;
        for(int j=1;j<=3;++j){
            bool multi=mixed || (depth>0 && j!=first);
            if(depth==3 && !multi)continue;
            auto cut=ids.begin()+(ids.size()+1)/2;
            std::nth_element(ids.begin(),cut,ids.end(),[&](int l,int r){
                auto x=value(l,j),y=value(r,j); return x<y || (x==y && l<r);
            });
            visit(Rows(ids.begin(),cut),depth+1,depth?first:j,multi);
            visit(Rows(cut,ids.end()),depth+1,depth?first:j,multi);
        }
    }
};
extern "C" int nodes(const double*a,int n,double*out){
    Rows rows(n);std::iota(rows.begin(),rows.end(),0);
    Builder b{a,n,0,out};b.visit(rows,0,0,false);return b.col;
}
