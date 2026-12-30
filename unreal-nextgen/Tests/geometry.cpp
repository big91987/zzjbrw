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
            std::string material;
            if (!(std::cin>>s.start>>s.count>>s.indices>>material) || !s.valid() || s.start!=bytes) return 8;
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
            if (material=="Grass") {
                // Vertex G drives wind from the anchored base, B is arc length
                // for the optical detail. Check the exported mesh, including
                // small shoots, without assuming a particular plant count.
                size_t roots=0, tips=0;
                for (size_t j=0;j<s.count;++j) {
                    auto v=s.vertex(j);
                    auto uv=s.uv(j), foot=s.uv2(j);
                    auto tint=s.color(j);
                    float height=v.y;
                    if (uv.y>.999f) {
                        ++tips;
                        const Vec3f chord=v-Vec3f{foot.x,0.f,foot.y};
                        if (std::abs(uv.x-.5f)>.001f || chord.dot(chord)>tint.b*tint.b+.0001f) {
                            std::cerr<<"inconsistent grass tip "<<label<<' '<<j<<'\n';
                            return 15;
                        }
                    } else {
                        // A twisting leaf has edges at different heights. Both
                        // must bend with the midrib or wind stretches the leaf.
                        if (j+1>=s.count || uv.x!=0.f || s.uv(j+1).x!=1.f ||
                            s.uv(j+1).y!=uv.y || s.color(j+1).g!=tint.g) {
                            std::cerr<<"mismatched blade edges "<<label<<' '<<j<<'\n';
                            return 16;
                        }
                        height=.5f*(v.y+s.vertex(j+1).y);
                        ++j;
                        if (uv.y<.001f) ++roots;
                    }
                    if (tint.b<=0 || std::abs(tint.g-std::max(height,0.f))>.0001f ||
                        (uv.y<.001f && tint.g>0.f)) {
                        std::cerr<<"invalid blade length or anchor "<<label<<' '<<j<<'\n';
                        return 16;
                    }
                }
                if (!tips || roots!=tips) return 17;
            }
            if (material=="Armor" || material=="Grass") {
                // A complete UV array can still collapse a plate to one texel
                // or a whole blade to a line. Weight faces by physical area.
                double area=0., mapped=0.;
                for (size_t j=0;j<s.indices;j+=3) {
                    const auto a=s.index(j), b=s.index(j+1), c=s.index(j+2);
                    const auto n=(s.vertex(b)-s.vertex(a)).cross(s.vertex(c)-s.vertex(a));
                    const double weight=std::sqrt(n.dot(n));
                    const auto u=s.uv(a), v=s.uv(b), w=s.uv(c);
                    area+=weight;
                    const double uvArea=(v.x-u.x)*(w.y-u.y)-(w.x-u.x)*(v.y-u.y);
                    if (std::abs(uvArea)>1.e-5*weight) mapped+=weight;
                }
                if (area<=0 || mapped<.99*area) {
                    std::cerr<<"collapsed UVs on "<<label<<" "<<material<<" (area "<<mapped<<" / "<<area<<")\n";
                    return 14;
                }
            }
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
