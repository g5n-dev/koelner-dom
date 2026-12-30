// Visible surface index for the 360 degree photographs. Inputs use original world transforms.
#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <map>
#include <vector>
#include <string>
#include <cstdio>
#include <zlib.h>
using namespace std;
using u32=uint32_t;
struct V{double x,y,z;
    V operator+(V a)const{return {x+a.x,y+a.y,z+a.z};}
    V operator-(V a)const{return {x-a.x,y-a.y,z-a.z};}
    V operator*(double r)const{return {x*r,y*r,z*r};}
};
struct V3{float x,y,z;};
struct Triangle{int a,b,c,m;};
struct Obj{
    int idx,mid;double m[12];V low,high,cent; 
    V tr(V3 p)const{
        auto f=[&](int j){return m[j]*p.x+m[j+1]*p.y+m[j+2]*p.z+m[j+3];};
        return {f(0),f(4),f(8)};
    }
};
struct Mesh{
    vector<V3> v;vector<Triangle> t;
    Mesh(int k){
       char s[256];snprintf(s,256,"geo/%04d.geo",k);ifstream f(s,ios::binary);assert(f.good());
       int h[4];f.read((char*)h,16);assert(h[0]==k);
       v.resize(h[1]);t.resize(h[2]);f.read((char*)v.data(),v.size()*sizeof(V3));f.read((char*)t.data(),t.size()*sizeof(Triangle));assert(f.good());
    }
};
template<int f>inline V project(V p){
    if constexpr(f==0)return {-p.y,-p.z,p.x};
    if constexpr(f==1)return {p.y,-p.z,-p.x};
    if constexpr(f==2)return {p.x,-p.z,p.y};
    if constexpr(f==3)return {-p.x,-p.z,-p.y};
    if constexpr(f==4)return {-p.y,p.x,p.z};
    if constexpr(f==5)return {-p.y,-p.x,-p.z};
}
struct ZP{float iz;u32 code;};
constexpr double Clip=.016;
struct Cube{
    int n;V pos;vector<ZP>buf;
    vector<Obj>obs;
    map<int,Mesh>meshes;
    vector<int> active;
    long long int count=0;
    Cube(istream& input,int nn):n(nn){
        int m;input>>m;assert(m>0&&m<2048);obs.resize(m);
        for(auto&o:obs){
            input>>o.idx>>o.mid;
            assert(o.idx>0&&o.idx<2048);
            for(double &v:o.m)input>>v;
            for(V*a:{&o.low,&o.high})input>>a->x>>a->y>>a->z;
            o.cent=(o.low+o.high)*.5;
        }
        assert(input.good());
        buf.resize(6*n*n);
    }
    void reset(V p){
        pos=p;fill(buf.begin(),buf.end(),ZP{0,0});count=0;
    }
    inline V pr(V p)const{
        double t=1./p.z;
        return {(p.x*t+1)*n*.5-.5,(p.y*t+1)*n*.5-.5,t};
    }
    static inline int out(V p){
        return (p.z<Clip?16:0)|(p.x< -p.z?1:0)|(p.x>p.z?2:0)|(p.y< -p.z?4:0)|(p.y>p.z?8:0);
    }
    inline void tri(ZP*base,V a,V b,V c,u32 key){
        int x0=max(0,(int)ceil(min({a.x,b.x,c.x}))),x1=min(n-1,(int)floor(max({a.x,b.x,c.x})));
        if (x0>x1) return;
        int y0=max(0,(int)ceil(min({a.y,b.y,c.y}))),y1=min(n-1,(int)floor(max({a.y,b.y,c.y})));
        if(y0>y1)return;
        V u=b-a,v=c-a;
        double det=u.x*v.y-u.y*v.x;
        if(abs(det)<1.e-10)return;
        double inv=1./det;
        double tx=v.y*inv,ty=-v.x*inv;
        double sx=-u.y*inv,sy=u.x*inv;
        double tt=tx*(x0-a.x)+ty*(y0-a.y),ss=sx*(x0-a.x)+sy*(y0-a.y);
        const double eps=1.e-9;
        for(int j=y0;j<=y1;j++,tt+=ty,ss+=sy){
            double t=tt,s=ss;
            for(int i=x0;i<=x1;i++,t+=tx,s+=sx){
                if(t< -eps||s< -eps||s+t>1+eps)continue;
                float z=(float)(a.z+u.z*t+v.z*s);
                auto &p=base[j*n+i];if(z>p.iz){p={z,key};}
            }
        }
    }
    void cliptri(ZP*base,V a,V b,V c,u32 key){
        V v[4]={a,b,c,a},p[5];int m=0;
        for(int j=0;j<3;j++){
            V x=v[j],y=v[j+1];
            if(x.z>=Clip)p[m++]=pr(x);
            if((x.z>=Clip)!=(y.z>=Clip))p[m++]=pr(x+(y-x)*((Clip-x.z)/(y.z-x.z)));
        }
        for(int j=2;j<m;j++)tri(base,p[0],p[j-1],p[j],key);
    }
    struct CP{V p,r;int mask;};
    vector<CP> pts;
    template<int f>void face(const Obj& o, const vector<V>& all, const vector<Triangle>& fs){
        V c=project<f>(o.cent-pos),d=project<f>((o.high-o.low)*.5);
        double e=c.z+abs(d.z)+.002;
        if(e<Clip||abs(c.x)-abs(d.x)>e||abs(c.y)-abs(d.y)>e)return;
        ZP*base=buf.data()+f*n*n;pts.resize(all.size());
        for(int i=0;i<(int)all.size();i++){
            V vec=project<f>(all[i]);int mask=out(vec);pts[i].mask=mask;pts[i].p=vec;
            if(!(mask&16))pts[i].r=pr(vec);
        }
        for(const auto&t:fs){
            const CP&a=pts[t.a];const CP&b=pts[t.b];const CP&c0=pts[t.c];
            if(a.mask&b.mask&c0.mask)continue;
            u32 key=o.idx+(t.m<<11);
            if((a.mask|b.mask|c0.mask)&16)cliptri(base,a.p,b.p,c0.p,key);
            else tri(base,a.r,b.r,c0.r,key);
        }
    }
    void build(){
        vector<V> all;
        // Every frame is read from the actual visibility schedule, including replacements.
        for(int j:active){
            const Obj&o=obs[j];
            auto it=meshes.try_emplace(o.mid,o.mid);
            const Mesh &me=it.first->second;
            all.resize(me.v.size());count+=me.t.size();
            for(size_t i=0;i<me.v.size();i++)all[i]=o.tr(me.v[i])-pos;
            face<0>(o,all,me.t);face<1>(o,all,me.t);face<2>(o,all,me.t);
            face<3>(o,all,me.t);face<4>(o,all,me.t);face<5>(o,all,me.t);
        }
    }
    void save(string fn,int mode){
        const int M=6*n*n;
        vector<uint8_t>v(M*4);int m=0;
        vector<int>total(2048);
        for(int i=0;i<M;i++){
            const auto&q=buf[i];
            const int r=i%n;
            const int id=q.code&2047,mat=(q.code>>11)&255;
            int z=q.iz>0?clamp((int)lround((7.-log2(q.iz))*512.),1,8191):0;
            if(q.iz>0)m++;
            total[id]++;
            u32 key=id|(mat<<11)|(z<<19);
            if(mode==0){memcpy(v.data()+4*i,&key,4);continue;}
            // Four byte planes, reversible horizontal differences. Depth includes 13-bit log2.
            v[i]=(id&255);
            v[M+i]=((id>>8)&7)|((z>>8)<<3);
            v[M*2+i]=mat;
            v[M*3+i]=z&255;
            (void)r;
        }
        ofstream out(fn,ios::binary);assert(out.good());
        size_t len=v.size();
        if(mode){
            if(mode>=2){
                for(int i=(int)v.size()-1;i>0;i--)if(i%n){
                    v[i]=(uint8_t)(v[i]-v[i-1]);
                }
            }
            uLongf size=compressBound(v.size());vector<uint8_t> b(size);
            int ok=compress2(b.data(),&size,v.data(),v.size(),4);
            assert(ok==Z_OK);out.write((char*)b.data(),size);len=size;
        }else out.write((char*)v.data(),v.size());
        assert(out.good());out.close();
        cout<<" "<<fn<<" tris="<<count<<" objects="<<count_if(total.begin()+1,total.end(),[](int x){return x>0;})<<" cover="<<(100.*m/M)<<"% bytes="<<len;
    }
};
int main(int argc,char**argv){
    if(argc<4)return 2;
    ifstream in(argv[1]);assert(in.good());
    int mode=atoi(argv[2]);Cube c(in,atoi(argv[3]));
    string name;int cnt;V p;
    while(in>>name>>p.x>>p.y>>p.z>>cnt){
       auto t=chrono::steady_clock::now();c.reset(p);
       c.active.resize(cnt);for(int&x:c.active)in>>x;
       assert(in.good());
       c.build();c.save(name,mode);
       cout<<" seconds="<<chrono::duration<double>(chrono::steady_clock::now()-t).count()<<endl;
    }
}

