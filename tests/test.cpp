#include "search.hpp"
#include <iostream>
using namespace eq;
int main(){
    assert(canonical("*xy","*yx")==canonical("*zy","*yz"));
    assert(canonical("*xy","*yx")!=canonical("*xy","*xy"));
    assert(apply_at("**xyx",0,"**xyx","*xy",5)=="*xy");
    assert(apply_at("**xyz",0,"**xyx","*xy",5)=="");
    assert(apply_at("*z**xyx",2,"**xyx","*xy",7)=="*z*xy");
    assert(apply_at("**xyy",0,"*xy","**xyx",9)=="***xyy*xy");
    Universe u(9);
    assert(u.terms.size()==3873);
    for(auto& [id,r]:theories()){
        auto g=u.graph(r);
        Search bfs(g.size()); TwoWay bi(g.size()); Components cc(g);
        for(int s=0;s<3873;s+=79){
            bfs.all(g,s);
            for(int t=0;t<3873;t+=43){
                assert((bfs.d[t]>=0)==(cc.label[s]==cc.label[t]));
                assert(bfs.d[t]==bi.run(g,s,t));
            }
        }
        for(int a=0;a<int(g.size());a++) for(int b:g[a]){
            assert(binary_search(g[b].begin(),g[b].end(),a));
            assert(support(u.terms[a])==support(u.terms[b]));
            if(id=="0038"||id=="1461") assert(u.terms[a].size()==u.terms[b].size());
        }
    }
    cout<<"Rewrite tests passed\n";
}
