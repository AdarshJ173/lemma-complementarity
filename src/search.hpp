#pragma once
#include "rewrite.hpp"
namespace eq {
struct Components {
    vector<int> label, size;
    explicit Components(const Graph& g):label(g.size(),-1){
        vector<int> q;
        for(int i=0;i<int(g.size());++i) if(label[i]<0){
            q.assign(1,i);
            label[i]=int(size.size());
            for(size_t j=0;j<q.size();++j) for(int v:g[q[j]]) if(label[v]<0){
                label[v]=label[i];
                q.push_back(v);
            }
            size.push_back(int(q.size()));
        }
    }
};
struct Search {
    vector<int> d,q;
    explicit Search(int n):d(n,-1){q.reserve(n);}
    void start(int s){
        for(auto i:q) d[i]=-1;
        d[s]=0;
        q.assign(1,s);
    }
    void all(const Graph& g,int s){
        start(s);
        for(size_t j=0;j<q.size();++j){
            int u=q[j];
            for(int v:g[u]) if(d[v]<0){
                d[v]=d[u]+1;
                q.push_back(v);
            }
        }
    }
};
// Each frontier is a full layer. The first edge into the other ball
// attains the lower bound from two previously disjoint balls.
struct TwoWay {
    Search a,b;
    long long expanded=0;
    explicit TwoWay(int n):a(n),b(n){}
    int run(const Graph& g,int s,int t){
        if(s==t) return 0;
        a.start(s); b.start(t);
        size_t i=0,j=0;
        while(i<a.q.size() && j<b.q.size()){
            bool left=a.q.size()-i <= b.q.size()-j;
            auto& p=left?a:b; auto& other=left?b:a;
            auto& k=left?i:j;
            size_t end=p.q.size();
            while(k<end){
                int u=p.q[k++];
                ++expanded;
                for(int v:g[u]) if(p.d[v]<0){
                    if(other.d[v]>=0) return p.d[u]+1+other.d[v];
                    p.d[v]=p.d[u]+1;
                    p.q.push_back(v);
                }
            }
        }
        return -1;
    }
};
}
