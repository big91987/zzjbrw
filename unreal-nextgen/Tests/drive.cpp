#include "RidgeMotion.h"
#include "RidgeLake.h"
#include "RidgeLiquidSurface.h"
#include "RidgePlume.h"
#include "../Source/ReservoirEditor/Private/SurfaceRelief.h"
#include "ReservoirStreams.h"

#include <fstream>
#include <iostream>
#include <random>
#include <string>

using namespace ridge;
static int faults=0;
static void check(bool ok,const char* message) {
    if (!ok) { std::cerr << "FAIL " << message << '\n'; ++faults; }
}
static std::vector<uint8_t> readBytes(const std::string& file) {
    std::ifstream input(file,std::ios::binary|std::ios::ate);
    if (!input) return {};
    std::vector<uint8_t> bytes(size_t(input.tellg()));
    input.seekg(0);
    input.read(reinterpret_cast<char*>(bytes.data()),std::streamsize(bytes.size()));
    return bytes;
}
static void testPlume(const Ground& ground) {
    check(luminance(900.f)==0.f && luminance(1500.f)>0.f && luminance(2180.f)>luminance(1500.f),
          "debris and smoke cool below visible incandescence");
    std::vector<Plume::Voxel> field;
    auto total=[&](const Plume& smoke) {
        smoke.rasterize(field);
        double mass=0;
        for (const auto& p:field) {
            if (!std::isfinite(p.extinction+p.emission) || p.extinction<0 || p.scatterRed>p.extinction) {
                check(false,"invalid gas voxel"); break;
            }
            mass+=p.extinction;
        }
        return mass*std::pow(smoke.extent/Plume::size,3);
    };
    Plume spray;
    spray.mist({55.f,-112.f,3.f},{0,0,1.f},.000014f);
    spray.advance(ground,{3,0,0},.02f);
    check(std::abs(total(spray)-.6)<.01 && spray.candelas==0,"mist volume controls scattering, no light");
    spray.advance(ground,{3,0,0},.31f);
    check(spray.center.x>55.2f && spray.center.z>3.f, "drifting water mist");
    spray.advance(ground,{3,0,0},.7f);
    check(spray.empty(), "spray dispersed");
    double reference=0;
    for(int hz:{30,60,120}) {
        Plume smoke;
        smoke.burn({55.f,-112.f,6.f},{0,0,1.2f},1.3f,2.5f,239);
        smoke.advance(ground,{4,0,0},1.f/hz);
        const double hot=total(smoke);
        check(hot>50 && smoke.candelas>100000 && smoke.kelvin>1400,"hot gas emits light");
        for(int i=1;i<hz;++i) smoke.advance(ground,{4,0,0},1.f/hz);
        const double cold=total(smoke);
        check(cold>15 && cold<hot && smoke.candelas==0,"cooled smoke only scatters incident light");
        check(smoke.center.x>56.f && smoke.center.z>7.f,"smoke rides wind and rises");
        if(hz==30)reference=cold;
        check(std::abs(cold-reference)<.035*reference,"airborne particle budget across frame rates");
        for(int i=0;i<hz*3;++i)smoke.advance(ground,{4,0,0},1.f/hz);
        check(smoke.empty() && total(smoke)==0 && smoke.candelas==0,"plume cleanup");
        smoke.puff({55.f,-112.f,3.f},{0,0,0},.6f,1.2f,1.5f,.38f,.3f,.8f,.9f,33);
        smoke.advance(ground,{-3,0,0},.1f);
        check(total(smoke)>0 && smoke.candelas==0,"dust cannot illuminate the ground");
    }
    std::cout<<"PLUME extinction at 1s "<<reference<<" m2"<<'\n';
}
static void testRelief() {
    SurfaceRelief tile;
    constexpr int n=128;
    std::vector<uint8_t> pixels(n*n*4,128);
    check(!tile.read(nullptr,n,n) && !tile.read(pixels.data(),n-1,n),"reject invalid slope tile");
    check(tile.read(pixels.data(),n,n) && tile.sample(.7f,.81f)==0.f,"flat slope gives flat relief");
    for(int j=0;j<n;++j)
    for(int i=0;i<n;++i){
        auto* p=pixels.data()+(j*n+i)*4;
        p[0]=249;
        p[2]=uint8_t(std::lround(127.5-24.*std::cos((i+.5)*6.283185307*4./n)));
    }
    check(tile.read(pixels.data(),n,n),"periodic slope survey");
    const float crest=tile.sample(.0625f,.5f), trough=tile.sample(.1875f,.5f);
    check(crest>.005f && crest<.009f && std::abs(crest+trough)<.0001f,"relief sign and scale");
    check(std::abs(crest-tile.sample(-.9375f,2.5f))<.000001f,"continuous tile boundaries");
}
static void testWindSea() {
    WindSea sea(128,9.6f);
    sea.configure(.8f,.6f,80,0);
    sea.advance(0,0);
    check(sea.pixels().back().slope2==0 && sea.sample(-3,2).height==0,"calm water");
    sea.advance(5,4.3f);
    const auto& pixels=sea.pixels();
    const int n=sea.size();
    check(int(pixels.size())==(n*n*4-1)/3, "complete spectral mip pyramid");
    double energy=0, sumHeight=0, sumSlope=0;
    for (int i=0;i<n*n;++i) {
        const auto& p=pixels[i];
        sumHeight+=p.height;
        energy+=p.height*p.height;
        sumSlope+=p.dx*p.dx+p.dy*p.dy;
        check(std::abs(p.slope2-p.dx*p.dx-p.dy*p.dy)<.000001,"slope second moment");
    }
    check(std::abs(sumHeight)<.001 && energy>.05 && energy<5.0,"wind conserves mean level");
    check(std::abs(pixels.back().slope2-sumSlope/(n*n))<.000001, "mean slope energy survives filtering");
    const auto p=sea.sample(2.,-1.);
    const auto periodic=sea.sample(2.+sea.period(),-1.-sea.period());
    check(std::abs(periodic.height-p.height)<.00001,"continuous wave field at tile boundary");
    sea.advance(4.999,4.3f);
    const auto left=sea.sample(2.,-1.);
    sea.advance(5.001,4.3f);
    const auto right=sea.sample(2.,-1.);
    check(std::abs((right.height-left.height)*500.-p.speed)<.0005,"vertical speed matches displacement");
    sea.advance(5,4.3f);
    check(std::abs(p.height-sea.sample(2.,-1.).height)<.000001,"frame-rate independent wind");
    sea.configure(.8f,.6f,10,0);
    sea.advance(5,4.3f);
    check(sea.pixels().back().slope2 < sumSlope/(n*n), "shorter fetch suppresses gravity waves");
    std::cout<<"WIND rms cm "<<100*std::sqrt(energy)/n<<" slope "<<std::sqrt(sumSlope)/n<<"\n";
}

