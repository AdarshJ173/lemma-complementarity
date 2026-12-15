#pragma once
#include <algorithm>
#include <array>
#include <cassert>
#include <fstream>
#include <map>
#include <stdexcept>
#include <string>
#include <string_view>
#include <unordered_map>
#include <vector>

namespace eq {
using namespace std;
using Rule = pair<string,string>;
using Graph = vector<vector<int>>;
inline int span(string_view t) {
    int need=1, i=0;
    while (need) {
        if (i==int(t.size())) throw runtime_error("incomplete term");
        char c=t[i++];
        if(c!='*' && (c<'x'||c>'z')) throw runtime_error("bad token");
        need += c=='*' ? 1 : -1;
    }
    return i;
}
inline int support(string_view t) {
    int mask=0;
    for(char c:t) if(c!='*') mask|=1<<(c-'x');
    return mask;
}
inline map<string,vector<Rule>> theories(){
    ifstream in("theories.txt");
    map<string,vector<Rule>> out;
    string id,a,b,c,d;
    while(in>>id>>a>>b>>c>>d){
        for(auto& t:{a,b,c,d}) if(span(t)!=int(t.size())) throw runtime_error("bad axiom");
        if(support(a)!=support(b)||support(c)!=support(d)) throw runtime_error("free variable");
        out[id]={{a,b},{c,d}};
    }
    if(out.size()!=7) throw runtime_error("expected seven theories in theories.txt");
    return out;
}
// First occurrence naming over BOTH endpoints, before comparing orientations.
inline string rename_vars(string s){
    char names[3]={},next='x';
    for(char& c:s) if(c>='x' && c<='z'){
        auto& name=names[c-'x'];
        if(!name) name=next++;
        c=name;
    }
    return s;
}
inline string canonical(const string& a,const string& b){
    return min(rename_vars(a+"="+b),rename_vars(b+"="+a));
}
// All rewrite patterns here are non-leaves with equal support on both sides.
inline string apply_at(const string& t,int pos,const string& l,const string& r,int cap){
    array<string_view,3> subst{};
    string_view tail(t.data()+pos,t.size()-pos);
    for(char c:l){
        if(c=='*'){
            if(tail.empty()||tail.front()!='*') return {};
            tail.remove_prefix(1);
        }else{
            int n=span(tail);
            auto& prev=subst[c-'x'];
            if(!prev.empty() && prev!=tail.substr(0,n)) return {};
            prev=tail.substr(0,n);
            tail.remove_prefix(n);
        }
    }
    string ans=t.substr(0,pos);
    for(char c:r){
        if(c=='*') ans+='*';
        else ans+=subst[c-'x'];
    }
    ans+=tail;
    if(int(ans.size())>cap || ans==t) return {};
    return ans;
}
struct Universe {
    int cap;
    vector<string> terms;
    unordered_map<string,int> index;
    explicit Universe(int m):cap(m){
        vector<vector<string>> by(m+1);
        by[1]={"x","y","z"};
        for(int n=1;n<=m;n+=2){
            for(int i=1;i<n-1;i+=2)
                for(auto& a:by[i]) for(auto& b:by[n-1-i]) by[n].push_back("*"+a+b);
            for(auto& t:by[n]){
                index.emplace(t,int(terms.size()));
                terms.push_back(t);
            }
        }
    }
    void add(Graph& g,const vector<Rule>& rules) const {
        for(int i=0;i<int(terms.size());i++){
            auto& t=terms[i]; auto& row=g[i];
            for(int j=0;j<int(t.size());++j) if(t[j]=='*'){
                for(auto& [a,b]:rules){
                    for(bool rev:{false,true}){
                        auto u=apply_at(t,j,rev?b:a,rev?a:b,cap);
                        if(!u.empty()) row.push_back(index.at(u));
                    }
                }
            }
            sort(row.begin(),row.end());
            row.erase(unique(row.begin(),row.end()),row.end());
        }
    }
    Graph graph(const vector<Rule>& rules) const {
        Graph g(terms.size());
        add(g,rules);
        return g;
    }
};
}
