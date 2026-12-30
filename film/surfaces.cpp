// SPDX-License-Identifier: GPL-3.0-or-later
// Perspective surface register for the film companion. No images are used as inputs.
//   c++ -O3 -std=c++17 surfaces.cpp -o surfaces
//   ./surfaces path/to/standard
// Reads register.py's matrices.txt and geo/*.bin. Writes depth/object/material bytes
// for each camera. Compression and cross-checks are handled by pack.py.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <iomanip>
#include <vector>
#include <map>
#include <cstdio>
#include <string>
#include <stdexcept>
#include <numeric>
using namespace std;
namespace fs=std::filesystem;
using u32=uint32_t;
struct V {
    double x,y,z;
    V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    V operator*(double d)const{return {x*d,y*d,z*d};}
};
struct Position {float x,y,z;};
struct Triangle {int32_t a,b,c,m;};
struct Model {
    vector<Position> vertices;
    vector<Triangle> triangles;
    Position lo{1e20f,1e20f,1e20f},hi{-1e20f,-1e20f,-1e20f};
    Model(const fs::path &dir,int id) {
        char name[48];snprintf(name,sizeof(name),"%04d.bin",id);
        ifstream in(dir/"geo"/name,ios::binary);
        int32_t d[4];
        if(!in.read((char*)d,16)||d[0]!=id||d[1]<1||d[2]<1||d[1]>30000000||d[2]>60000000)
            throw runtime_error("Invalid geo header");
        vertices.resize(d[1]);triangles.resize(d[2]);
        static_assert(sizeof(Position)==12 && sizeof(Triangle)==16);
        in.read((char*)vertices.data(),vertices.size()*sizeof(Position));
        in.read((char*)triangles.data(),triangles.size()*sizeof(Triangle));
        if(!in)throw runtime_error("Incomplete geometry");
        for(auto v:vertices) {
            lo.x=min(lo.x,v.x);lo.y=min(lo.y,v.y);lo.z=min(lo.z,v.z);
            hi.x=max(hi.x,v.x);hi.y=max(hi.y,v.y);hi.z=max(hi.z,v.z);
        }
        for(auto q:triangles){
            if(min({q.a,q.b,q.c,q.m})<0||max({q.a,q.b,q.c})>=d[1]||q.m>=256)
                throw runtime_error("Index out of bounds in mesh "+to_string(id));
        }
    }
};
struct Transform {
    double m[12];
    V map(Position p)const{
        auto row=[&](int z){return m[z]*p.x+m[z+1]*p.y+m[z+2]*p.z+m[z+3];};
        return {row(0),row(4),row(8)};
    }
};
struct Cut {double rz=0;u32 data=0;};
struct Coords {V clip,pix;int outside=0;};
class Raster {
    int W,H;
    double near=0.,far=0.;
    vector<Cut> img;
    vector<Coords> projected;
    map<int,Model> models;
    fs::path root;
    long long total=0;
    inline int mask(V v)const{
        return int(v.x< -v.z)|int(v.x>v.z)<<1|int(v.y< -v.z)<<2|int(v.y>v.z)<<3|
               int(v.z<near)<<4|int(v.z>far)<<5;
    }
    inline V screen(V p)const{
        const double t=1./p.z;
        return {(.5+.5*p.x*t)*W-.5,(.5-.5*p.y*t)*H-.5,t};
    }
    inline void fill_triangle(V a,V b,V c,u32 key){
        const int x0=int(ceil(max(0.,min({a.x,b.x,c.x}))));
        const int x1=int(floor(min(W-1.,max({a.x,b.x,c.x}))));
        if(x0>x1)return;
        const int y0=int(ceil(max(0.,min({a.y,b.y,c.y}))));
        const int y1=int(floor(min(H-1.,max({a.y,b.y,c.y}))));
        if(y0>y1)return;
        const V u=b-a,v=c-a;
        const double d=u.x*v.y-u.y*v.x;
        if(abs(d)<1.e-11)return;
        const double inv=1./d;
        const double ux=v.y*inv,uy=-v.x*inv;
        const double vx=-u.y*inv,vy=u.x*inv;
        double u0=ux*(x0-a.x)+uy*(y0-a.y),v0=vx*(x0-a.x)+vy*(y0-a.y);
        constexpr double EPS=2e-10;
        for(int y=y0;y<=y1;y++,u0+=uy,v0+=vy){
            Cut *row=img.data()+size_t(y)*W;
            double p=u0,q=v0;
            for(int x=x0;x<=x1;x++,p+=ux,q+=vx){
                if(p< -EPS||q< -EPS||p+q>1.+EPS)continue;
                double iz=a.z+p*u.z+q*v.z;
                if(iz>row[x].rz)row[x]={iz,key};
            }
        }
    }
    static int clip(V *s,int n,V *dest,double plane,bool front){
        int k=0;
        for(int i=0;i<n;i++){
            V a=s[i],b=s[(i+1)%n];
            bool ia=front?a.z>=plane:a.z<=plane,ib=front?b.z>=plane:b.z<=plane;
            if(ia)dest[k++]=a;
            if(ia!=ib)dest[k++]=a+(b-a)*((plane-a.z)/(b.z-a.z));
        }
        return k;
    }
    void part_triangle(V a,V b,V c,u32 key){
        V v[8]={a,b,c},w[8];
        int m=clip(v,3,w,near,true);
        m=clip(w,m,v,far,false);
        for(int i=0;i<m;i++)v[i]=screen(v[i]);
        for(int i=2;i<m;i++)fill_triangle(v[0],v[i-1],v[i],key);
    }
    void draw(int slot,int mesh,const Transform &T){
        const Model &d=models.try_emplace(mesh,root,mesh).first->second;
        auto a=d.lo,b=d.hi;
        int all=63;
        for(int i=0;i<8;i++)
            all&=mask(T.map({i&1?a.x:b.x,i&2?a.y:b.y,i&4?a.z:b.z}));
        if(all)return;
        total+=d.triangles.size();
        projected.resize(d.vertices.size());
        for(size_t i=0;i<d.vertices.size();i++){
            auto &v=projected[i];
            v.clip=T.map(d.vertices[i]);
            v.outside=mask(v.clip);
            if(!(v.outside&48))v.pix=screen(v.clip);
        }
        for(const auto &t:d.triangles){
            const Coords &a=projected[t.a],&b=projected[t.b],&c=projected[t.c];
            if(a.outside&b.outside&c.outside)continue;
            u32 key=slot|(u32(t.m)<<11);
            if((a.outside|b.outside|c.outside)&48)part_triangle(a.clip,b.clip,c.clip,key);
            else fill_triangle(a.pix,b.pix,c.pix,key);
        }
    }
    void save(const string &name){
        ofstream out(root/"maps"/(name+".raw"),ios::binary);
        size_t n=img.size(),active=0;
        vector<unsigned char> buf(n*5);
        // ID is local to the shot, one-based. Zero denotes open sky. Depth is
        // measured along camera -Z, logarithmic, 1/3072 octave, up to 8192 m.
        for(size_t i=0;i<n;i++){
            auto s=img[i];
            if(!s.data)continue;
            active++;
            unsigned z=unsigned(clamp(lround((7.-log2(s.rz))*3072.),1L,65535L));
            buf[i]=s.data&255;
            buf[n+i]=(s.data>>8)&7;
            buf[2*n+i]=(s.data>>11)&255;
            buf[3*n+i]=z>>8;
            buf[4*n+i]=z&255;
        }
        out.write((char*)buf.data(),buf.size());
        if(!out)throw runtime_error("Could not save "+name);
        cout<<name<<" candidate triangles "<<total<<" pixels "<<active<<endl;
    }
public:
    Raster(int w,int h,const fs::path &dir):W(w),H(h),img(size_t(w)*h),root(dir){}
    void run(istream &in){
        string name; int N;
        fs::create_directories(root/"maps");
        while(in>>name>>N>>near>>far){
            if(name.size()!=3||(name[0]!='A'&&name[0]!='H')||!isdigit(name[1])||!isdigit(name[2])
             || N<1||N>2047||near<.001||far<near||far>8192.)throw runtime_error("Invalid shot");
            fill(img.begin(),img.end(),Cut{});
            total=0;
            for(int j=1;j<=N;j++){
                int id;
                Transform T;
                in>>id;
                for(auto &v:T.m)in>>v;
                if(!in||id<0||id>9999)throw runtime_error("Invalid matrix record");
                draw(j,id,T);
            }
            save(name);
        }
        if(!in.eof())throw runtime_error("Broken register");
    }
};
int main(int argc,char **argv){
    try{
        if(argc!=2)throw runtime_error("Specify a register directory");
        fs::path path=fs::u8path(argv[1]);
        ifstream in(path/"matrices.txt");
        int w,h;
        if(!(in>>w>>h)||w<16||h<9||w>8192||9*w!=h*16)throw runtime_error("Invalid frame size");
        Raster r(w,h,path);
        r.run(in);return 0;
    }catch(const exception &e){
        cerr<<e.what()<<'\n';return 2;
    }
}