static void testPlunge() {
    Spillway gate;
    gate.configure(0.,0.,4.107f,2.937f,2.866f,.102f);
    auto bed=[](float x,float y) {
        return x<-.8f ? 1.f : y<0.f ? .7f : .8f;
    };
    gate.reset(bed);
    const auto& pool=gate.receiver();
    const auto count=pool.water().size();
    float crest=0, residual=0;
    int leaving=0, seaward=0;
    bool dry=false, inside=false;
    for (int n=0;n<6*Spillway::hz;++n) {
        gate.advance();
        if (n<2*Spillway::hz) continue;
        residual=std::max(residual,pool.divergenceAfter/pool.divergenceBefore);
        for (const auto& p:pool.water()) {
            dry|=p.p.z<-bed(p.p.x,p.p.y)-.001f;
            inside|=p.p.z<-.92f;
            if (p.p.x>=-1.45f) continue;
            crest=std::max(crest,p.p.z);
            ++leaving;
            seaward+=p.v.x<0;
        }
    }
    check(!dry && inside,"liquid follows the surveyed bed without crossing a solid riser");
    check(count==pool.water().size() && std::abs(pool.exchanged()-6.*gate.discharge())<PlungePool::volume,
          "the inlet recirculates the full discharged volume");
    check(seaward>.8*leaving && crest<.35f,"open outlet does not form a standing wall of spray");
    check(residual<.15f,"stepped bed maintains incompressibility at the outlet");
    std::cout<<"JET open crest cm "<<crest*100<<" outward fraction "<<double(seaward)/leaving
             <<" pressure residual "<<residual<<'\n';
}

// Intersect the rendered triangles with a horizontal scan line. A column
// is open only when a ray from the front misses both sides of the sheet.
static std::array<bool,256> covered(const LiquidSurface& mesh,float height,float width) {
    std::array<bool,256> result{};
    for (size_t i=0;i<mesh.triangles.size();i+=3) {
        float lo=width,hi=-width;
        auto a=mesh.vertices[mesh.triangles[i+2]].position;
        for (int k=0;k<3;k++) {
            const auto b=mesh.vertices[mesh.triangles[i+k]].position;
            if ((a.z<height)!=(b.z<height)) {
                const float y=std::lerp(a.y,b.y,(height-a.z)/(b.z-a.z));
                lo=std::min(lo,y);
                hi=std::max(hi,y);
            }
            a=b;
        }
        if (lo>hi) continue;
        const int begin=std::max(0,int(std::ceil((lo/width+.5f)*result.size()-.5f)));
        const int end=std::min(int(result.size()),int(std::floor((hi/width+.5f)*result.size()+.5f)));
        for (int j=begin;j<end;++j) result[j]=true;
    }
    return result;
}

