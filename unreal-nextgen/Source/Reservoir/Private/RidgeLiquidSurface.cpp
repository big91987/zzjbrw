#include "RidgeLiquidSurface.h"
#include "RidgeSpillway.h"

#include <algorithm>
#include <cmath>

namespace ridge {

void LiquidSurface::splat(Vec3f p,Vec3f v,float radius,float volume,float air,float flight,float thickness) {
    // The quadratic 3D kernel integrates to the water volume carried
    // by each marker. Accumulate attributes with the same weights.
    const float r=radius/dx, inv=1.f/(r*r);
    // Accumulate velocity in a freely falling frame. Two points on
    // the same undisturbed streamline must not generate turbulent
    // energy just because one was released a solver step earlier.
    v.z+=9.81f*std::max(flight,0.f);
    const float peak=(105.f/(32.f*3.14159265f))*volume/(radius*radius*radius);
    p=(p-origin)*(1.f/dx);
    const int left=std::max(1,int(p.x-r)), right=std::min(nx-2,int(p.x+r));
    if (right<left) return;
    for (int k=std::max(1,int(p.z-r));k<nz-1 && k<=p.z+r;++k) {
        const float z=k-p.z;
        for (int j=std::max(1,int(p.y-r));j<ny-1 && j<=p.y+r;++j) {
            const float y=j-p.y, h=1.f-(y*y+z*z)*inv;
            if (h<=0) continue;
            const int row=k*ny+j;
            auto& bounds=occupied[row];
            bounds.first=std::min(bounds.first,left);
            bounds.last=std::max(bounds.last,right);
            Node* start=field.data()+row*nx;
            for (int i=left;i<=right;++i) {
                const float x=i-p.x, a=h-x*x*inv;
                if (a<=0) continue;
                const float w=peak*a*a;
                Node& s=start[i];
                s.water+=w; s.flight+=flight*w;
                s.air+=w*air; s.thickness+=w*thickness;
                s.momentum=s.momentum+v*w;
                s.speedSquared+=v.dot(v)*w;
            }
        }
    }
}

void LiquidSurface::build(const Spillway& gate,float spacing) {
    vertices.clear();
    triangles.clear();
    if (gate.field().empty() || spacing<=0.f) return;
    const Vec3f size={gate.reach()+Spillway::apron+2.2f,gate.width()+1.6f,gate.height()+.92f};
    origin={-1.91f,-.5f*size.y,-.43f};
    const int x=1+int(std::ceil(size.x/spacing)), y=1+int(std::ceil(size.y/spacing)),
              z=1+int(std::ceil(size.z/spacing));
    if (nx!=x || ny!=y || nz!=z) {
        nx=x; ny=y; nz=z;
        field.assign(nx*ny*nz,{});
        occupied.assign(ny*nz,{nx,0});
    }
    else for (int j=0;j<int(occupied.size());++j) {
        auto& span=occupied[j];
        if (span.first<=span.last)
            std::fill(field.begin()+nx*j+span.first,field.begin()+nx*j+span.last+1,Node{});
        span={nx,0};
    }
    dx=spacing;
    const float tick=1.f/Spillway::hz;
    // The exposed free jet is at atmospheric pressure. Integrate gravity
    // exactly up to the receiving grid, subdividing each released volume
    // along its actual path, including changes in lateral velocity.
    for (int i=0;i<Spillway::lanes;++i) {
        auto location=[&](int row) {
            const auto a=gate.jet(i,row);
            return Vec3f{float(a.x-gate.landingX()),
                         float(a.y-gate.landingY()),a.height};
        };
        Vec3f a=location(-Spillway::lengthCells);
        auto previous=gate.jet(i,-Spillway::lengthCells);
        const float acrossStep=gate.width()/Spillway::lanes;
        const float approachStep=Spillway::apron/(Spillway::lengthCells*gate.speed());
        float oldFilm=previous.flow/(-previous.vx*acrossStep), oldAir=0.f;
        Vec3f oldAcross{0,acrossStep,0};
        for (int j=1-Spillway::lengthCells;j<=gate.landingRow()+1 && j<Spillway::rows;++j) {
            const Vec3f b=location(j);
            const auto& q=gate.field()[std::max(j,0)*Spillway::lanes+i];
            const auto parcel=gate.jet(i,j);
            const Vec3f d=b-a;
            const float length=std::sqrt(d.dot(d));
            const int cuts=std::max(1,int(std::ceil(length/(.90f*dx))));
            const float amount=.5f*(previous.flow+parcel.flow)*
                (j>0 ? tick : (Spillway::apron/Spillway::lengthCells)/(-.5f*(previous.vx+parcel.vx)));
            // Stretch a strip transversely too. Sampling only its centre
            // turns moderate lateral shear into gaps one lane wide.
            const int left=std::max(0,i-1),right=std::min(Spillway::lanes-1,i+1);
            const auto l=gate.jet(left,j), r=gate.jet(right,j);
            Vec3f across=Vec3f{float(r.x-l.x),float(r.y-l.y),r.height-l.height}*(1.f/(right-left));
            const Vec3f along=d.unit();
            across=across-along*across.dot(along);
            const float wet=std::clamp(1.f+q.film,.0f,1.f);
            across=across*wet;
            const float spread=std::sqrt(std::max(oldAcross.dot(oldAcross),across.dot(across)));
            const int parts=std::max(1,int(std::ceil(spread/(1.36f*dx))));
            const float film=std::min(.18f,j<0 ? parcel.flow/(-parcel.vx*acrossStep) : q.thickness);
            // Keep the unbroken core clear. Convert the entrained air
            // ratio to a depth-averaged fraction along the optical path.
            const float entrained=q.aeratedCover();
            const float air=(entrained/(1.f+entrained))*(q.mixedDepth/q.thickness);
            for (int s=0;s<cuts;++s) {
                const float f=(s+.5f)/cuts;
                const Vec3f p=a+d*f;
                if (p.z<=-.14f) continue;
                const Vec3f velocity={std::lerp(previous.vx,parcel.vx,f),
                                      std::lerp(previous.vy,parcel.vy,f),
                                      std::lerp(previous.vz,parcel.vz,f)};
                const Vec3f ribbon=oldAcross+(across-oldAcross)*f;
                const float depth=std::lerp(oldFilm,film,f);
                // A wide fixed support fills the air between stretched
                // ligaments. Span at least two cells even for thin rims,
                // widening the kernel only for deep flow on the apron.
                const float radius=std::max(1.43f*dx,.012f+.68f*depth);
                const float time=(j-1+f)*(j>0 ? tick : approachStep);
                for (int k=0;k<parts;++k) {
                    const float off=(k+.5f)/parts-.5f;
                    splat(p+ribbon*off,velocity,radius,amount/(cuts*parts),
                          std::lerp(oldAir,air,f),time,depth);
                }
            }
            a=b;
            previous=parcel;
            oldFilm=film;
            oldAir=air;
            oldAcross=across;
        }
    }
    // The receiving grid contributes to a single moving free surface
    // in plunge(). Meshing its markers again produces isolated blobs.
    extract();
}

void LiquidSurface::extract() {
    constexpr float iso=.205f;
    const int layer=nx*ny;
    const int corner[8]={0,1,nx,nx+1,layer,layer+1,layer+nx,layer+nx+1};
    constexpr int edges[12][2]={{0,1},{2,3},{4,5},{6,7},{0,2},{1,3},{4,6},{5,7},{0,4},{1,5},{2,6},{3,7}};
    for (int k=0;k<nz-1;++k) for (int j=0;j<ny-1;++j) {
        const int row=k*ny+j;
        int left=nx,right=0;
        for (int r:{row,row+1,row+ny,row+ny+1}) {
            left=std::min(left,occupied[r].first-1);
            right=std::max(right,occupied[r].last);
        }
        for (int i=left;i<=right;++i) {
            auto* cell=field.data()+row*nx+i;
            float level[8];
            int mask=0;
            for (int c=0;c<8;++c) {
                level[c]=cell[corner[c]].water-iso;
                mask|=int(level[c]>0)<<c;
            }
            if (!mask || mask==255) continue;
            Vec3f pos{};
            int count=0;
            for (const auto& edge:edges) {
                const int a=edge[0], b=edge[1];
                if (((mask>>a)^(mask>>b))&1) {
                    const float t=level[a]/(level[a]-level[b]);
                    const int axis=a^b;
                    pos=pos+Vec3f{(a&1)+(axis==1?t:0.f),((a>>1)&1)+(axis==2?t:0.f),
                                  (a>>2)+(axis==4?t:0.f)};
                    ++count;
                }
            }
            pos=origin+(Vec3f{float(i),float(j),float(k)}+pos*(1.f/count))*dx;
            Vec3f normal{};
            Node sum{};
            for (int c=0;c<8;++c) {
                const auto& s=cell[corner[c]];
                sum.water+=s.water; sum.air+=s.air;
                sum.thickness+=s.thickness; sum.flight+=s.flight;
                sum.momentum=sum.momentum+s.momentum;
                sum.speedSquared+=s.speedSquared;
                normal.x+=(c&1) ? -s.water : s.water;
                normal.y+=(c&2) ? -s.water : s.water;
                normal.z+=(c&4) ? -s.water : s.water;
            }
            const float inv=1.f/sum.water;
            cell->vertex=uint32_t(vertices.size());
            // Velocity variance distinguishes a coherent falling sheet
            // from intersecting ligaments. Use the local sheet thickness
            // as the length scale for the liquid Weber number.
            Vec3f velocity=sum.momentum*inv;
            const float variance=std::max(0.f,sum.speedSquared*inv-velocity.dot(velocity));
            const float weber=1000.f*(sum.thickness*inv)*variance/.072f;
            velocity.z-=9.81f*std::max(sum.flight*inv,0.f);
            vertices.push_back({pos,normal.unit(),velocity,sum.flight*inv,sum.thickness*inv,
                                sum.air*inv,weber/(1.f+weber)});
            // Each crossed lattice edge owns one quad between the four
            // adjacent cells. Negative offsets were visited earlier.
            auto quad=[&](int bit,int a,int b) {
                if (!((mask^(mask>>bit))&1)) return;
                if (mask&1) std::swap(a,b); // winding in Unreal coordinates
                const uint32_t v=cell->vertex, l=cell[-a].vertex,
                               r=cell[-b].vertex, d=cell[-a-b].vertex;
                triangles.insert(triangles.end(),{v,l,d,v,d,r});
            };
            quad(1,nx,layer);
            quad(2,layer,1);
            quad(4,1,nx);
        }
    }
}
}
