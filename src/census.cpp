#include "search.hpp"
#include <filesystem>
#include <iostream>
#include <numeric>
#include <random>
using namespace eq;
struct Sample {
    vector<array<int,3>> rows;
    mt19937_64 rng;
    uint64_t seen=0;
    explicit Sample(int seed):rng(seed){}
    void take(int s,int t,int d){
        ++seen;
        if(seen<=500) rows.push_back({s,t,d});
        else {
            auto z=uniform_int_distribution<uint64_t>(0,seen-1)(rng);
            if(z<500) rows[z]={s,t,d};
        }
    }
};
int main(int argc,char** argv){
    if(argc!=2) return 2;
    string id=argv[1];
    auto rules=theories().at(id);
    string dir="results/"+id+"/";
    filesystem::create_directories(dir);
    ofstream stats(dir+"census.csv"), hist(dir+"depths.csv"), pool(dir+"candidates.csv"),
             targets(dir+"targets.csv"), reach(dir+"reachability.csv");
    stats<<"cap,vertices,edges,components,largest,diameter,finite_pairs,depth2_3,depth4_6,depth7_12,depth13plus\n";
    hist<<"cap,distance,unordered_pairs\n";
    pool<<"cap,left,right,distance\n";
    targets<<"cap,left,right,distance\n";
    reach<<"cap,all_same_support,disconnected,one_step,eligible,deep6\n";
    for(int m:{7,9,11}){
        Universe u(m);
        auto g=u.graph(rules);
        Components cc(g);
        Search bfs(g.size());
        bool exact=id=="0038"||id=="1461";
        bool sample=m==9 || (m==11 && exact);
        Sample finite(20261215+m),missing(1531+m);
        long long edges=0,pairs=0,one=0,deep=0;
        array<long long,4> buckets{};
        vector<long long> counts(1);
        for(int n:cc.size) pairs+=1LL*n*(n-1)/2;
        auto& ts=u.terms;
        for(int s=0;s<int(g.size());s++){
            edges+=g[s].size();
            auto& a=ts[s];
            // Distances equivary under variable permutation. Count ordered
            // pairs from one representative source with orbit weight.
            if(a!=rename_vars(a)) continue;
            int mask=support(a), weight=mask==1?3:6;
            bfs.all(g,s);
            for(int t:bfs.q) if(t!=s){
                int d=bfs.d[t];
                if(d>=int(counts.size())) counts.resize(d+1);
                counts[d]+=weight;
                if(m<=9 && d>=2 && canonical(a,ts[t])==a+"="+ts[t]){
                    ++buckets[(d>3)+(d>6)+(d>12)];
                    if(m==7) pool<<m<<','<<a<<','<<ts[t]<<','<<d<<'\n';
                }
            }
            if(!sample||int(a.size())!=m) continue;
            auto consider=[&](int t){
                auto& b=ts[t];
                if(int(b.size())!=m||t==s||mask!=support(b)||a>b) return;
                if(canonical(a,b)!=a+"="+b) return;
                int d=bfs.d[t];
                if(d<0) missing.take(s,t,d);
                else if(d==1) ++one;
                else {finite.take(s,t,d); deep+=d>=6;}
            };
            if(m==9) for(int t=0;t<int(ts.size());++t) consider(t);
            else for(int t:bfs.q) consider(t);
        }
        assert(accumulate(counts.begin(),counts.end(),0LL)==2*pairs);
        assert(counts.at(1)==edges);
        for(size_t d=1;d<counts.size();d++){
            assert(counts[d]%2==0);
            hist<<m<<','<<d<<','<<counts[d]/2<<'\n';
        }
        stats<<m<<','<<g.size()<<','<<edges/2<<','<<cc.size.size()<<','
             <<*max_element(cc.size.begin(),cc.size.end())<<','<<counts.size()-1<<','<<pairs;
        for(auto n:buckets) stats<<','<<(m==11?"":to_string(n));
        stats<<'\n';
        if(sample){
            reach<<m<<',';
            if(m==9) reach<<finite.seen+missing.seen+one<<','<<missing.seen;
            else reach<<',';
            reach<<','<<one<<','<<finite.seen<<','<<deep<<'\n';
            for(auto* list:{&finite,&missing}) for(auto [s,t,d]:list->rows)
                targets<<m<<','<<ts[s]<<','<<ts[t]<<','<<d<<'\n';
        }
        cerr<<id<<" M="<<m<<" diameter "<<counts.size()-1<<" largest "<<*max_element(cc.size.begin(),cc.size.end())<<"\n";
    }
}
