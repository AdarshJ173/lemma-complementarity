#include "measure.hpp"
#include <iostream>
using namespace eq;

// Input: pool size, target count, job count, then one canonical identity per
// pool member and target. Jobs are strings of zero, one or two 0-based
// indices, prefixed by their count. Output: one distance vector per job.
int main(int argc,char** argv){
    if(argc!=3) return 2;
    string id=argv[1];
    int cap=stoi(argv[2]);
    if(cap!=9 && cap!=11 && cap!=13) return 2;
    auto rules=theories().at(id);
    Universe u(cap);
    int n,t,q;
    if(!(cin>>n>>t>>q) || n<1 || t<1 || q<1) return 2;
    vector<Rule> pool,targets;
    for(int i=0;i<n+t;i++){
        string s;
        if(!(cin>>s)) return 2;
        auto at=s.find('=');
        if(at==string::npos) return 2;
        string a=s.substr(0,at),b=s.substr(at+1);
        if(!u.index.count(a) || !u.index.count(b) || support(a)!=support(b)
            || a==b || s!=canonical(a,b)) return 2;
        (i<n?pool:targets).emplace_back(a,b);
    }
    Measure engine(u,rules,pool,targets,id=="0038"||id=="1461");
    for(int i=0;i<q;i++){
        int k;
        if(!(cin>>k) || k<0 || k>2) return 2;
        vector<int> job(k);
        for(int& a:job) if(!(cin>>a)) return 2;
        if(k==2 && job[0]>=job[1]) return 2;
        auto d=engine.distances(job);
        for(size_t j=0;j<d.size();j++) cout<<(j?",":"")<<d[j];
        cout<<'\n';
    }
    string extra;
    return (cin>>extra)?2:0;
}
