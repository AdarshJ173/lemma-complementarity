#include "measure.hpp"
#include <iostream>
using namespace eq;
int main(){
    Universe u(9);
    vector<Rule> axioms{{"**xyz","*x*yz"}};
    vector<Rule> lemmas{{"***xxxx","*x**xxx"},{"***xxyx","*x*x*yx"}};
    vector<Rule> targets{{"***xx*xxx","*x***xxxx"}};
    Measure eng(u,axioms,lemmas,targets,true);
    auto original=eng.base;
    for(auto job:vector<vector<int>>{{},{0},{1},{0,1},{1,0},{0,0},{}}){
        vector<Rule> full=axioms;
        for(int i:job) full.push_back(lemmas[i]);
        auto aug=u.graph(full);
        Search bfs(aug.size());
        bfs.all(aug,u.index.at(targets[0].first));
        auto v=eng.distances(job);
        assert(v[0]==bfs.d[u.index.at(targets[0].second)]);
        assert(v[0]==(job.size()==2 && job[0]!=job[1]?2:3));
        assert(eng.base==original);
    }
    cout<<"Toy distance overlay, restoration and BFS checks passed\n";
}
