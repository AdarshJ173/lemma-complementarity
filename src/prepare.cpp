#include "instances.hpp"
#include <iostream>

using namespace eq;

string shortest(const Universe& u,const Graph& g,const Search& bfs,int t) {
    string path=u.terms[t];
    while(bfs.d[t]>0){
        auto it=find_if(g[t].begin(),g[t].end(),[&](int v){return bfs.d[v]==bfs.d[t]-1;});
        if(it==g[t].end()) throw logic_error("no predecessor");
        t=*it;
        path=u.terms[t]+"|"+path;
    }
    return path;
}

int main(int argc,char** argv) {
    if(argc!=4) return 2;
    string id=argv[1],mode=argv[2];
    int c=stoi(argv[3]);
    bool exact=id=="0038" || id=="1461";
    bool fresh=mode=="fresh";
    if((!fresh && mode!="pool") || (fresh && !(c==9 || (exact && c==11))) ||
       (!fresh && c!=7 && !(exact && c==9))) return 2;
    auto rules=theories().at(id);
    Universe u(c);
    auto g=u.graph(rules);
    Search bfs(g.size());
    unordered_set<Edge> closed;
    if(fresh) {
        Components reach(g);
        Instances inst(u,g,reach);
        string key;
        while(cin>>key) {
            auto sep=key.find('=');
            if(sep==string::npos) throw invalid_argument("invalid identity");
            for(auto e:inst.compute({key.substr(0,sep),key.substr(sep+1)})) closed.insert(e);
        }
        if(closed.empty()) throw logic_error("missing or empty pool");
    }
    Universe dest(fresh?1:c+2);
    auto graph=dest.graph(rules);
    Components cc(graph);
    Instances instances(dest,graph,cc);
    vector<Candidate> all;
    for(int s=0;s<int(g.size());s++){
        auto& a=u.terms[s];
        if((fresh && int(a.size())!=c) || a!=rename_vars(a)) continue;
        bfs.all(g,s);
        for(int t:bfs.q){
            auto& b=u.terms[t];
            if(bfs.d[t]<2 || a>b || (fresh && int(b.size())!=c)) continue;
            string key=a+"="+b;
            if(canonical(a,b)!=key) continue;
            if(fresh){ cout<<key<<','<<bfs.d[t]<<','<<closed.count(edge(s,t))<<'\n'; continue; }
            auto edges=instances.compute({a,b});
            if(exact && !instances.rejected.empty()) throw logic_error("exact crossing");
            all.push_back({key,shortest(u,g,bfs,t),int(a.size()+b.size()),bfs.d[t],
                           move(edges),instances.rejected.size(),""});
        }
    }
    if(fresh) return 0;
    filter(all);
    cout<<"key,depth,edges,rejected,status,path\n";
    for(auto& v:all)
        cout<<v.key<<','<<v.depth<<','<<v.edges.size()<<','<<v.rejected<<','<<v.status<<','<<v.path<<'\n';
}
