#include "instances.hpp"
#include <iostream>
using namespace eq;

int main(){
    vector<Candidate> toy{
        {"a","",5,2,{1,2},0,""},{"b","",4,2,{1,2},0,""},{"c","",4,2,{1,2},0,""},
        {"d","",5,2,{2},0,""},{"e","",5,2,{},0,""},{"f","",4,2,{2,3},0,""}};
    filter(toy);
    for(auto& v:toy) assert(v.status==(v.key=="b" || v.key=="f" ? "keep" :
            v.key=="d"?"subset":v.key=="e"?"empty":"equal"));
    Universe u(9);
    for(auto& [name,rules]:theories()){
        auto g=u.graph(rules); Components cc(g); Instances ins(u,g,cc);
        for(auto r:vector<Rule>{{"**xxy","*x*xy"},{"*xy","*yx"},{"***xxxx","*x**xxx"},
                                {"**xyx","*xy"},{"**xyz","**zyx"}}){
            auto aug=u.graph({r}); Edges expected,excluded;
            for(int i=0;i<int(g.size());++i) for(int j:aug[i]) if(i<j){
                if(cc.label[i]!=cc.label[j]) excluded.push_back(edge(i,j));
                else if(!binary_search(g[i].begin(),g[i].end(),j)) expected.push_back(edge(i,j));
            }
            auto actual=ins.compute(r);
            assert(expected==actual && ins.rejected.size()==excluded.size());
            for(auto e:excluded) assert(ins.rejected.count(e));
            swap(r.first,r.second); assert(actual==ins.compute(r));
        }
    }
    cout<<"Instance generation and dominance fixtures passed\n";
}
