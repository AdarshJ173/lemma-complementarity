#pragma once
#include "search.hpp"
#include <cstdint>
#include <functional>
#include <unordered_set>

namespace eq {
using Edge = uint64_t;
inline Edge edge(int a,int b) {
    return (Edge(min(a,b))<<32) | uint32_t(max(a,b));
}
using Edges = vector<Edge>;

// Enumerate substitutions before contexts, independently of Universe::apply_at.
// Terms in the universe are ordered by size, so stop once neither side can fit.
struct Instances {
    const Universe& u;
    const Graph& base;
    const Components& cc;
    Edges added;
    unordered_set<Edge> rejected;
    array<string,3> subst;
    Instances(const Universe& u,const Graph& g,const Components& c):u(u),base(g),cc(c){}
    void contexts(const string& a,const string& b) {
        if(a==b) return;
        int i=u.index.at(a),j=u.index.at(b);
        if(cc.label[i]!=cc.label[j]) rejected.insert(edge(i,j));
        else if(!binary_search(base[i].begin(),base[i].end(),j)) added.push_back(edge(i,j));
        // A larger context might restore connectivity, even for a rejected root.
        for(const auto& t:u.terms){
            if(1+max(a.size(),b.size())+t.size()>size_t(u.cap)) break;
            contexts("*"+a+t,"*"+b+t);
            contexts("*"+t+a,"*"+t+b);
        }
    }
    string instantiate(const string& s) const {
        string out;
        for(char c:s) if(c=='*') out+='*'; else out+=subst.at(c-'x');
        return out;
    }
    void assign(const Rule& r,int k,int a,int b) {
        if(k==3) return contexts(instantiate(r.first),instantiate(r.second));
        int ca=count(r.first.begin(),r.first.end(),char('x'+k));
        int cb=count(r.second.begin(),r.second.end(),char('x'+k));
        if(!ca && !cb) return assign(r,k+1,a,b);
        if(!ca || !cb) throw invalid_argument("unequal variable support");
        for(const auto& t:u.terms){
            int extra=int(t.size())-1;
            if(max(a+extra*ca,b+extra*cb)>u.cap) break;
            subst[k]=t;
            assign(r,k+1,a+extra*ca,b+extra*cb);
        }
    }
    Edges compute(const Rule& r) {
        added.clear(); rejected.clear();
        if(max(r.first.size(),r.second.size())<=size_t(u.cap))
            assign(r,0,r.first.size(),r.second.size());
        sort(added.begin(),added.end());
        added.erase(unique(added.begin(),added.end()),added.end());
        return move(added);
    }
};

struct Candidate {
    string key, path;
    int nodes, depth;
    Edges edges;
    size_t rejected;
    string status;
};

// Process largest sets first. Only maximal supersets need indexing.
// For equal sets this order keeps the shortest syntax, then smallest key.
inline void filter(vector<Candidate>& all) {
    sort(all.begin(),all.end(),[](const Candidate& a,const Candidate& b){
        if(a.edges.size()!=b.edges.size()) return a.edges.size()>b.edges.size();
        if(a.nodes!=b.nodes) return a.nodes<b.nodes;
        return a.key<b.key;
    });
    unordered_map<Edge,vector<size_t>> index;
    for(size_t i=0;i<all.size();++i){
        auto& c=all[i]; auto& e=c.edges;
        if(e.empty()){ c.status="empty"; continue; }
        const vector<size_t>* least=nullptr;
        for(Edge v:e){
            auto it=index.find(v);
            if(it==index.end()){ least=nullptr; break; }
            if(!least || it->second.size()<least->size()) least=&it->second;
        }
        c.status="keep";
        if(least) for(size_t j:*least){
            auto& big=all[j].edges;
            if(includes(big.begin(),big.end(),e.begin(),e.end())){
                c.status=big.size()==e.size()?"equal":"subset";
                break;
            }
        }
        if(c.status=="keep") for(Edge v:e) index[v].push_back(i);
    }
}
}
