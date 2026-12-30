// Reindex source meshes with 16 bit component positions in the local bounding box.
// The full level only drops degenerate triangles. The drag level uses a metric grid.
// Every face keeps the original material. UV seams remain split in both levels.
#include <cstdio>
#include <cstdlib>
#include <cassert>
#include <algorithm>
#include <array>
#include <vector>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <string>
#include <unordered_map>
#include <unordered_set>
using namespace std;
struct V{float p[3];};
struct T{uint32_t idx[3],mat;};
struct U{float u,v;};
struct Q{uint16_t q[6];bool operator==(const Q&o)const{return !memcmp(q,o.q,sizeof(q));}};
struct H{size_t operator()(const Q &p)const{uint64_t x=0x1e39e7a01fa76521ULL;for(auto i:p.q)x=(x^i)*0x01000193;return x^(x>>27);}};
struct GI{uint32_t k[3];bool operator==(const GI&o)const{return !memcmp(k,o.k,sizeof(k));}};
struct HG{size_t operator()(const GI&t)const{return t.k[0]*(uint64_t)14615016341 ^t.k[1]*(uint64_t)10381222357^ t.k[2]*(uint64_t)2938384637;}};
struct Data{
 vector<unsigned char> dst;
 void varint(uint32_t v){if(v<128){dst.push_back(v);return;}while(v>=128){dst.push_back(128|(v&127));v>>=7;}dst.push_back(v);}
 void msg(int d){varint(d>=0 ? d*2 : (-d)*2-1);}
 void w32(uint32_t v){for(int i=0;i<4;i++)dst.push_back((uint8_t)(v>>(i*8)));}
};
int main(int argc,char**argv){
    if(argc!=4 || strlen(argv[1])!=1 || !strchr("dqf",argv[1][0])) return 2;
    double grid=atof(argv[2]);
    int n=atoi(argv[3]);
    if(n<1 || n>10000 || grid<0 || !isfinite(grid))return 2;
    long long inT=0,outT=0,totV=0,bytes=0;
    for(int index=0;index<n;index++){
        char fn[256];snprintf(fn,256,"geo/%04d.geo",index);
        FILE*f=fopen(fn,"rb");if(!f){perror(fn);return 2;}
        uint32_t hdr[4];if(4!=fread(hdr,4,4,f) || hdr[0]!=index)return 3;
        int nv=hdr[1],nt=hdr[2],uv=hdr[3];inT+=nt;
        vector<V> v(nv);vector<T> t(nt);vector<U> tex(nv);
        if(nv!=fread(v.data(),sizeof(V),nv,f) || nt!=fread(t.data(),sizeof(T),nt,f)) return 3;
        if(uv && nv!=fread(tex.data(),sizeof(U),nv,f))return 3;
        fclose(f);
        double bb[3]={1e9,1e9,1e9},end[3]={-1e9,-1e9,-1e9};
        for(auto&p:v)for(int i=0;i<3;i++){bb[i]=min(bb[i],(double)p.p[i]);end[i]=max(end[i],(double)p.p[i]);}
        double size=0;for(int i=0;i<3;i++){end[i]=max(1e-6,end[i]-bb[i]);size=max(size,end[i]);}
        double cell=min(grid,size/8.5);
        if(nt<110 || (index>=591 && index<624))cell=0;
        int lanes=uv?6:4;
        vector<Q> q(nv),w(nv);
        for(int i=0;i<nv;i++){
            for(int j=0;j<3;j++){
                q[i].q[j]=uint16_t(lround(65535*(v[i].p[j]-bb[j])/end[j]));
                if(cell>0)w[i].q[j]=uint16_t(min(65535.,floor((v[i].p[j]-bb[j])/cell+.499)));
                else w[i].q[j]=q[i].q[j];
            }
            if(uv){
                q[i].q[4]=w[i].q[4]=uint16_t(lround(clamp(tex[i].u,0.f,1.f)*65535));
                q[i].q[5]=w[i].q[5]=uint16_t(lround(clamp(tex[i].v,0.f,1.f)*65535));
            }
        }
        unordered_map<Q,uint32_t,H> ids;ids.reserve(nv);
        vector<Q> vs;vs.reserve(nv);
        vector<GI> tri;
        unordered_set<GI,HG> dedup;
        vector<array<double,4>> sum;
        vector<int> ref(nv,-1);vector<uint32_t>mat(nv,-1);
        for(auto& face:t){
            GI a;
            for(int j=0;j<3;j++){
                int k=face.idx[j];assert(k>=0&&k<nv);
                if(face.mat!=mat[k]){
                    Q u=w[k];u.q[3]=face.mat;
                    auto ins=ids.emplace(u,(uint32_t)vs.size());
                    mat[k]=face.mat;ref[k]=ins.first->second;
                    if(ins.second){auto orig=q[k];orig.q[3]=face.mat;vs.push_back(orig);if(cell>0)sum.push_back({0,0,0,0});}
                    if(cell>0){
                        auto& s=sum[ref[k]];
                        for(int r=0;r<3;r++)s[r]+=q[k].q[r];s[3]+=1.;
                    }
                }
                a.k[j]=ref[k];
            }
            if(a.k[0]==a.k[1]||a.k[1]==a.k[2]||a.k[2]==a.k[0])continue;
            if(cell>0){
                GI b=a;
                sort(b.k,b.k+3);
                if(!dedup.insert(b).second)continue;
            }
            tri.push_back(a);
        }
        if(cell>0)for(int i=0;i<vs.size();i++)for(int j=0;j<3;j++)vs[i].q[j]=uint16_t(lround(sum[i][j]/sum[i][3]));
        // Generate compact vertex and index streams together in order of first use.
        vector<int> compact(vs.size(),-1);
        vector<Q> ordered;
        Data body;int prev=0;
        for(auto&a:tri)for(int v0:a.k){
            int& k=compact[v0];
            if(k==-1){k=ordered.size();ordered.push_back(vs[v0]);}
            body.msg(k-prev);prev=k;
        }
        Data d;d.w32(index);d.w32(ordered.size());d.w32(tri.size());d.w32(lanes);d.w32(body.dst.size());
        int len=(int)ordered.size();
        for(int j=0;j<lanes;j++){
            int last=0;size_t off=d.dst.size();
            d.dst.resize(off+len*2);
            for(int i=0;i<len;i++){
                int v=ordered[i].q[j];
                uint16_t diff=uint16_t(v-last);last=v;
                d.dst[off+i]=diff&255;
                d.dst[off+i+len]=diff>>8;
            }
        }
        snprintf(fn,256,"interact/bin/%s%04d.dat",argv[1],index);
        f=fopen(fn,"wb");if(!f)return 4;
        fwrite(d.dst.data(),1,d.dst.size(),f);
        fwrite(body.dst.data(),1,body.dst.size(),f);
        fclose(f);
        printf("%d %d %d %zu %zu\n",index,lanes,len,tri.size(),d.dst.size()+body.dst.size());
        bytes+=d.dst.size()+body.dst.size();outT+=tri.size();totV+=len;
    }
    fprintf(stderr,"%.4g m grid: %lld triangles to %lld, %lld vertices, %lld bytes\n",grid,inT,outT,totV,bytes);
}
