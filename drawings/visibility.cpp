// Kölner Dom. Hidden lines for an orthographic view of the Blender mesh.
// A visibility pass selects triangles. Endpoints stay on the original model edges.
// A second pass clips edges against the actual projected triangles, in double precision.
// Usage: visibility /folder/geo panel.view panel.seg
#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <limits>
#include <map>
#include <numeric>
#include <stdexcept>
#include <unordered_map>
#include <vector>

namespace fs=std::filesystem;
using namespace std;
using u32=uint32_t;
using u64=uint64_t;
constexpr int Block=12;
constexpr u32 NONE=numeric_limits<u32>::max();
struct V{
    double x,y,z;
    V operator+(V v)const{return {x+v.x,y+v.y,z+v.z};}
    V operator-(V v)const{return {x-v.x,y-v.y,z-v.z};}
    V operator*(double f)const{return {x*f,y*f,z*f};}
    double dot(V v)const{return x*v.x+y*v.y+z*v.z;}
    V cross(V v)const{return {y*v.z-z*v.y,z*v.x-x*v.z,x*v.y-y*v.x};}
    double w(V v)const{return x*v.y-y*v.x;}
    double len()const{return sqrt(dot(*this));}
};
struct P3{float x,y,z;};
struct F{u32 i,j,k,mat;};
struct Edge{u32 i,j,f,g=NONE;};
struct Item{
    u32 mesh,part;
    double m[12];
    V transform(P3 v)const{
        auto t=[&](int i){return m[i]*v.x+m[i+1]*v.y+m[i+2]*v.z+m[i+3];};
        return {t(0),t(4),t(8)};
    }
};
struct Loc{
    int x,y,z;
    bool operator==(Loc b)const{return x==b.x&&y==b.y&&z==b.z;}
};
struct Hash{
    size_t operator()(Loc a)const{
        return (u64)u32(a.x)*0x9E3779B1u^(u64)u32(a.y)*0xC2B2AE3Du^(u64)u32(a.z)*0x85EBCA77u;
    }
};
struct Mesh{
    vector<P3> verts;
    vector<F> faces;
    vector<Edge> lines;
    Mesh(const fs::path& folder,u32 id){
        char file[32];snprintf(file,sizeof(file),"%04u.geo",id);
        ifstream src(folder/file,ios::binary);
        u32 head[4];
        if(!src.read((char*)head,16)||head[0]!=id||head[1]>50000000||head[2]>100000000)
            throw runtime_error("Incorrect mesh "+string(file));
        verts.resize(head[1]);faces.resize(head[2]);
        if(!src.read((char*)verts.data(),verts.size()*sizeof(P3))||
           !src.read((char*)faces.data(),faces.size()*sizeof(F)))throw runtime_error("Truncated mesh");
    }
    void edges(){
        if(!lines.empty()||faces.empty())return;
        // Shared locations across disjoint UV islands. Weld tolerance is 5 micrometres.
        unordered_map<Loc,u32,Hash> locations;
        vector<u32> alias;
        locations.reserve(verts.size());alias.reserve(verts.size());
        auto key=[](double x){return (int)llround(x*200000.0);};
        for(u32 i=0;i<verts.size();++i){
            auto p=verts[i];
            auto r=locations.try_emplace(Loc{key(p.x),key(p.y),key(p.z)},i);
            alias.push_back(r.first->second);
        }
        unordered_map<u64,u32> known;
        known.reserve(faces.size()*2);lines.reserve(faces.size()*2);
        for(u32 f=0;f<faces.size();++f){
            auto t=faces[f];
            auto edge=[&](u32 i,u32 j){
                i=alias[i];j=alias[j];
                if(i==j)return;
                u64 code=((u64)min(i,j)<<32)|max(i,j);
                auto r=known.try_emplace(code,(u32)lines.size());
                if(r.second)lines.push_back({i,j,f});
                else{
                    auto &old=lines[r.first->second];
                    if(old.g==NONE)old.g=f;
                    else if(old.f!=f&&old.g!=f){
                        r.first->second=(u32)lines.size();
                        lines.push_back({i,j,f});
                    }
                }
            };
            edge(t.i,t.j);edge(t.j,t.k);edge(t.k,t.i);
        }
    }
};
struct Pixel{float z=-1.e26f;u32 id=NONE;};
struct Tri{
    V p,e,f,n;
    u32 stamp=0;
    Tri(V a,V b,V c):p(a),e(b-a),f(c-a),n(e.cross(f)){}
};
struct Seg{u32 part,kind;double a,b,c,d;};
static_assert(sizeof(Seg)==40&&sizeof(Pixel)==8&&sizeof(P3)==12&&sizeof(F)==16);
struct Job{
    fs::path folder;
    vector<Item> items;
    map<u32,Mesh> meshes;
    vector<Pixel> buf;
    vector<int32_t> seen;
    vector<vector<u32>> grid;
    vector<Tri> faces;
    vector<V> v;
    vector<pair<double,double>> hide;
    ofstream dst;
    int W,H,nx,ny;
    double scale,x0,y0,shortest,threshold,bias;
    u32 section,tick=0;
    u64 count[6]={};
    Job(const char*dir,const char*view,const char*out):folder(dir),dst(out,ios::binary){
        ifstream f(view);
        double angle;size_t n;
        if(!dst||!(f>>W>>H>>scale>>x0>>y0>>shortest>>angle>>section>>n))
            throw runtime_error("Expected a valid view and output path");
        if(W<10||H<10||W>36000||H>36000||scale<=0||n<1||n>100000)throw runtime_error("Check dimensions");
        shortest*=scale;
        bias=.00015*scale;
        threshold=cos(angle*3.14159265358979323846/180);
        items.resize(n);
        for(Item &item:items){
            f>>item.mesh>>item.part;
            for(double&x:item.m)f>>x;
            if(!f)throw runtime_error("Unexpected end of view");
        }
        nx=(W+Block-1)/Block;ny=(H+Block-1)/Block;
        grid.resize(size_t(nx)*ny);
        buf.resize(size_t(W)*H);
    }
    void project(const Mesh &model,const Item&ob){
        v.resize(model.verts.size());
        for(size_t i=0;i<v.size();++i){
            V q=ob.transform(model.verts[i]);
            v[i]={(q.x-x0)*scale,(q.y-y0)*scale,q.z*scale};
        }
    }
    void raster(u32 fid,V p,V b,V c){
        const int x=max(0,(int)ceil(min({p.x,b.x,c.x}))),u=min(W-1,(int)floor(max({p.x,b.x,c.x})));
        if(u<x)return;
        const int y=max(0,(int)ceil(min({p.y,b.y,c.y}))),h=min(H-1,(int)floor(max({p.y,b.y,c.y})));
        if(h<y)return;
        const V e=b-p,f=c-p;
        double det=e.w(f);
        if(abs(det)<1e-10)return;
        const double sx=f.y/det,sy=-f.x/det,tx=-e.y/det,ty=e.x/det;
        double a=(x-p.x)*sx+(y-p.y)*sy,d=(x-p.x)*tx+(y-p.y)*ty;
        for(int j=y;j<=h;++j,a+=sy,d+=ty){
            double s=a,t=d;
            Pixel *row=buf.data()+j*W;
            for(int i=x;i<=u;++i,s+=sx,t+=tx){
                if(s< -1e-9||t< -1e-9||s+t>1.000000001)continue;
                auto&z=row[i];
                float r=float(p.z+e.z*s+f.z*t);
                if(r>z.z)z={r,fid};
            }
        }
    }
    void visibility(){
        u32 cursor=0;
        for(auto&ob:items){
            const Mesh&me=meshes.try_emplace(ob.mesh,folder,ob.mesh).first->second;
            project(me,ob);
            for(auto t:me.faces){
                if(t.i>=v.size()||t.j>=v.size()||t.k>=v.size())throw runtime_error("Face index out of range");
                raster(cursor++,v[t.i],v[t.j],v[t.k]);
            }
        }
        seen.assign(cursor,-1);
        u32 n=0;
        // Index only the triangles with at least one visible sample.
        for(int j=0;j<ny;++j)for(int i=0;i<nx;++i){
            const int j1=min((j+1)*Block,H),i1=min((i+1)*Block,W);
            auto &keys=grid[j*nx+i];
            u32 prev=NONE;
            for(int y=j*Block;y<j1;++y){
                const auto*row=buf.data()+y*W;
                for(int x=i*Block;x<i1;++x){
                    u32 id=row[x].id;
                    if(id==NONE||id==prev)continue;
                    if(seen[id]<0){seen[id]=-2;}
                    keys.push_back(id);prev=id;
                }
            }
            if(keys.size()>1){
                sort(keys.begin(),keys.end());
                keys.erase(unique(keys.begin(),keys.end()),keys.end());
            }
        }
        buf.clear();buf.shrink_to_fit();
        for(auto&k:seen)if(k==-2)k=n++;
        for(auto&ls:grid)for(auto&key:ls)key=(u32)seen[key];
        faces.reserve(n);
        cursor=0;
        for(auto&ob:items){
            const auto &me=meshes.at(ob.mesh);
            project(me,ob);
            for(auto&t:me.faces){
                if(seen[cursor++]>=0)faces.emplace_back(v[t.i],v[t.j],v[t.k]);
            }
        }
        cout<<"triangles="<<cursor<<" visible="<<n<<" samples="<<size_t(W)*H<<endl;
    }
    static bool trim(double a,double b,double&lo,double&hi){
        // Clip to a + t b >= 0.
        if(b>0)lo=max(lo,-a/b);
        else if(b<0)hi=min(hi,-a/b);
        else if(a<0)return false;
        return lo<hi-1.e-10;
    }
    inline void occlude(u32 k,V a,V d,double lo,double hi){
        auto &t=faces[k];
        if(t.stamp==tick)return;
        t.stamp=tick;
        V s=a-t.p;
        const double sign=t.n.z<0?-1:1;
        if(!trim(-sign*t.n.dot(s)-bias*abs(t.n.z),-sign*t.n.dot(d),lo,hi))return;
        const double A=sign*s.w(t.f),B=sign*d.w(t.f),C=sign*t.e.w(s),D=sign*t.e.w(d);
        if(!trim(A,B,lo,hi)||!trim(C,D,lo,hi)||!trim(abs(t.n.z)-A-C,-B-D,lo,hi))return;
        hide.emplace_back(lo,hi);
    }
    void emit(u32 ob,u32 kind,V a,V b,double len){
        if(len<shortest*(kind==1?.45:kind==2?.78:kind==3?1.:1.33))return;
        Seg s={ob,kind,x0+a.x/scale,y0+a.y/scale,x0+b.x/scale,y0+b.y/scale};
        dst.write((char*)&s,sizeof(s));++count[kind];
    }
    void stroke(u32 ob,u32 kind,V a,V b){
        V d=b-a;
        const double length=hypot(d.x,d.y);
        if(length<shortest*.45)return;
        double start=0,end=1;
        if(!trim(a.x,d.x,start,end)||!trim(a.y,d.y,start,end)||
           !trim(W-1-a.x,-d.x,start,end)||!trim(H-1-a.y,-d.y,start,end))return;
        if(length*(end-start)<shortest*.45)return;
        ++tick;hide.clear();
        // Walk tiles touched by the edge and a small collar around sample centres.
        int last=-1;
        const int divs=max(1,(int)ceil(max(abs(d.x),abs(d.y))*(end-start)/(Block*.7)));
        for(int p=0;p<=divs;++p){
            const double u=start+(end-start)*p/divs;
            const double x=a.x+u*d.x,y=a.y+u*d.y;
            int tx=int(x/Block),ty=int(y/Block);
            int code=ty*nx+tx;
            if(code==last&&p<divs)continue;
            last=code;
            for(int j=max(0,ty-1);j<=min(ty+1,ny-1);++j){
                for(int i=max(0,tx-1);i<=min(tx+1,nx-1);++i){
                    if(i!=tx||j!=ty){
                        const double gap=abs(d.x*(j*Block+Block*.5-a.y)-d.y*(i*Block+Block*.5-a.x));
                        if(gap>(abs(d.x)+abs(d.y))*(Block*.5+1.5))continue;
                    }
                    for(u32 k:grid[j*nx+i])occlude(k,a,d,start,end);
                }
            }
        }
        if(!hide.empty())sort(hide.begin(),hide.end());
        double cursor=start;
        // Collapse sub-millimetre slivers between coplanar occluding triangles.
        const double eps=.0001*scale;
        for(const auto&r:hide){
            if(r.first>cursor&&length*(r.first-cursor)>eps)
                emit(ob,kind,a+d*cursor,a+d*r.first,length*(r.first-cursor));
            cursor=max(cursor,r.second);
            if(cursor>=end)return;
        }
        if(cursor<end)emit(ob,kind,a+d*cursor,a+d*end,length*(end-cursor));
    }
    void lines(){
        u32 offset=0;
        for(auto&ob:items){
            Mesh &me=meshes.at(ob.mesh);
            bool active=false;
            for(u32 f=0;f<me.faces.size()&&!active;f++)active=seen[offset+f]>=0;
            if(active){
                me.edges();project(me,ob);
                for(const auto&e:me.lines){
                    if(seen[offset+e.f]<0&&(e.g==NONE||seen[offset+e.g]<0))continue;
                    auto t=me.faces[e.f];
                    auto s=e.g!=NONE?me.faces[e.g]:t;
                    if(e.g!=NONE&&t.mat==section&&s.mat==section)continue;
                    V a=v[e.i],b=v[e.j];
                    u32 kind=0;
                    if(t.mat==section||s.mat==section)kind=1;
                    else if(e.g==NONE)kind=2;
                    else{
                        V n=(v[t.j]-v[t.i]).cross(v[t.k]-v[t.i]);
                        V m=(v[s.j]-v[s.i]).cross(v[s.k]-v[s.i]);
                        auto other=[&](F q){
                            const V p=v[q.i]+v[q.j]+v[q.k]-a-b;
                            return (b-a).w(p-a);
                        };
                        // Opposite vertices on the same projected side make a silhouette.
                        // On opposite sides, retain only real folds and material boundaries.
                        if(other(t)*other(s)>=-1e-14)kind=2;
                        else if(abs(n.dot(m))<threshold*n.len()*m.len())kind=3;
                        else if(t.mat!=s.mat)kind=4;
                    }
                    if(kind)stroke(ob.part,kind,a,b);
                }
            }
            offset+=(u32)me.faces.size();
        }
        dst.close();
        if(!dst)throw runtime_error("Write error");
        cout<<"cut="<<count[1]<<" silhouette="<<count[2]<<" crease="<<count[3]<<" material="<<count[4]<<endl;
    }
};
int main(int argc,char**argv){
    if(argc!=4){cerr<<"visibility GEO VIEW OUTPUT"<<endl;return 2;}
    try{
        auto t=chrono::steady_clock::now();
        Job work(argv[1],argv[2],argv[3]);
        work.visibility();
        work.lines();
        cout<<"elapsed="<<chrono::duration<double>(chrono::steady_clock::now()-t).count()<<endl;
    }catch(const exception&err){cerr<<err.what()<<endl;return 1;}
}
