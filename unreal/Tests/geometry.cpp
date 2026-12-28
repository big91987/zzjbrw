#include "ReservoirStreams.h"

#include <fstream>
#include <iostream>
#include <string>

using namespace ridge;
static bool load(std::vector<uint8_t>& buffer,const std::string& path) {
    std::ifstream file(path,std::ios::binary|std::ios::ate);
    if (!file || file.tellg()<=0 || file.tellg()>1024*1024*1024) return false;
    buffer.resize(size_t(file.tellg()));
    file.seekg(0);
    return bool(file.read(reinterpret_cast<char*>(buffer.data()),std::streamsize(buffer.size())));
}

int main(int argc,char** argv) {
    if (argc!=3) return 2;
    std::vector<uint8_t> geo,poses;
    if (!load(geo,std::string(argv[1])+"/geometry.bin") || !load(poses,std::string(argv[2])+"/placements.bin")) return 3;
    Blob raw{geo.data(),geo.size()}, instances{poses.data(),poses.size()};
    size_t bytes=0,end=0,vertices=0,triangles=0,count;
    if (!(std::cin>>count)) return 4;
    for(size_t i=0;i<count;++i) {
        std::string label;
        size_t start,n,parts;
        if (!(std::cin>>label>>start>>n>>parts) || !parts || n>100000) return 5;
        if (n && (start!=end || !instances.fits(start,n*sizeof(Matrix)))) return 6;
        for(size_t j=0;j<n;++j) {
            Matrix m=instances.get<Matrix>(end);
            float det=m.x.dot(m.y.cross(m.z));
            const Vec3f probe{1.03f,2.712f,-4.711f};
            const Vec3f delta=m.unreal().point(probe.cm()) - m.point(probe).cm();
            if (delta.dot(delta)>.0025f) return 13;
            if (!std::isfinite(det+m.p.x+m.p.y+m.p.z) || std::abs(det)<1.e-7f) {
                std::cerr<<"bad placement "<<label<<' '<<j<<'\n';return 7;
            }
            end+=sizeof(Matrix);
        }
        while(parts--) {
            Surface s{raw};
            if (!(std::cin>>s.start>>s.count>>s.indices) || !s.valid() || s.start!=bytes) return 8;
            for(size_t j=0;j<s.count;++j) {
                const Vec3f p=s.vertex(j).cm(), a=s.normal(j).axes();
                auto u=s.uv(j),v=s.uv2(j);
                auto c=s.color(j);
                if (!std::isfinite(p.x+p.y+p.z+a.x+a.y+a.z+u.x+u.y+v.x+v.y+c.r+c.g+c.b+c.a)
                    || std::abs(a.dot(a)-1.f)>.05f) {
                    std::cerr<<"bad vertex "<<label<<' '<<j<<'\n';return 9;
                }
            }
            for(size_t j=0;j<s.indices;++j) if(s.index(j)>=s.count) return 10;
            if (label=="Watershed" || label=="Lake") {
                // The handedness change inverts the order of each triangle.
                for (size_t j=0;j<s.indices;j+=3) {
                    Vec3f a=s.vertex(s.unrealIndex(j)).cm();
                    Vec3f b=s.vertex(s.unrealIndex(j+1)).cm();
                    Vec3f c=s.vertex(s.unrealIndex(j+2)).cm();
                    if ((b-a).cross(c-a).z>0.f) return 11;
                }
            }
            bytes+=s.count*56+s.indices*4;
            triangles+=s.indices/3;
            vertices+=s.count;
        }
    }
    if (end!=instances.size || bytes!=raw.size) return 12;
    std::cout<<"GEOMETRY models="<<count<<" vertices="<<vertices<<" triangles="<<triangles
             <<" transforms="<<end/sizeof(Matrix)<<" errors=0\n";
}
