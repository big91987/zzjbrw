#include "RidgePlunge.h"

#include <algorithm>
#include <cmath>

namespace ridge {
namespace {
// Face values are gathered with precisely the same weights used to
// transfer particle momentum. Positions here are in grid coordinates.
template<class F>
inline void stencil(Vec3f p,int nx,int layer,F&& apply) {
    const int i=int(p.x),j=int(p.y),k=int(p.z);
    const float x=p.x-i, y=p.y-j, z=p.z-k;
    const int a=k*layer+j*nx+i;
    const float ll=(1-x)*(1-y), rl=x*(1-y), lh=(1-x)*y, rh=x*y;
    apply(a,ll*(1-z)); apply(a+1,rl*(1-z));
    apply(a+nx,lh*(1-z)); apply(a+nx+1,rh*(1-z));
    apply(a+layer,ll*z); apply(a+layer+1,rl*z);
    apply(a+layer+nx,lh*z); apply(a+layer+nx+1,rh*z);
}
constexpr Vec3f offsets[]={{0.f,.5f,.5f},{.5f,0.f,.5f},{.5f,.5f,0.f}};
}

void PlungePool::reset(float width,const std::function<float(float,float)>& bedDepth) {
    ny=2*int(std::ceil(.5f*width/dx))+12;
    layer=nx*ny;
    origin={-outlet*dx,-.5f*ny*dx,0};
    bottom.assign(layer,0);
    depth=1;
    int capacity=0;
    // Resolve at most the upper 1.2 m of the mixing layer. Sample the
    // same submerged terrain and outcrops as the lake, in local metres.
    for (int j=1;j<ny-1;++j) for (int i=1;i<nx-1;++i) {
        const float h=bedDepth(origin.x+(i+.5f)*dx,origin.y+(j+.5f)*dx);
        const int waterCells=int(std::round(std::clamp(h/dx,-6.f,12.f)));
        bottom[j*nx+i]=waterCells;
        depth=std::max(depth,waterCells);
        capacity+=std::max(0,waterCells);
    }
    nz=depth+15;
    origin.z=-(depth+1)*dx;
    for (int n=0;n<layer;++n) {
        const bool wall=n<nx || n>=layer-nx || n%nx==0 || n%nx==nx-1;
        bottom[n]=wall ? nz : depth+1-bottom[n];
    }
    pending=0; passed=0;
    divergenceBefore=divergenceAfter=0;
    cells.assign(layer*nz,{});
    for (auto& a:faces) a.resize(cells.size());
    for (auto& b:blocked) b.clear();
    liquid.clear();
    liquid.reserve(4*capacity);
    for (int j=1;j<ny-1;++j) for (int i=1;i<nx-1;++i) {
        const int col=j*nx+i;
        for (int k=bottom[col];k<nz-1;++k) {
            const int n=k*layer+col;
            // Fixed Neumann faces, including the vertical sides of bed
            // steps. The low-X face is the open discharge boundary.
            const bool left=k<bottom[col-1],right=k<bottom[col+1];
            const bool front=k<bottom[col-nx],back=k<bottom[col+nx];
            const bool base=k==bottom[col];
            cells[n].diagonal=1.f/(6-left-right-front-back-base);
            if (left && i!=1) blocked[0].push_back(n);
            if (right) blocked[0].push_back(n+1);
            if (front) blocked[1].push_back(n);
            if (back) blocked[1].push_back(n+nx);
            if (base) blocked[2].push_back(n);
            if (k>depth) continue;
            // Four equal-volume markers per cell, in alternating tetrahedra.
            for (int m=0;m<4;++m) {
                const float x=.25f+.5f*(m&1), y=.25f+.5f*(m>>1);
                const float z=.25f+.5f*((i+j+k+m+(m>>1))&1);
                liquid.push_back({origin+Vec3f{i+x,j+y,k+z}*dx,{},0});
            }
        }
    }
}

int PlungePool::column(Vec3f p) const {
    // Floor the signed local position before adding the grid offset.
    // In single precision a point just below zero otherwise rounds onto
    // the opposite side of a vertical step when the origin is subtracted.
    const int i=int(std::floor(p.x/dx))+outlet;
    const int j=int(std::floor(p.y/dx))+ny/2;
    return j*nx+i;
}

void PlungePool::advance(std::span<const Particle> incoming,float flow,float dt) {
    if (liquid.empty() || incoming.empty() || dt<=0 || flow<=0) return;
    // The volume leaving the downstream boundary returns through the
    // intake. Keep the sub-particle remainder, even at very low flow.
    pending+=double(flow)*dt;
    const int count=std::min(int(pending/volume),int(liquid.size()));
    if (count) {
        drain.clear();
        for (int i=0;i<int(liquid.size());++i)
            if (liquid[i].p.x<origin.x+2.25f*dx) drain.push_back(i);
        if (int(drain.size())<count) {
            drain.clear();
            for (int i=0;i<int(liquid.size());++i) drain.push_back(i);
        }
        std::nth_element(drain.begin(),drain.begin()+count,drain.end(),
            [&](int i,int j){return liquid[i].p.x<liquid[j].p.x;});
        for (int i=0;i<count;++i) {
            const float w=(i+.5f)*incoming.size()/count;
            auto q=incoming[std::min(int(w),int(incoming.size()-1))];
            // Stagger entry within the substep so the feed never arrives
            // as simultaneous horizontal bands of particles.
            q.p=q.p+q.v*(dt*std::fmod(.618034f*(i+(passed%1024)),1.f));
            q.p.x=std::clamp(q.p.x,origin.x+dx,origin.x+(nx-1.01f)*dx);
            q.p.y=std::clamp(q.p.y,origin.y+dx,origin.y+(ny-1.01f)*dx);
            q.p.z=std::clamp(q.p.z,origin.z+dx,origin.z+(nz-1.01f)*dx);
            liquid[drain[i]]=q;
        }
        passed+=count;
        pending-=double(count)*volume;
    }
    project(flow,dt);
    transport(dt);
}

void PlungePool::project(float flow,float dt) {
    for (auto& a:faces) std::fill(a.begin(),a.end(),Face{});
    for (auto& c:cells) c.count=0;
    for (const auto& q:liquid) {
        const Vec3f p=(q.p-origin)*(1.f/dx);
        ++cells[column(q.p)+int(p.z)*layer].count;
        const float v[]={q.v.x,q.v.y,q.v.z};
        for (int d=0;d<3;++d) {
            auto* f=faces[d].data();
            stencil(p-offsets[d],nx,layer,[&](int n,float w){
                f[n].speed+=w*v[d]; f[n].weight+=w;
            });
        }
    }
    for (int d=0;d<3;++d) for (Face& f:faces[d]) {
        if (f.weight>1.e-6f) f.speed/=f.weight;
        f.change=-f.speed;
        if (d==2) f.speed-=9.81f*dt;
    }
    auto* u=faces[0].data(); auto* v=faces[1].data(); auto* w=faces[2].data();
    // Match the layer-averaged lake flux across the actual wetted
    // outlet. Leave the surface open as its height changes. Absorb short
    // waves in the overlap before projecting to a divergence-free field.
    int open=0;
    for (int j=1;j<ny-1;++j) for (int k=bottom[j*nx+1];k<nz-1;++k)
        open+=k<depth || cells[k*layer+j*nx+1].count>=2;
    const float out=open ? -flow/(open*dx*dx) : 0.f;
    float relax[overlap]{};
    for (int i=1;i<overlap;++i) {
        const float s=float(overlap-i)/(overlap-1);
        relax[i]=1.f-std::exp(-24.f*s*s*dt);
    }
    for (int k=1;k<nz-1;++k) for (int j=1;j<ny-1;++j) {
        const int row=k*layer+j*nx;
        for (int i=1;i<overlap;++i) {
            const int n=row+i;
            u[n].speed=std::lerp(u[n].speed,out,relax[i]);
            v[n].speed*=1.f-relax[i];
            w[n].speed*=1.f-relax[i];
        }
        u[row+1].speed=out;
    }
    for (int d=0;d<3;++d) for (int n:blocked[d]) faces[d][n].speed=0.f;
    auto flux=[&](int n) {
        return u[n+1].speed-u[n].speed+v[n+nx].speed-v[n].speed+w[n+layer].speed-w[n].speed;
    };
    wet.clear();
    divergenceBefore=0;
    for (int k=1;k<nz-1;++k) for (int j=1;j<ny-1;++j) for (int i=1;i<nx-1;++i) {
        const int n=k*layer+j*nx+i;
        auto& c=cells[n];
        // Isolated spray above the free surface is at ambient pressure.
        if (c.diagonal==0 || (c.count<2 && k>=depth)) { c.pressure=0; continue; }
        c.rhs=-flux(n);
        divergenceBefore+=std::abs(c.rhs);
        wet.push_back(n);
    }
    // Pressure projection. Store dt*p/(rho*dx) in velocity units, warm
    // start with the preceding step and alternate the sweep direction.
    auto* c=cells.data();
    for (int iter=0;iter<12;++iter) {
        const int size=int(wet.size());
        for (int a=0;a<size;++a) {
            const int n=wet[(iter&1) ? size-1-a : a];
            const float sum=c[n-1].pressure+c[n+1].pressure+c[n-nx].pressure+c[n+nx].pressure+
                            c[n-layer].pressure+c[n+layer].pressure;
            c[n].pressure+=1.44f*((sum+c[n].rhs)*c[n].diagonal-c[n].pressure);
        }
    }
    divergenceAfter=0;
    for (int k=1;k<nz-1;++k) for (int j=1;j<ny-1;++j) for (int i=1;i<nx-1;++i) {
        const int n=k*layer+j*nx+i;
        if (i>1) u[n].speed+=c[n-1].pressure-c[n].pressure;
        if (j>1) v[n].speed+=c[n-nx].pressure-c[n].pressure;
        if (k>1) w[n].speed+=c[n-layer].pressure-c[n].pressure;
    }
    for (int d=0;d<3;++d) for (int n:blocked[d]) faces[d][n].speed=0.f;
    for (int n:wet) divergenceAfter+=std::abs(flux(n));
    // Particle volume correction. A divergence-free grid alone does not
    // prevent marker clumping under advection. Measure the excess over
    // four markers per cell with the same face weights, then separate
    // crowded neighbours without adding kinetic energy to the fluid.
    for (int k=1;k<nz-1;++k) for (int j=1;j<ny-1;++j) for (int i=1;i<nx-1;++i) {
        const int n=k*layer+j*nx+i;
        const float sum=u[n].weight+u[n+1].weight+v[n].weight+v[n+nx].weight+w[n].weight+w[n+layer].weight;
        c[n].rhs=std::clamp(sum/24.f-1.f,k<depth ? -.72f : 0.f,1.f);
    }
    const int stride[]={1,nx,layer};
    for (int d=0;d<3;++d) {
        auto& f=faces[d];
        for (int n=0;n<int(f.size());++n)
            f[n].weight=n>=stride[d] ? .20f*dx*(c[n-stride[d]].rhs-c[n].rhs) : 0.f;
        for (int n:blocked[d]) f[n].weight=0.f;
    }
    for (auto& a:faces) for (auto& f:a) f.change+=f.speed;
}

void PlungePool::transport(float dt) {
    const Vec3f low=origin+Vec3f{1.001f,1.001f,1.001f}*dx;
    const Vec3f high=origin+Vec3f{nx-1.001f,ny-1.001f,nz-1.001f}*dx;
    const float vent=std::exp(-dt/ventTime);
    for (auto& q:liquid) {
        const Vec3f p=(q.p-origin)*(1.f/dx);
        // Keep the FLIP pressure impulse in the core. Damp unresolved
        // motion in the lake overlap and where there are too few cells
        // between the plunge and the bed to resolve the return flow.
        const int waterCells=depth+1-bottom[column(q.p)];
        const float picWeight=.017f+.024f*std::max(0.f,overlap-p.x)+.025f*std::max(0.f,6.6f-waterCells);
        auto update=[&](int d,float& pos,float& speed,float lo,float hi) {
            const Face* f=faces[d].data();
            float pic=0,delta=0,shift=0;
            stencil(p-offsets[d],nx,layer,[&](int n,float weight){
                pic+=weight*f[n].speed; delta+=weight*f[n].change;
                shift+=weight*f[n].weight;
            });
            speed=std::lerp(speed+delta,pic,picWeight);
            pos+=std::lerp(speed,pic,.62f)*dt+shift;
            if (pos<lo || pos>hi) { pos=std::clamp(pos,lo,hi); speed=0; }
        };
        const Vec3f start=q.p;
        update(0,q.p.x,q.v.x,low.x,high.x);
        update(1,q.p.y,q.v.y,low.y,high.y);
        auto bed=[&] {
            return origin.z+(bottom[column(q.p)]+.001f)*dx;
        };
        // Resolve the side of a riser before its top. Never lift a
        // horizontal stream up through the face of a submerged step.
        if (start.z<bed()) {
            q.p.x=start.x; q.v.x=0;
            if (start.z<bed()) { q.p.y=start.y; q.v.y=0; }
        }
        update(2,q.p.z,q.v.z,bed(),high.z);
        q.air*=vent;
        if (q.p.z<0) q.v.z+=9.81f*dt*q.air;
    }
}
}
