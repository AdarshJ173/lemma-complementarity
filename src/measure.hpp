#pragma once
#include "instances.hpp"

namespace eq {
// Temporarily append shortcut edges. Two different schemas may create the
// same edge, which is harmless for BFS. Pop in reverse order after each job.
struct Measure {
    Graph base;
    Components cc;
    TwoWay bfs;
    vector<Edges> overlays;
    vector<pair<int,int>> targets;
    Measure(const Universe& u,const vector<Rule>& rules,const vector<Rule>& pool,
            const vector<Rule>& identities,bool exact):
        base(u.graph(rules)),cc(base),bfs(base.size()){
        Instances inst(u,base,cc);
        for(auto& r:pool){
            overlays.push_back(inst.compute(r));
            if(exact && !inst.rejected.empty()) throw logic_error("exact theory crossing");
        }
        for(auto& t:identities){
            int a=u.index.at(t.first), b=u.index.at(t.second);
            if(cc.label[a]!=cc.label[b]) throw invalid_argument("unreachable target");
            targets.emplace_back(a,b);
        }
    }

    vector<int> distances(const vector<int>& indices) {
        for(int i:indices) if(i<0 || i>=int(overlays.size())) throw invalid_argument("bad index");
        for(int i:indices) for(auto e:overlays[i]){
            int a=e>>32,b=uint32_t(e);
            base[a].push_back(b); base[b].push_back(a);
        }
        vector<int> result;
        for(auto [a,b]:targets) result.push_back(bfs.run(base,a,b));
        for(auto i=indices.rbegin();i!=indices.rend();++i){
            auto& edges=overlays[*i];
            for(auto it=edges.rbegin();it!=edges.rend();++it){
                int a=*it>>32,b=uint32_t(*it);
                assert(base[a].back()==b && base[b].back()==a);
                base[a].pop_back(); base[b].pop_back();
            }
        }
        return result;
    }
};
}
