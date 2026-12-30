#include "RidgeSpillway.h"

#include <algorithm>
#include <cmath>

namespace ridge {
namespace {
constexpr float g = 9.81f;
}

void Spillway::configure(double lipX, double lipY, float width, float drop, float speed, float depth) {
    sourceX=lipX;
    sourceY=lipY;
    span=width;
    fall=drop;
    exitSpeed=speed;
    thickness=depth;
    flight=std::sqrt(2.f*fall/g);
    // Rectangular nappe estimate, SI units. Carrillo et al., Water 12
    // (2020), 1773, eqs. 1–3. Use the equivalent spillway crest head,
    // not the much thinner water sheet measured downstream of the sill.
    constexpr float cd=2.10f;
    const float q=std::max(0.f,speed*depth);
    crestHead=std::pow(q/cd,2.f/3.f);
    turbulence=std::pow(q,.43f)*std::pow(.85f,1.22f)*std::pow(cd,.19f)/(14.95f*std::sqrt(g));
}

void Spillway::reset(const std::function<float(float,float)>& bedDepth) {
    random.seed(738914);
    head=0;
    history.clear();
    sheet.clear();
    bubbles.clear();
    foam.clear();
    surfaceFilm.clear();
    waves.clear();
    if (discharge()<=0 || flight<=0 || flight>=1.f) return;
    basin.reset(span,bedDepth);
    inlet.assign(rows,{});
    chute.assign(lengthCells*lanes,{thickness,thickness*exitSpeed,0.f});
    downstream.resize(chute.size());
    history.resize(rows);
    sheet.resize(rows*lanes);
    bubbles.resize(poolSize*poolSize);
    foam.resize(bubbles.size());
    surfaceFilm.resize(bubbles.size());
    rising.resize(bubbles.size());
    waves.resize(bubbles.size());
    // Resolve waves about eight cells long, below the lake grid's
    // sampling limit. Match c²=g tanh(kh)/k at this wavelength.
    constexpr float k=2.f*3.14159265f/(8.f*cell);
    for (int j=1;j<poolSize-1;++j) for (int i=1;i<poolSize-1;++i) {
        const float depth=bedDepth((i-.75f*poolSize)*cell,(j-.5f*poolSize)*cell);
        waves[j*poolSize+i].column=std::tanh(k*std::max(0.f,depth))/k;
    }
    // Start with a full sheet and a stationary distribution at the gate.
    for (int age=0;age<2*rows;++age) release();
    integrate();
}

void Spillway::release() {
    // The shallower, faster eddies along the sill turn over in about one
    // depth of travel. The longer waves in the head are routed over the apron.
    const float retention=std::exp(-exitSpeed/(hz*thickness));
    const float strength=std::sqrt(1.f-retention*retention);
    // Combine the free-overfall estimate and the unresolved contribution
    // from wall shear. Assume f=0.02 for the concrete channel, u*²=f U²/8.
    const float rms=exitSpeed*std::sqrt(turbulence*turbulence+.02f*.32f*.32f/8.f);
    head=(head+1)%rows;
    Row& row=history[head];
    const Row& prior=inlet[(head+rows-1)%rows];
    Row& incoming=inlet[head];
    std::uniform_real_distribution<float> noise(-1.73205f,1.73205f);
    Row innovation;
    for (auto& lane:innovation) lane={noise(random),noise(random),noise(random),noise(random)};
    for (int i=0;i<lanes;++i) {
        auto evolve=[&](float Outlet::*q, float sigma) {
            // The lateral correlation length is about one flow depth.
            const float n=(innovation[std::max(0,i-1)].*q+2.f*innovation[i].*q+
                           innovation[std::min(lanes-1,i+1)].*q)/std::sqrt(6.f);
            return retention*(prior[i].*q)+strength*sigma*n;
        };
        // The side piers retard the outer streamlines. The adjacent lanes
        // accelerate and tear away from the contracted sheet during flight.
        const float wall=std::exp(-std::min(i,lanes-1-i)*span/(lanes*thickness));
        const float v=evolve(&Outlet::v,rms);
        incoming[i]={std::clamp(evolve(&Outlet::u,rms),-.32f,.32f),v,
                  std::clamp(evolve(&Outlet::w,rms),-.22f,.22f),
                  std::clamp(evolve(&Outlet::level,1.45f*exitSpeed*rms/g),-.38f*thickness,.38f*thickness)};
        incoming[i].u=std::max(-.32f,incoming[i].u-(1.f-retention)*wall*.085f*exitSpeed);
    }
    routeToLip(row);
    float total=0;
    for (const auto& lane:row) total+=(exitSpeed+lane.u)*(thickness+lane.level);
    // Preserve Q = width * mean(speed * thickness) for each release.
    const float factor=lanes*exitSpeed*thickness/total;
    for (auto& lane:row) lane.level=(thickness+lane.level)*factor-thickness;
}

void Spillway::routeToLip(Row& row) {
    // Shallow supercritical flow over the 1.55 m apron. Transfer a face
    // flux once; neighbouring columns exchange both water and momentum.
    constexpr float dx=apron/lengthCells;
    const float dy=span/lanes;
    const float c=std::sqrt(g*thickness);
    const int steps=std::max(1,int(std::ceil(((exitSpeed+2*c)/dx+2*c/dy)/(.76f*hz))));
    const float dt=1.f/(steps*hz);
    auto crossFlux=[](Vec3f a) {
        const float v=a.z/a.x;
        return Vec3f{a.z,a.y*v,a.z*v+.5f*g*a.x*a.x};
    };
    for (int sub=0;sub<steps;++sub) {
        Vec3f feed[lanes];
        for (int i=0;i<lanes;++i) {
            const auto& a=inlet[head][i];
            const float h=thickness+a.level;
            feed[i]={h,h*(exitSpeed+a.u),h*a.v};
        }
        for (int j=0;j<lengthCells;++j) {
            const auto* src=chute.data()+j*lanes;
            const auto first=src[0];
            Vec3f left{0,0,.5f*g*first.x*first.x};
            for (int i=0;i<lanes;++i) {
                const auto a=src[i];
                const float u=a.y/a.x;
                const Vec3f out{a.y,a.y*u+.5f*g*a.x*a.x,a.z*u};
                Vec3f right{0,0,.5f*g*a.x*a.x};
                if (i+1<lanes) {
                    const auto b=src[i+1];
                    const float signal=std::max(std::abs(a.z/a.x),std::abs(b.z/b.x))
                                      + std::sqrt(g*std::max(a.x,b.x));
                    right=(crossFlux(a)+crossFlux(b)-(b-a)*signal)*.5f;
                }
                // All streamwise characteristics leave downstream.
                if (!j) {
                    const auto q=feed[i];
                    const float speed=q.y/q.x;
                    feed[i]={q.y,q.y*speed+.5f*g*q.x*q.x,q.z*speed};
                }
                downstream[j*lanes+i]=a+(feed[i]-out)*(dt/dx)+(left-right)*(dt/dy);
                feed[i]=out;
                left=right;
            }
        }
        chute.swap(downstream);
    }
    const auto* end=chute.data()+chute.size()-lanes;
    // The depth-averaged grid damps fluctuations smaller than a cell.
    // Transport that residual with the water. An eddy at the gate must
    // travel the full length of the apron before reaching the lip.
    const float travel=std::min(float(rows-1),apron*hz/exitSpeed);
    const int age=int(travel);
    const auto& recent=inlet[(head+rows-age)%rows];
    const auto& older=inlet[(head+rows-1-age)%rows];
    for (int i=0;i<lanes;++i) {
        const auto a=end[i], before=end[i-lanes];
        const float u=a.y/a.x;
        auto transverse=[&](int k){return k<0 || k>=lanes ? 0.f : end[k].z/end[k].x;};
        const float div=(u-before.y/before.x)/dx+(transverse(i+1)-transverse(i-1))/(2.f*dy);
        // The mid-depth vertical velocity follows from continuity at
        // the bed. Retain the unresolved part of the turbulent velocity.
        const float edge=std::min(i,lanes-1-i)*dy;
        const float slip=1.f-.68f*std::exp(-edge/thickness);
        auto eddy=[&](float Outlet::*q) {return std::lerp(recent[i].*q,older[i].*q,travel-age);};
        row[i]={u-exitSpeed+.88f*eddy(&Outlet::u),
                a.z/a.x+.88f*slip*eddy(&Outlet::v),
                eddy(&Outlet::w)-.5f*a.x*div,a.x-thickness};
    }
}

void Spillway::integrate() {
    // The reference mesh is the mean ballistic arc. Integrate perturbations
    // from the time each element left the lip, including its original head.
    for (int j=0;j<rows;++j) {
        const auto& row=history[(head+rows-j)%rows];
        const float t=float(j)/hz;
        const float spread=4.f*1.24f*turbulence*std::sqrt(crestHead)*
            std::max(0.f,std::sqrt(2.f*crestHead+g*t*t)-2.f*std::sqrt(crestHead));
        for (int i=0;i<lanes;++i) {
            const auto& a=row[i];
            const auto& b=row[std::min(lanes-1,i+1)];
            const auto& c=row[std::max(0,i-1)];
            const float invWidth=lanes/((i==0 || i==lanes-1 ? 1.f : 2.f)*span);
            const float shear=std::hypot(b.u-c.u,b.w-c.w)*invWidth;
            const float speed=std::hypot(exitSpeed+a.u,g*t-a.w);
            const float strain=std::max(0.f,speed/(exitSpeed+a.u)-1.f);
            // Area of a moving strip relative to its area at the gate.
            // Project out stretching along the trajectory so a difference
            // in launch speed alone cannot open a hole between two jets.
            const float across=1.f-.074f*t+t*(b.v-c.v)*invWidth;
            const float difference=((b.u-c.u)*(g*t-a.w)+(b.w-c.w)*(exitSpeed+a.u))/speed;
            const float normal=t*difference*invWidth;
            const float width=std::hypot(across,normal);
            const float depth=(thickness+a.level)*(exitSpeed+a.u)/(speed*std::max(.25f,width));
            const float fold=std::max(0.f,1.f-across);
            const float air=-std::expm1(-(.49f*strain+.49f*t*shear+.72f*fold));
            // Unresolved rims collect liquid from a stretched film. Use
            // the capillary length of water as the breakup scale. A fold
            // can overlap itself but cannot tear by lateral compression.
            constexpr float capillary=.00271f;
            const float limit=std::max(.80f*spread,capillary*(1.5f+3.f*air+1.25f*strain));
            const float film=std::clamp(std::max(1.f-across,depth/limit-1.f),-1.f,1.f);
            // The two disturbed interfaces grow into the clear core. Their
            // combined scattering path cannot exceed the local water column.
            // Blend the mean spread with the local normal separation of
            // the two sides of a strip. Strong folds start mixing earlier.
            const float skin=.55f*spread+.45f*t*std::abs(difference);
            sheet[j*lanes+i]={-t*a.u, t*a.v, a.level+t*a.w, air, film, depth, std::min(skin,depth)};
        }
    }
}

void Spillway::advance() {
    if (sheet.empty()) return;
    release();
    integrate();
    plunge();
}

Spillway::Jet Spillway::jet(int lane, int age) const {
    const float offset=((lane+.5f)/lanes-.5f)*span;
    if (age<0) {
        const auto& a=chute[(lengthCells+age)*lanes+lane];
        return {sourceX-age*(apron/lengthCells),sourceY+offset,fall+.5f*(a.x-thickness),
                -a.y/a.x,a.z/a.x,0.f,a.y*span/lanes};
    }
    const auto& a=history[(head+rows-age)%rows][lane];
    const float t=float(age)/hz;
    const float vx=-exitSpeed-a.u, vy=a.v-.074f*offset;
    return {sourceX+vx*t,sourceY+offset+vy*t,fall+a.level+t*(a.w-.5f*g*t),
            vx,vy,a.w-g*t,-vx*(thickness+a.level)*span/lanes};
}

Spillway::Impact Spillway::impact(int lane, float level) const {
    const int age=landingRow();
    const auto& a=history[(head+rows-age)%rows][lane];
    const float vz=std::sqrt(a.w*a.w+2.f*g*std::max(0.f,fall+a.level-level));
    const float duration=(a.w+vz)/g;
    const float offset=((lane+.5f)/lanes-.5f)*span*(1.f-.074f*duration);
    return {sourceX-(exitSpeed+a.u)*duration,sourceY+offset+a.v*duration,vz,
            span*(thickness+a.level)*(exitSpeed+a.u)/lanes,sheet[age*lanes+lane].air};
}

void Spillway::impactWaves() {
    // The lake already receives the mean momentum. Drive only the
    // rapidly varying pressure from individual streams on this grid.
    // The pressure partition and dissipation time are closure estimates.
    constexpr float share=.024f, dt=1.f/hz;
    const float decay=std::exp(-dt/PlungePool::ventTime);
    for (size_t i=0;i<waves.size();++i) {
        auto& w=waves[i];
        float& headMetres=rising[i].pressure;
        w.meanPressure=std::lerp(headMetres,w.meanPressure,decay);
        headMetres=w.height+share*(headMetres-w.meanPressure);
    }
    // Symplectic update. Each face is shared by its two wet cells.
    // Dry cells and the outer ring have zero column and no normal flux.
    for (int j=1;j<poolSize-1;++j) for (int i=1;i<poolSize-1;++i) {
        const int n=j*poolSize+i;
        auto& w=waves[n];
        if (w.column<=0) continue;
        auto flux=[&](float q,int next) {
            const float h=std::min(w.column,waves[next].column);
            return decay*(q+g*h*dt/cell*(rising[n].pressure-rising[next].pressure));
        };
        w.fluxX=flux(w.fluxX,n+1);
        w.fluxY=flux(w.fluxY,n+poolSize);
    }
    for (int j=1;j<poolSize-1;++j) for (int i=1;i<poolSize-1;++i) {
        const int n=j*poolSize+i;
        auto& w=waves[n];
        w.height+=(waves[n-1].fluxX+waves[n-poolSize].fluxY-w.fluxX-w.fluxY)*(dt/cell);
    }
}

void Spillway::plunge() {
    constexpr float riseSpeed=.23f, film=.018f;
    // Transfer the actual volume flux and velocity of the free streams to
    // the 3D solver. Intersect each arc with the top of the mixing zone.
    std::array<PlungePool::Particle,lanes> incoming;
    std::fill(rising.begin(),rising.end(),Surfacing{});
    int injected=0;
    float flow=0;
    for (int i=0;i<lanes;++i) {
        const auto a=impact(i);
        const auto path=jet(i,landingRow());
        const float h=std::min(.43f,.5f*fall);
        const float speed=std::sqrt(std::max(0.f,a.speed*a.speed-2*g*h));
        const float t=(a.speed-speed)/g;
        flow+=a.flow;
        // Normal momentum flux per unit area, expressed as a pressure
        // head. The four weights sum to one as a jet crosses cell edges.
        const float x=float(a.x-poolX())/cell, y=float(a.y-poolY())/cell;
        if (x>=0 && y>=0 && x<poolSize-1 && y<poolSize-1) {
            const int n=int(y)*poolSize+int(x);
            const float fx=x-int(x),fy=y-int(y),pressure=a.flow*a.speed/(g*cell*cell);
            rising[n].pressure+=pressure*(1.f-fx)*(1.f-fy);
            rising[n+1].pressure+=pressure*fx*(1.f-fy);
            rising[n+poolSize].pressure+=pressure*(1.f-fx)*fy;
            rising[n+poolSize+1].pressure+=pressure*fx*fy;
        }
        // Resample the uneven flow into equal-volume fluid markers.
        while (injected<lanes && (injected+.5f)*discharge()<lanes*flow) {
            incoming[injected++]={{float(a.x-landingX())-t*path.vx,float(a.y-sourceY)-t*path.vy,h},
                                  {path.vx,path.vy,-speed},a.air};
        }
    }
    constexpr float dt=1.f/(2*hz);
    for (int step=0;step<2;++step) basin.advance(incoming,flow,dt);
    impactWaves();

    // Project the transported air column for the lake shader. The liquid
    // collision plane is still owned by the conservative shallow-water grid.
    for (const auto& q:basin.water()) {
        if (q.air<.015f || (q.p.z>PlungePool::dx && q.v.z<-1.5f)) continue;
        // The return flow spreads on its way up. Keep the narrower
        // support of bubbles that are already breaking at the surface.
        const float r=1.32f*PlungePool::dx+std::clamp(-q.p.z*.3f,0.f,.68f*PlungePool::dx);
        const float inv=1.f/(r*r);
        const float x=q.p.x+.75f*poolSize*cell, y=q.p.y+.5f*poolSize*cell;
        const float scale=PlungePool::volume*3.f*inv/3.14159265f;
        // The descending core carries air below the surface. Its residence
        // time in a column scales inversely with the combined vertical
        // speed from the downflow and the local hydrostatic head.
        constexpr float layer=2.f*PlungePool::dx;
        const float down=std::min(0.f,q.v.z);
        const float buoyancy=2.f*g*(layer+std::max(0.f,-q.p.z));
        const float submerged=down<-1.5f ? std::clamp(1.f-q.p.z/PlungePool::dx,0.f,1.f) : 1.f;
        const float dispersed=submerged*std::sqrt(buoyancy/(buoyancy+down*down));
        // Collect the emerged volume of the return flow on the same
        // grid. A detached parcel above the mixing layer goes to spray.
        const float emerged=std::clamp(q.p.z/PlungePool::dx+.5f,0.f,1.f)*
                            std::clamp(2.f-q.p.z/PlungePool::dx,0.f,1.f);
        for (int j=std::max(1,int((y-r)/cell));j<poolSize-1 && j*cell<y+r;++j) {
            const float dy=j*cell-y;
            for (int i=std::max(1,int((x-r)/cell));i<poolSize-1 && i*cell<x+r;++i) {
                const float dx=i*cell-x;
                const float k=std::max(0.f,1.f-(dx*dx+dy*dy)*inv);
                const int n=j*poolSize+i;
                const float water=scale*k*k;
                const float h=water*3.6f*q.air;
                rising[n].depth+=dispersed*(h+water*emerged);
                // Bubble flux through the upper mixing layer. A bubble
                // rises relative to the local water even in still water.
                const float top=h*std::clamp(1.f+q.p.z/layer,0.f,1.f);
                auto& s=rising[n];
                s.air+=top;
                s.vx+=top*q.v.x;
                s.vy+=top*q.v.y;
                s.vent+=top*std::max(0.f,riseSpeed+q.v.z)/layer;
            }
        }
    }
    // Beyond the 3D pool the current carries two populations: submerged
    // air still displaces the surface, while vented foam travels on top.
    // Finish the entire transport pass before replacing the old heights.
    const float survival=std::exp(-.85f/hz);
    const float retain=std::exp(-1.f/(hz*PlungePool::ventTime));
    for (int j=1;j<poolSize-1;++j) for (int i=1;i<poolSize-1;++i) {
        const int n=j*poolSize+i;
        auto& s=rising[n];
        const float u=current(poolX()+i*cell,poolY()+j*cell);
        const float v=-u*.52f*(j-.5f*poolSize)*cell/(span+.52f*std::max(0.f,(.75f*poolSize-i)*cell));
        const auto& w=waves[n];
        // Only the aerated layer can overturn. Its thickness is bounded
        // below by the liquid surface and rolls off as the bubbles vent.
        s.depth=std::max(0.f,s.depth+w.height*std::min(1.f,s.depth/PlungePool::dx));
        s.depth/=std::sqrt(1.f+s.depth*s.depth/(.38f*.38f));
        const float weight=basin.pressureWeight((i-.75f*poolSize)*cell);
        if (weight<1.f) {
            const float carried=froth(poolX()+i*cell-u/hz,poolY()+j*cell-v/hz);
            s.depth=std::lerp(carried*retain,s.depth,weight);
            // Only the air in the thin surface film survives as foam.
            // The rest vents to the atmosphere on resurfacing.
            constexpr float trapped=film/(riseSpeed*PlungePool::ventTime);
            s.vent=std::lerp(carried*(1.f-retain)*hz*trapped,s.vent,weight);
        }
        // Carry the lateral and downstream motion out of the pressure
        // grid with the bubbles. Relax towards the expanding current as
        // the eddies that produced the foam lose their momentum.
        const Vec3f old=surfaceFilm[n];
        const float inertia=retain*(1.f-weight)/std::max(old.x,1.e-7f);
        const float inv=.5f/std::max(w.column,film);
        const float du=old.y*inertia+weight*((s.vx-s.air*u)/(s.air+film)+inv*(w.fluxX+waves[n-1].fluxX));
        const float dv=old.z*inertia+weight*((s.vy-s.air*v)/(s.air+film)+inv*(w.fluxY+waves[n-poolSize].fluxY));
        const float x=i+(u+du)/(hz*cell), y=j+(v+dv)/(hz*cell);
        if (x<0 || x>=poolSize-1 || y<0 || y>=poolSize-1) continue;
        const int to=int(y)*poolSize+int(x);
        // Dense patches lose bubbles to coalescence. Integrate the
        // quadratic sink exactly so a converging flow cannot overshoot.
        const float fx=x-int(x), fy=y-int(y);
        const float volume=old.x*survival/(1.f+old.x/(film*hz*PlungePool::ventTime));
        const Vec3f parcel{volume,volume*du,volume*dv};
        auto add=[&](int cellIndex,float share) {
            auto& dst=rising[cellIndex].carriedFilm;
            dst=dst+parcel*share;
        };
        add(to,(1.f-fx)*(1.f-fy));
        add(to+1,fx*(1.f-fy));
        add(to+poolSize,(1.f-fx)*fy);
        add(to+poolSize+1,fx*fy);
    }
    for (size_t n=0;n<rising.size();++n) {
        const auto& s=rising[n];
        bubbles[n]=s.depth;
        surfaceFilm[n]=s.carriedFilm;
        surfaceFilm[n].x+=s.vent/hz;
        foam[n]=-std::expm1(-surfaceFilm[n].x/film);
    }
}

float Spillway::froth(double x, double y) const {
    const float u=float(x-poolX())/cell, v=float(y-poolY())/cell;
    if (bubbles.empty() || u<0 || v<0 || u>=poolSize-1 || v>=poolSize-1) return 0;
    const int i=int(u), j=int(v), n=j*poolSize+i;
    auto row=[&](int index) { return std::lerp(bubbles[index],bubbles[index+1],u-i); };
    return std::lerp(row(n),row(n+poolSize),v-j);
}

float Spillway::current(double x, double y) const {
    if (sheet.empty()) return 0.f;
    const float distance=float(sourceX-x)-flight*exitSpeed;
    if (distance<-.45f || distance>12.f) return 0.f;
    // Spread the discharge across the surface mixing layer downstream.
    const float along=std::max(0.f,distance);
    const float width=span+.52f*along;
    const float cross=float(std::abs(y-sourceY))/width;
    const float immersion=std::max(.19f,1.65f*thickness)+.083f*along;
    const float edge=std::clamp((.58f-cross)*6.25f,0.f,1.f);
    const float ramp=std::clamp(1.f+distance/.45f,0.f,1.f);
    return -ramp*edge*discharge()/(width*immersion)*std::min(1.f,12.f-along);
}

}