static void testLake(const Ground& ground) {
    Lake lake;
    lake.build(ground, 12.84f, -206.76f, 137.16f, -23.24f, .8f, .6f);
    Lake::Sample p;
    check(!lake.sample(0., -112., p) && !lake.sample(18., -125., p), "dry bank rejects water contact");
    auto rms = [&](float wind) {
        lake.advance(2.,1./60.,wind);
        double sum=0;
        for (int j=0;j<lake.height;++j) for (int i=0;i<lake.width;++i) {
            if (lake.sample(lake.x0+i*Lake::spacing,lake.y0+j*Lake::spacing,p))
                sum+=p.elevation*p.elevation;
        }
        return std::sqrt(sum/lake.surface.size());
    };
    double calm=rms(0), breeze=rms(2), windy=rms(5);
    check(calm==0 && windy>2*breeze && windy<.08, "wave amplitude follows wind");
    check(lake.sample(55.,-112.,p) && p.wind>0, "open water has wind");
    int shoreCells = 0;
    for (int j=1; j<lake.height-1; ++j) for (int i=1; i<lake.width-1; ++i) {
        const int n = j*lake.width+i;
        if (lake.surface[n].wind > 0 || lake.surface[n].recentHigh < 0) continue;
        ++shoreCells;
        const double x = lake.x0+i*Lake::spacing, y = lake.y0+j*Lake::spacing;
        check(!lake.sample(x,y,p), "wet bank must not float a rigid body on land");
    }
    check(shoreCells>100, "wet film reaches shore without leaking a dry sentinel");
    double hit=0;
    check(lake.intersect(55.,-112.,6.,55.,-112.,-4.,hit)
          && std::abs(6.-hit*10.-p.elevation)<.001, "aim and buoyancy share the wave height");
    check(!lake.intersect(18.,-125.,3.,18.,-125.,-2.,hit), "dry shore has no infinite water plane");
    check(!lake.intersect(55.,-112.,3.,55.,-112.,1.,hit), "solid hit before water");
    check(lake.intersect(50.,-113.,2.,57.,-111.,-1.,hit)
          && lake.sample(50.+7.*hit,-113.+2.*hit,p) && std::abs(2.-3.*hit-p.elevation)<.001,
          "fast oblique surface crossing");
    // A splash against a closed bank must redistribute water within the
    // basin. Integrate the entire surface, including reflected wave fronts.
    Ground floor;
    floor.step=20.; floor.cells=1;
    floor.heights.assign(4,-3.f);
    Lake pond;
    pond.build(floor,0,0,12,12,.8f,.6f);
    pond.disturb(.53,4.13,.75f,.64f);
    double lost=0., disturbed=0.;
    for(int i=1;i<=96;++i) {
        pond.advance(i/48.,1./48.,0.f);
        double volume=0.;
        for(const auto& s:pond.surface) {
            volume+=s.elevation*Lake::spacing*Lake::spacing;
            disturbed=std::max(disturbed,std::abs(double(s.elevation)));
        }
        lost=std::max(lost,std::abs(volume));
    }
    std::cout<<"POND peak m "<<disturbed<<" volume error m3 "<<lost<<std::endl;
    check(disturbed>.01 && lost<1.e-5,"shore impulse must conserve water");
    pond.reset();
    const double center=15.*Lake::spacing;
    pond.disturb(center,center,.75f,.64f);
    pond.advance(1./48.,1./48.,0.f);
    Lake::Sample east, west, north, south;
    check(pond.sample(center+.5,center,east) && pond.sample(center-.5,center,west) &&
          pond.sample(center,center+.5,north) && pond.sample(center,center-.5,south) &&
          east.currentX>.05 && north.currentY>.05 &&
          std::abs(east.currentX+west.currentX)<.0001 &&
          std::abs(north.currentY+south.currentY)<.0001 &&
          std::abs(east.currentY)+std::abs(north.currentX)<.0001,
          "displaced water flows outward on both axes");
    pond.reset();
    pond.advance(1./48.,1./48.,0.f);
    check(pond.sample(center+.5,center,east) && east.currentX==0 && east.currentY==0,
          "reset clears face momentum");
    // The rendered bed crosses the still-water datum within a survey cell.
    // Confirm that a dry contact can be damp without supporting a rigid body.
    Ground shelf=floor;
    shelf.heights.assign(4,-.4f);
    int contacts=0;
    // Use a reservoir-length fetch. In a 12 m tank almost all the wind
    // energy falls below the height mesh resolution, in the ripple band.
    pond.build(shelf,0,0,116,48,1,0,{},[&](float x,float) {
        ++contacts;
        return .20f*(x-4.f);
    });
    pond.advance(.5,1./60.,5.2f);
    const auto& edge=pond.surface[15*pond.width+10];
    const auto& drySand=pond.surface[15*pond.width+8];
    check(contacts>0 && !pond.sample(3.8,5.7,p) && pond.sample(4.18,5.7,p),
          "cooked bed supersedes the coarse shoreline");
    check(edge.recentHigh>=0 && edge.exposure>.1 && drySand.recentHigh<edge.recentHigh &&
          drySand.recentHigh>-.45 && !pond.sample(3.04,5.7,p),
          "capillary fringe stays dry for buoyancy");
    const auto startLevel=p.elevation;
    double wetMotion=0.;
    for (int i=31;i<=90;++i) {
        pond.advance(i/60.,1./60.,5.2f);
        check(pond.sample(4.18,5.7,p),"shallow water stays connected");
        wetMotion=std::max(wetMotion,std::abs(double(p.elevation-startLevel)));
    }
    std::cout<<"SWASH excursion mm "<<wetMotion*1000.<<" wet-mark m "<<edge.recentHigh<<'\n';
    check(wetMotion>.0001,"wind reaches last few centimetres of water");
    // An actual, rotated rock footprint must not turn into a solid AABB.
    const Lake::BedTriangle reef{{2,2,1},{8,2,1},{2,8,1}};
    const Lake::BedTriangle shoal{{2,9,-.3f},{9,9,-.3f},{2,12,-.3f}};
    const Lake::BedTriangle rocks[]={reef,shoal,reef};
    const int dry=pond.build(floor,0,0,12,12,1,0,rocks);
    check(dry>50 && !pond.sample(3,3,p) && pond.sample(7,7,p) && pond.sample(3,10,p),
          "mesh footprint, channel and submerged rock");
    check(pond.build(floor,0,0,12,12,1,0,{rocks,1})==dry, "overlapping rocks block only once");
    pond.advance(0,1./60.,4.);
    check(pond.sample(6.6,4.4,east) && pond.sample(6.6,9.2,west) && east.exposure < west.exposure,
          "rock shelters its lee");
    check(pond.excavate(3,3,1.1f,[](float,float){return -1.f;})==0 && !pond.sample(3,3,p),
          "second rock still closes the channel");
    check(pond.excavate(3,3,1.1f,[](float,float){return .7f;})>5 &&
          pond.sample(3,3,p) && !pond.sample(5,3,p), "only the excavated cells flood");
    check(pond.excavate(3,3,.9f,[](float,float){return 2.f;})==0 && pond.sample(3,3,p),
          "second hit deepens the same opening");
    pond.disturb(3,3,.8f,1.f);
    pond.advance(.3,.12,4.);
    check(pond.sample(3,3,p) && std::abs(p.elevation)>.00001f, "fresh opening carries waves");
    pond.reset();
    check(!pond.sample(3,3,p) && pond.sample(7,7,p),"reset restores intact bed after repeated cuts");
    // A short obstacle and a long breakwater interrupt the same centre ray.
    // Oblique energy reaches the lee of the short obstacle from either side.
    const Lake::BedTriangle post[]={{{5,5,1},{6,5,1},{5,7,1}},{{6,5,1},{5,7,1},{6,7,1}}};
    pond.build(floor,0,0,12,12,1,0,post);
    pond.advance(1.,1./60.,4.);
    Lake::Sample behindPost;
    check(pond.sample(9.,6.,behindPost), "water behind post");
    // Two triangles span the pond; the wave front must reflect, not leak.
    const Lake::BedTriangle wall[]={{{5,0,1},{6,0,1},{5,13,1}},{{6,0,1},{5,13,1},{6,13,1}}};
    pond.build(floor,0,0,12,12,1,0,wall);
    pond.advance(1.,1./60.,4.);
    check(pond.sample(9.,6.,east) && behindPost.exposure>east.exposure+.04f,
          "directional wave energy around short obstacle");
    pond.reset();
    pond.disturb(4.,6.,.48f,.52f);
    double reflected=0,leaked=0;
    for(int i=1;i<=80;++i) {
        pond.advance(i/48.,1./48.,0.f);
        for(int j=0;j<pond.height;++j) for(int k=0;k<pond.width;++k) {
            const auto& pt=pond.surface[j*pond.width+k];
            auto& side=k*Lake::spacing>6.f ? leaked : reflected;
            side=std::max(side,std::abs(double(pt.elevation))+pt.foam);
        }
    }
    check(reflected>.01 && leaked==0., "no momentum or foam through a rock");
    pond.reset();
    check(!pond.sample(5.5,6,p), "reset retains rock boundary");
    pond.build(floor,0,0,12,12,1,0);
    check(pond.sample(5.5,6,p), "rebuilding removes retired rocks");
    // A narrow dry ridge separates two water bodies. No reflected wave
    // or foam can cross into the untouched basin.
    floor.cells=12;
    floor.step=1.;
    floor.heights.assign(13*13,-2.f);
    for(int i=0;i<13;++i) floor.heights[i*13+6]=1.f;
    pond.build(floor,-5,-5,5,5,1,0);
    pond.disturb(0.,-1.75,.48f,.52f);
    double farSide=0., nearSide=0.;
    for(int i=1;i<=60;++i) {
        pond.advance(i/30.,1./30.,0.f);
        check(pond.sample(0.,1.,east) && pond.sample(0.,-1.,west),"both basins are wet");
        farSide=std::max(farSide,std::abs(double(east.elevation))+east.foam);
        nearSide=std::max(nearSide,std::abs(double(west.elevation)));
    }
    check(nearSide>.001 && farSide==0.,"dry ridge blocks flow");

    Lake basin;
    basin.build(ground, 45.f, -122.f, 65.f, -102.f, .8f, .6f);
    float reference=0;
    for(int hz:{30,60,120}) {
        basin.reset();
        basin.disturb(55.,-112.,.8f,1.5f);
        basin.disturb(55.,-105.,.6f,.95f);
        float peak=0,late=0;
        for(int i=1;i<=hz*8;++i) {
            basin.advance(double(i)/hz,1./hz,0);
            check(basin.sample(57.,-112.,p) && std::isfinite(p.elevation),"valid water sample");
            if(i==hz) {
                if(hz==30)reference=p.elevation;
                check(std::abs(p.elevation-reference)<.0001,"frame-rate independent propagation");
            }
            peak=std::max(peak,std::abs(p.elevation));
            if(i>7*hz)late=std::max(late,std::abs(p.elevation));
        }
        check(peak>.004 && late<peak*.08,"water pulse travels and decays");
        basin.reset();
        check(basin.sample(55.,-112.,p) && p.elevation==0 && p.foam==0,"water reset");
    }
    basin.disturb(55.,-112.,.8f,1.5f);
    float crest=0;
    for(int i=1;i<=60;++i) {
        basin.advance(i/60.,1./60.,0);
        basin.sample(55.,-112.,p);
        crest=std::max(crest,p.elevation);
        check(p.recentHigh>=p.elevation && p.recentHigh>=crest-.0041f,"wet line follows receding wave");
    }
    check(p.recentHigh>p.elevation+.01f, "bank stays wet after wave");
    basin.reset();
    check(basin.sample(55.,-112.,p) && p.recentHigh==-Lake::maxHeight,"reset clears previous crest");
    const float speed=2.866f, drop=2.937f, width=4.107f, thickness=.102f;
    const float reach=speed*std::sqrt(2.f*drop/9.81f);
    basin.setSpillway(55.+reach,-112.,width,drop,speed,thickness);
    const auto& gate=basin.spillway;
    check(gate.current(54.,-112.)<-.1f && gate.current(56.,-112.)==0.f &&
          gate.current(54.,-105.)==0.f,"current confined to outflow");
    const float expected=width*speed*thickness;
    {
        // Compare the engine's variable-rate lookahead with solving every
        // step inline, including overprediction, stalls, pauses and reset.
        Lake live=basin, reference=basin;
        std::vector<Spillway> predicted;
        double clock=0., previous=1./60;
        int over=0, under=0, exact=0;
        for (int hz : {60,60,60,120,30,30,20,20,120,120,60,6,0,30,60,60,60,30})
        {
            const int n=live.steps(previous);
            predicted.resize(n);
            for (int k=0;k<n;++k)
            {
                predicted[k]=k ? predicted[k-1] : live.spillway;
                predicted[k].advance();
            }
            const double dt=hz ? 1./hz : 0.;
            const int needed=live.steps(dt);
            over+=n>needed; under+=n<needed; exact+=n==needed && n>0;
            if (!hz) {
                live.reset();
                reference.reset();
                predicted.clear();
            }
            if (hz==6) {
                live.disturb(54.,-112.,.9,1.4);
                reference.disturb(54.,-112.,.9,1.4);
            }
            clock+=dt;
            reference.advance(clock,dt,4.3f);
            live.advance(clock,dt,4.3f,predicted);
            check(live.secondsSinceStep()>=-1.e-9 && live.secondsSinceStep()<1./Spillway::hz,
                  "interpolated discharge stays within one solver step");
            check(live.spillway.pool()==reference.spillway.pool() &&
                    live.spillway.surfaceFoam()==reference.spillway.surfaceFoam(),
                  "predicted and inline pool surfaces agree exactly");
            bool same=true;
            for (size_t i=0;i<live.surface.size();++i) {
                const auto& a=live.surface[i]; const auto& b=reference.surface[i];
                same&=a.foam==b.foam && a.froth==b.froth && a.elevation==b.elevation &&
                      a.verticalSpeed==b.verticalSpeed && a.currentX==b.currentX && a.currentY==b.currentY;
            }
            check(same,"all intermediate spillway impulses reach the lake in order");
            previous=dt;
        }
        check(over && under && exact,"variable game frames exercise both prediction misses and hits");
    }
    int gaps=0, changed=0, samples=0;
    double separatedAir=0, intactAir=0;
    std::array<bool,Spillway::lanes> last{};
    for (int step=0;step<Spillway::hz;++step) {
        basin.spillway.advance();
        for (int j=-Spillway::lengthCells;j<0;++j) {
            float q=0;
            for (int i=0;i<Spillway::lanes;++i) {
                const auto a=gate.jet(i,j), b=gate.jet(i,j+1);
                check(a.x>b.x && a.vx<0 && a.flow>0 && std::isfinite(a.height+a.vx+a.vy),
                      "flow advances over the apron towards the sill");
                q+=a.flow;
            }
            check(std::abs(q-expected)<.16f*expected,"apron discharge stays bounded across the sluice");
        }
        for (int lane=0;lane<Spillway::lanes;++lane) {
            const auto& inlet=gate.field()[lane];
            const auto& lower=gate.field()[(gate.landingRow()-2)*Spillway::lanes+lane];
            check(inlet.film>0 && std::abs(inlet.z)<thickness*.6f,"coherent inlet at the sill");
            check(inlet.mixedDepth==0.f && lower.mixedDepth>0 && lower.mixedDepth<=lower.thickness,
                  "entrainment starts at the interfaces and cannot exceed the water column");
            const bool separated=lower.film<0;
            const float cover=lower.aeratedCover();
            check(cover>0 && cover<=lower.air && lower.air<=1.f &&
                  inlet.aeratedCover()<.1f,"finite spray between separated jets and clear inlet");
            if (separated) separatedAir+=cover;
            else intactAir+=cover;
            gaps+=separated;
            if (step>0) changed+=separated!=last[lane];
            last[lane]=separated;
            ++samples;
            const auto a=gate.jet(lane,gate.landingRow());
            const auto b=gate.impact(lane);
            const double remaining=(a.vz+b.speed)/9.81;
            check(std::abs(a.x+a.vx*remaining-b.x)<1.e-4 &&
                  std::abs(a.y+a.vy*remaining-b.y)<1.e-4 &&
                  std::abs(a.height+a.vz*remaining-4.905*remaining*remaining)<1.e-4,
                  "ejected droplets and impinging stream share a trajectory");
            const auto crest=gate.impact(lane,.19f);
            const double before=(a.vz+crest.speed)/9.81;
            check(crest.speed<b.speed && crest.flow==b.flow &&
                  std::abs(a.x+a.vx*before-crest.x)<1.e-4 &&
                  std::abs(a.y+a.vy*before-crest.y)<1.e-4 &&
                  std::abs(a.height+a.vz*before-4.905*before*before-.19)<1.e-4,
                  "an elevated wave intercepts a falling jet before still water");
        }
    }
    check(gaps>samples/25 && gaps<samples/2 && changed>samples/40,
          "air gaps open and close during flight");
    check(separatedAir/gaps<intactAir/(samples-gaps) && separatedAir/gaps>.1,
          "separation reduces coverage without cutting away the spray");
    const auto& receiver=gate.receiver();
    check(std::abs(receiver.exchanged()-expected)<PlungePool::volume,
          "the 3D pool passes the full inlet flow within one marker");
    check(receiver.divergenceBefore>0 && receiver.divergenceAfter<.15f*receiver.divergenceBefore,
          "pressure projection removes the bulk of the divergence");
    int rising=0,subsurface=0;
    for (const auto& q:receiver.water()) {
        check(std::isfinite(q.p.x+q.p.y+q.p.z+q.v.x+q.v.y+q.v.z) && q.v.dot(q.v)<225.f,
              "finite velocities in the receiving pool");
        rising+=q.p.z>0 && q.v.z>1.2f;
        subsurface+=q.p.z<-.1f && q.v.z<-1.5f;
    }
    check(rising>0 && subsurface>0,"jet plunges and returns above the free surface");
    LiquidSurface active;
    active.build(gate,.027f);
    const auto firstCount=active.vertices.size();
    float minBreak=1.f, maxBreak=0.f;
    for (const auto& v:active.vertices) {
        check(v.breakup>=0 && v.breakup<=1.f && v.thickness>0 &&
              std::isfinite(v.velocity.dot(v.velocity)+v.flight+v.thickness),
              "finite turbulent breakup and optical depth");
        minBreak=std::min(minBreak,v.breakup);
        maxBreak=std::max(maxBreak,v.breakup);
    }
    check(maxBreak-minBreak>.25f,"coherent water and turbulent crests remain distinct");
    double signedVolume=0;
    for (size_t i=0;i<active.triangles.size();i+=3) {
        const auto a=active.vertices.at(active.triangles[i]).position;
        const auto b=active.vertices.at(active.triangles[i+1]).position;
        const auto c=active.vertices.at(active.triangles[i+2]).position;
        signedVolume+=a.dot(c.cross(b))/6.;
    }
    check(signedVolume>.6 && signedVolume<6. && active.triangles.size()/3>124800,
          "the reconstructed water encloses the chute and the free jet");
    const auto top=covered(active,.83f*drop,.84f*width);
    const auto low=covered(active,.19f*drop,.84f*width);
    check(std::all_of(top.begin(),top.end(),[](bool water){return water;}),
          "the upper jet has no spurious holes");
    basin.spillway.advance();
    active.build(gate,.027f);
    check(active.vertices.size()!=firstCount,"free-surface topology changes with the flow");
    const auto later=covered(active,.19f*drop,.84f*width);
    const int holes=std::count(low.begin(),low.end(),false)+std::count(later.begin(),later.end(),false);
    check(holes>0 && holes<int(low.size())/2 && low!=later,
          "openings between lower streams survive meshing and move with the water");
    std::cout<<"FLIP markers "<<receiver.water().size()<<" up "<<rising<<" down "<<subsurface
             <<" triangles "<<active.triangles.size()/3<<" enclosed m3 "<<signedVolume<<'\n';
    std::cout<<"JET separated "<<gaps<<"/"<<samples<<" transitions "<<changed<<'\n';
    float firstX=0, firstFoam=0, firstFroth=0;
    for(int hz:{30,60,120,20}) {
        basin.reset();
        for(int i=1;i<=hz*3;++i) basin.advance(double(i)/hz,1./hz,4.3f);
        check(basin.sample(55.,-112.,p) && p.foam>.04f, "spillway feeds the lake");
        check(basin.sample(54.5,-112.,p) && p.currentX<-.1f && p.foam>.01f, "aerated jet travels downstream");
        float total=0;
        for (int i=0;i<Spillway::lanes;++i) {
            const auto impact=gate.impact(i);
            total+=impact.flow;
            check(std::abs(impact.x-55.)<.4 && std::abs(impact.y+112.)<2.2 &&
                  std::abs(impact.speed-std::sqrt(2.f*9.81f*drop))<.4f,"ballistic jet reaches lake");
        }
        check(std::abs(total-expected)<.00001f,"flow conserved at the lip");
        float lo=1.f, hi=0.f;
        for (int i=0;i<Spillway::lanes;++i) {
            const auto& parcel=gate.field()[Spillway::lanes*34+i];
            check(std::isfinite(parcel.air) && parcel.air>=0 && parcel.air<=1,
                  "bounded entrainment during free fall");
            lo=std::min(lo,parcel.air);
            hi=std::max(hi,parcel.air);
        }
        check(hi-lo>.12f,"flow variation across the falling sheet");
        const float x=gate.field()[Spillway::lanes*34+17].x;
        if(hz==30){reference=p.elevation;firstX=x;firstFoam=p.foam;firstFroth=p.froth;}
        check(std::abs(p.foam-firstFoam)<.0001f && std::abs(p.froth-firstFroth)<.0001f, "spillway foam across frame rates");
        check(std::abs(p.elevation-reference)<.0001 && std::abs(x-firstX)<.00001,
              "steady spillway across frame rates");
    }
    // Maintain a continuous discharge for long enough to establish its
    // mixing zone. The jet must displace water without adding volume.
    pond.build(shelf,-18.f,-12.f,6.f,12.f,.8f,.6f);
    pond.setSpillway(reach,0.,width,drop,speed,thickness);
    double error=0., depression=0., down=0., edgeFoam=0., crestAir=0., tailAir=0.;
    double minBoil=1., maxBoil=0.;
    double roughness=0., tailRoughness=0.;
    int waveSamples=0;
    double filmReturn=0., filmOutside=0., filmEnd=0., filmVariation=0., carriedAir=0.;
    bool testedTrough=false, testedCrest=false;
    for(int i=1;i<=240;++i) {
        pond.advance(i/30.,1./30.,4.3f);
        double sum=0.;
        for (auto& q:pond.surface) {
            sum+=q.elevation*Lake::spacing*Lake::spacing;
            check(std::isfinite(q.elevation+q.foam+q.currentX+q.currentY) &&
                  q.foam>=0 && q.foam<=1 && std::abs(q.elevation)<Lake::maxHeight &&
                  q.froth>=0 && q.froth<=.38 && q.surfaceHeight()>=q.elevation &&
                  q.surfaceHeight()<Lake::maxHeight,
                  "bounded outflow, foam and current");
        }
        error=std::max(error,std::abs(sum));
        if (i<=120) continue;
        check(pond.sample(0,0,p),"wet impact");
        if (!testedTrough && p.surfaceHeight()<-.025f) {
            Plume mist;
            mist.mist({0,0,float(shelf.water)-.01f},{0,0,.4f},.000001f);
            mist.advance(shelf,{},.01f,&pond);
            check(!mist.empty(),"spray survives inside the depression below still water");
            testedTrough=true;
        }
        depression-=p.elevation/120.;
        crestAir+=p.froth/120.;
        minBoil=std::min(minBoil,double(p.froth));
        maxBoil=std::max(maxBoil,double(p.froth));
        check(p.surfaceHeight()>p.elevation+.02 && pond.intersect(0,0,1,0,0,-1,hit)
              && std::abs(1.-2.*hit-p.elevation)<.001,
              "entrained air cannot move the liquid collision plane");
        check(pond.sample(-1,0,p),"wet mixing zone");
        if (!testedCrest && p.surfaceHeight()>.025f) {
            Plume mist;
            mist.mist({-1,0,float(shelf.water)+.02f},{0,0,-4.f},.000001f);
            mist.advance(shelf,{},.003f,&pond);
            check(mist.empty(),"a returning crest collects descending mist above still water");
            testedCrest=true;
        }
        down+=p.foam/120.;
        check(pond.sample(-4,0,p),"wet outflow tail");
        edgeFoam+=p.foam/120.;
        tailAir+=p.froth/120.;
        // The pressure grid ends 1.7 m downstream. Surface bubbles must
        // cross it, disperse unevenly and decay before the patch ends.
        const auto& film=pond.spillway.surfaceFoam();
        constexpr int size=Spillway::poolSize, at=(size/2)*size+size*3/4;
        constexpr int beyond=at-int(2.f/Spillway::cell);
        // A single smooth bulge can move up and down and pass a point
        // test. Measure local relief across the centre of the return flow.
        const auto& water=pond.spillway.pool();
        auto reliefSquared=[&](int n) {
            const float delta=water[n]-.25f*(water[n-1]+water[n+1]+water[n-size]+water[n+size]);
            return delta*delta;
        };
        for (int j=-size/8;j<=size/8;++j) for (int i=0;i<=4;++i) {
            roughness+=reliefSquared(at+j*size-i);
            tailRoughness+=reliefSquared(beyond+j*size-i);
            ++waveSamples;
        }
        // The plunging core carries air down. It vents in the return
        // current between the foot of the sheet and the outlet.
        filmReturn+=film[at-int(1.25f/Spillway::cell)]/120.;
        filmOutside+=film[beyond]/120.;
        carriedAir+=pond.spillway.froth(-2.,0.)/120.;
        filmEnd+=film[at-int(5.f/Spillway::cell)]/120.;
        filmVariation+=std::abs(film[beyond]-film[beyond+size*15])/120.;
        check(std::all_of(film.begin(),film.end(),[](float f){return f>=0.f && f<=1.f;}),
              "bounded surface bubble coverage");
    }
    check(error<.00001 && depression>.01 && down>edgeFoam+.1 && edgeFoam>0.,
          "steady jet conserves volume and carries air downstream");
    check(testedTrough && testedCrest,"mist reaches both sides of the still-water datum");
    check(crestAir>.04 && tailAir<.01, "extra air volume collapses downstream");
    check(maxBoil-minBoil>.06,"the surface rises and falls at the impact");
    const double localRms=std::sqrt(roughness/waveSamples);
    const double tailRms=std::sqrt(tailRoughness/waveSamples);
    std::cout<<"JET local relief RMS m at impact/outlet "<<localRms<<"/"<<tailRms<<'\n';
    check(localRms>.1*crestAir && localRms<.5*crestAir && tailRms<.2*localRms,
          "individual waves break up the return flow and subside downstream");
    std::cout<<"JET surface film at 1.25/2/5 m "<<filmReturn<<"/"<<filmOutside<<"/"<<filmEnd
             <<" transverse variation "<<filmVariation<<'\n';
    check(filmReturn>filmOutside && filmOutside>.02 && filmEnd<.01 && filmVariation>.002,
          "surface bubbles leave the pressure grid on the outflow");
    check(carriedAir>.005 && carriedAir<crestAir && tailAir<.1*carriedAir,
          "submerged air crosses the outlet and vents progressively downstream");
    std::cout<<"JET boil height m "<<minBoil<<" to "<<maxBoil<<'\n';
    pond.reset();
    check(pond.spillway.receiver().exchanged()==0,"reset clears the pool discharge");
    for (float h:pond.spillway.surfaceFoam()) check(h==0,"reset clears the surface bubbles");
    check(pond.sample(0,0,p) && p.froth==0 && p.foam==0, "reset clears entrained air");
    std::cout<<"JET froth cm "<<100.*crestAir<<" depression cm "<<100.*depression<<" foam 1m/4m "<<down<<"/"<<edgeFoam
             <<" volume error m3 "<<error<<'\n';
    std::cout<<"LAKE "<<lake.width<<" x "<<lake.height<<" calm/breeze/windy RMS m "
             <<calm<<' '<<breeze<<' '<<windy<<'\n';
}
static void testHunter(const std::string& folder,std::istream& input) {
    auto bytes=readBytes(folder+"/hunter.bin");
    Blob raw{bytes.data(),bytes.size()};
    size_t channels, sections;
    input >> channels >> sections;
    std::vector<Skin> skins(sections);
    for (auto& skin:skins) {
        auto& a=skin.surface;
        a.data=raw;
        input >> a.start >> a.count >> a.indices >> skin.rigid >> skin.joints >> skin.weights >> skin.blink;
        if (!skin.valid(channels)) { check(false,"driver surface"); return; }
    }
    size_t count; input>>count;
    for (size_t c=0;c<count;++c) {
        std::string name;
        Clip clip;
        input>>name>>clip.offset>>clip.frames>>clip.duration;
        if (!clip.valid(raw,channels)) { check(false,"clip length");return; }
        std::vector<Matrix> palette(channels);
        double high=-100, low=100, maxSpan=0;
        for (size_t frame=0;frame<clip.frames;++frame) {
            double phase=(frame+.35)/clip.frames;
            for(size_t j=0;j<channels;++j) palette[j]=clip.sample(raw,channels,j,phase);
            for(auto& skin:skins) {
                for(size_t i=0;i<skin.surface.count;++i) {
                    Vec3f p,n;
                    skin.deform(i,palette.data(),frame==1?1.f:0.f,p,n);
                    high=std::max(high,double(p.y));
                    low=std::min(low,double(p.y));
                    maxSpan=std::max(maxSpan,std::hypot(double(p.x),double(p.z)));
                    if (!std::isfinite(p.x+p.y+p.z+n.x+n.y+n.z) || std::abs(n.dot(n)-1.f)>.01f) {
                        check(false,"skin binding or normal");return;
                    }
                }
            }
        }
        std::cout<<"Pose "<<name<<" m "<<low<<" .. "<<high<<" reach "<<maxSpan<<'\n';
        check(high>1.35 && high<2.33 && low>-.44 && low<.44 && maxSpan<1.55,"posed dimensions");
    }
}
static void testCameraAndBanks(const Ground& g, const Scout& s) {
    Motion m;
    m.reset(g,s);
    const auto start=s.start;
    const double eye=m.floor+3.04;
    check(m.boomLimit(g,start,eye,9.55)>9.54,"unobstructed opening camera");
    m.view=1.5707963267948966;
    m.pitch=0.;
    const double clipped=m.boomLimit(g,start,eye,16.);
    check(clipped>8. && clipped<10.,"trunk retracts camera before crossing");
    check(m.changeSeat(g),"dismount for shoulder camera");
    const Point gap=m.walker-m.hull;
    m.view=std::atan2(-gap.x,-gap.z);
    check(m.boomLimit(g,m.walker,g.height(m.walker)+1.67,3.35)<2.4,"on foot camera avoids armour");
    m.reset(g,s);
    std::mt19937 random(971);
    size_t transitions=0;
    for (int segment=0;segment<360;++segment) {
        Controls input;
        input.throttle=segment%5==0?-1.:1.;
        input.boost=(random()%2)!=0;
        input.brake=segment%7==0;
        input.orbit=segment%13==0;
        input.lateral=segment%11==0?1.:0.;
        m.look(double(int(random()%500)-250)*.008,double(int(random()%100)-50)*.009,input.orbit);
        for (int frame=0;frame<30;++frame) {
            m.advance(g,input,1./60);
            if (!g.clear(m.hull,m.yaw,true) || m.speed>s.boost+.00001 || m.speed<-s.reverse-.00001 ||
                !std::isfinite(m.floor+m.slopeBack+m.slopeSide+m.cameraYaw()+m.cameraPitch())) {
                check(false,"ground, pose and speed limits on long mixed route");
                return;
            }
            if (m.walking && !g.clear(m.walker,m.facing,false)) {
                check(false,"foot position left playable ground"); return;
            }
        }
        if (input.brake || m.stopped) {
            if(m.changeSeat(g))++transitions;
            if(m.walking && (m.walker-m.hull).length()>4.8)m.reset(g,s);
        }
        if (segment%29==28)m.reset(g,s);
    }
    check(transitions>10,"repeated seat changes on mixed route");
    std::cout<<"Mixed route 10800 frames, seat changes "<<transitions<<'\n';
}
int main(int argc,char**argv) {
    if(argc!=2)return 2;
    const std::string folder=argv[1];
    auto bytes=readBytes(folder+"/ground.bin");
    Ground g;
    if(!g.load(bytes.data(),bytes.size()))return 3;
    check(!g.load(bytes.data(),bytes.size()-1),"reject partial terrain");
    testPlume(g);
    testRelief();
    testWindSea();
    testPlunge();
    testLake(g);
    Scout s;
    std::cin >> s.start.x >> s.start.z >> s.yaw >> s.viewYaw >> s.pitch >> s.cruise >> s.reverse >> s.boost >>
        s.length >> s.gauge >> s.radius >> s.wheelRadius >> s.beltHeight >> s.shoes;
    if(!s.valid())return 4;
    check(std::abs(g.height({-120,-26})-1.6)<.35,"waterline survey");
    check(g.clear(s.start,s.yaw,true),"spawn clearance");
    check(!g.clear({-115.,-75.},0,true),"lake blocks tank");
    check(!g.clear({-115.,22.},0,true),"tree at ridge");
    Motion t;
    t.reset(g,s);
    // Contact belongs to the actual substep. A braking probe several metres
    // ahead mustn't wake a distant prop, and reverse must free a blocked tank.
    int bodyHits=0;
    t.yaw=s.viewYaw;
    t.contact=[&](Point at,double) {
        if (s.start.z-at.z<3.) return false;
        ++bodyHits;
        return true;
    };
    for (int i=0;i<24;++i) t.advance(g,{1,0},1./60.);
    check(bodyHits==0,"no contact before reaching a target");
    for (int i=0;i<100;++i) t.advance(g,{1,0},1./60.);
    check(bodyHits>0 && t.stopped && t.speed==0 && s.start.z-t.hull.z<=3.,"wall blocks hull");
    for (int i=0;i<60;++i) t.advance(g,{-1,0},1./60.);
    check(t.speed<-3.9 && s.start.z-t.hull.z<1.,"reverse away from the wall");
    t.reset(g,s);
    const double before=t.floor;
    int contacts=0;
    t.wheelHeight=[&](Point pt){ ++contacts; return g.height(pt)+.024; };
    for(int i=0;i<30;++i)t.advance(g,{},1./60.);
    check(contacts>=12*30 && std::abs(t.floor-before-.024)<.0001,"all wheels use detailed ground");
    for(int hz : {30,60,120}) {
        t.reset(g,s);
        const double dt=1./hz;
        for(int i=0;i<4*hz;++i)t.advance(g,{1,0},dt);
        std::cout<<hz<<" Hz ridge "<<t.hull.x<<" "<<t.hull.z<<" m  "<<t.speed*3.6<<" km/h\n";
        check(std::abs(t.speed*3.6-24)<.02,"cruise held");
        check(std::abs(t.yaw-s.viewYaw)<.005,"W aims chassis toward view");
        check(!t.changeSeat(g),"no dismount at speed");
        for(int i=0;i<9*hz;++i)t.advance(g,{1,0,false,true},dt);
        check(t.speed<.05 && g.height(t.hull)>=g.water,"stop short of shore");
        check(g.clear(t.hull,t.yaw,true),"no submerged hull");
        for(int i=0;i<hz;++i)t.advance(g,{-1,0},dt);
        check(t.speed<-3.9,"reverse from shoreline");
        for(int i=0;i<hz;++i)t.advance(g,{0,0,true},dt);
        check(t.speed==0. && t.changeSeat(g),"exit at rest");
        const Point outside=t.walker;
        for(int i=0;i<hz;++i)t.advance(g,{0,1},dt);
        check((t.walker-outside).length()>1.4,"walk beside tank");
        for(int i=0;i<2*hz;++i)t.advance(g,{0,1,false,true},dt);
        check(!t.changeSeat(g),"no remote boarding");
        for(int side=0;side<2;++side) {
            Contact prev=t.shoe(side,s.shoes-1);
            for(int j=0;j<s.shoes;++j) {
                Contact p=t.shoe(side,j);
                double dist=std::hypot(p.y-prev.y,p.z-prev.z);
                check(std::abs(dist-s.loop()/s.shoes)<.025,"continuous tread");
                prev=p;
            }
        }
    }
    t.reset(g,s);
    check(t.changeSeat(g)&&t.changeSeat(g),"exit and reboard");
    t.look(2.86,2.,false);
    t.advance(g,{1,0},.016);
    check(t.speed==0 && std::abs(t.turret-s.viewYaw)<.01 && t.pitch<=.44,"pivot first, limited traverse and pitch");
    t.reset(g,s);
    const double saved=t.view;
    t.look(1.2,.35,true);
    check(t.view==saved && t.cameraYaw()!=saved && t.pitch==s.pitch &&
          t.cameraPitch()>s.pitch+.3,"free look independent");
    for(int i=0;i<60;++i)t.advance(g,{},1./60);
    check(std::abs(t.orbitOffset)+std::abs(t.orbitPitch)<.001,"free look return");
    t.reset(g,s);
    t.view=0;
    for(int i=0;i<140;++i)t.advance(g,{1,0,false,true},1./60);
    check(t.speed>10,"only Shift reaches boost");
    testCameraAndBanks(g,s);
    testHunter(folder,std::cin);
    if(!std::cin) return 5;
    std::cout<<"MOTION failures="<<faults<<'\n';
    return faults?1:0;
}
