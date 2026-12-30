#include "RidgePlume.h"
#include "RidgeLake.h"
#include "RidgeMotion.h"

#include <algorithm>
#include <cmath>
#include <random>

namespace ridge {
// Approximate visible luminance of an incandescent surface from Planck radiance
// at 555 nm and the effective bandwidth of the photopic response.
float luminance(float t) {
    return t > 900.f ? 1.64e11f/std::expm1(25920.f/t) : 0.f;
}

namespace {
constexpr float pi = 3.14159265f, ambient = 293.f;

Plume::Vec direction(std::minstd_rand& rng) {
    std::uniform_real_distribution<float> unit(0.f, 1.f);
    const float z = 2.f*unit(rng)-1.f, angle = 2.f*pi*unit(rng);
    const float radius = std::sqrt(1.f-z*z);
    return {radius*std::cos(angle), radius*std::sin(angle), z};
}
}

void Plume::burn(Vec site, Vec launch, float radius, float lifetime, uint32_t seed) {
    std::minstd_rand rng(seed);
    std::uniform_real_distribution<float> unit(0.f, 1.f);
    constexpr int jets = 29, perJet = 10;
    // Expanding combustion products entrain cooler air at the boundary.
    // Estimated initial product loading (g/m^3). 8.7 m^2/g is a
    // representative visible specific extinction for flaming smoke.
    const float grams = (4.f/3.f)*pi*radius*radius*radius*5.f;
    const float crossSection = 8.7f*grams/(jets*perJet);
    for (int j=0; j<jets; ++j) {
        const Vec out = direction(rng);
        const float momentum = (.9f+unit(rng)*3.5f)*radius;
        // Fuel-rich pockets entrain different amounts of air.
        const float temperature = unit(rng)<.32f ? 1740.f+unit(rng)*400.f : 650.f+unit(rng)*400.f;
        const float height = std::max(-.45f, out.z);
        for (int i=0; i<perJet; ++i) {
            const Vec v = direction(rng);
            const float r = radius*(.15f+.64f*unit(rng));
            const Vec p{site.x+r*(out.x+.38f*v.x), site.y+r*(out.y+.38f*v.y),
                        site.z+r*(height+.38f*v.z)};
            const float speed = momentum*(2.2f+.9f*unit(rng));
            const Vec vel{launch.x+speed*(out.x+.5f*v.x), launch.y+speed*(out.y+.5f*v.y),
                          launch.z+speed*(height+.5f*v.z)};
            const float rad = radius*(.34f+.27f*unit(rng));
            particles.push_back({p,vel,rad,rad*rad*3.9f,2.8f,crossSection,.21f,.17f,
                                 temperature-ambient,0.f,lifetime*(.78f+.44f*unit(rng))});
        }
    }
}

void Plume::puff(Vec site, Vec launch, float radius, float finalRadius, float drag,
                 float red, float blue, float opacity, float lifetime, uint32_t seed) {
    std::minstd_rand rng(seed);
    std::uniform_real_distribution<float> unit(0.f, 1.f);
    constexpr int count = 17;
    const float tau = -std::log(std::clamp(1.f-opacity,.01f,1.f));
    const float area = pi*radius*radius*tau/count;
    const float diffusion = std::max(.0f, finalRadius*finalRadius-radius*radius)/lifetime;
    for (int i=0; i<count; ++i) {
        Vec n = direction(rng);
        const float d = radius*.62f*unit(rng);
        const float speed = radius*(.5f+unit(rng));
        Vec p{site.x+n.x*d,site.y+n.y*d,site.z+n.z*d};
        Vec vel{launch.x+n.x*speed,launch.y+n.y*speed,launch.z+n.z*speed};
        particles.push_back({p,vel,.7f*radius,.65f*diffusion,drag,area,red,blue,60.f,0.f,lifetime});
    }
}

void Plume::mist(Vec site, Vec launch, float volumeCubicM) {
    if (volumeCubicM <= 0) return;
    // Unresolved spray. For spherical droplets with extinction efficiency
    // near two the total cross section is 3V/d. Only incident light scatters.
    constexpr float settling = 1000.f*9.81f*mistDiameter*mistDiameter/(18.f*1.81e-5f);
    particles.push_back({site,launch,.13f,.29f,4.2f,3.f*volumeCubicM/mistDiameter,
                         .996f,.999f,0.f,0.f,.92f,settling});
}

void Plume::advance(const Ground& ground, Vec air, float dt, const Lake* lake) {
    if (dt <= 0) return;
    Vec lo{1.e8f,1.e8f,1.e8f}, hi{-1.e8f,-1.e8f,-1.e8f};
    float power = 0, area = 0, temp = 0;
    Vec centroid{};
    for (auto& p:particles) {
        p.age += dt;
        if (p.age >= p.lifetime) continue;
        const float rate = std::max(.1f,p.drag), decay = std::exp(-rate*dt);
        const float oldAge = p.age-dt;
        const float cooling = std::max(0.f,p.age-.085f) - std::max(0.f,oldAge-.085f);
        p.heat *= std::exp(-2.3f*cooling);
        const float lift = 9.81f*p.heat/(ambient+p.heat);
        // Integrate linear drag relative to the air and buoyant acceleration.
        auto integrate = [&](float& x, float& v, float equilibrium) {
            x += equilibrium*dt + (v-equilibrium)*(1.f-decay)/rate;
            v = equilibrium + (v-equilibrium)*decay;
        };
        integrate(p.pos.x,p.vel.x,air.x);
        integrate(p.pos.y,p.vel.y,air.y);
        integrate(p.pos.z,p.vel.z,air.z + lift/rate - p.settling);
        // The impact depresses the local surface below still water.
        // Newly rising mist can be airborne inside that depression.
        if (p.settling>0.f && p.pos.z<float(ground.water)+Lake::maxHeight) {
            Lake::Sample water;
            if ((!lake || lake->sample(p.pos.x,p.pos.y,water)) &&
                p.pos.z<float(ground.water)+water.surfaceHeight() && p.vel.z<=water.verticalSpeed) {
                p.age=p.lifetime;
                continue;
            }
        }
        const float floor = float(ground.height({p.pos.y,-p.pos.x}));
        if (p.pos.z < floor) {
            p.pos.z = floor;
            p.vel.z = std::max(0.f,p.vel.z);
        }
        p.radius = std::sqrt(p.radius*p.radius+p.diffusion*dt);
        p.area *= std::exp(-.045f*dt);
        const float radius = p.radius;
        lo.x=std::min(lo.x,p.pos.x-radius); hi.x=std::max(hi.x,p.pos.x+radius);
        lo.y=std::min(lo.y,p.pos.y-radius); hi.y=std::max(hi.y,p.pos.y+radius);
        lo.z=std::min(lo.z,p.pos.z-radius); hi.z=std::max(hi.z,p.pos.z+radius);
        const float cd = p.area*luminance(ambient+p.heat);
        if (cd > 0.f) {
            power += cd;
            area += p.area;
            temp += cd*(ambient+p.heat);
            centroid.x += p.pos.x*cd;
            centroid.y += p.pos.y*cd;
            centroid.z += p.pos.z*cd;
        }
    }
    std::erase_if(particles, [](const Parcel& p) { return p.age >= p.lifetime; });
    candelas=0.f;
    if (empty()) { extent=0.f; return; }
    center = {(lo.x+hi.x)*.5f, (lo.y+hi.y)*.5f, (lo.z+hi.z)*.5f};
    extent = std::max({.4f,hi.x-lo.x,hi.y-lo.y,hi.z-lo.z})*1.12f;
    if (power > .01f) {
        kelvin=temp/power;
        lightCenter={centroid.x/power,centroid.y/power,centroid.z/power};
        float secondMoment=0.f;
        for (const auto& p:particles) {
            const float dx=p.pos.x-lightCenter.x, dy=p.pos.y-lightCenter.y, dz=p.pos.z-lightCenter.z;
            secondMoment += (dx*dx+dy*dy+dz*dz+p.radius*p.radius*.25f)*p.area*luminance(ambient+p.heat);
        }
        sourceRadius = std::sqrt(secondMoment/power);
        // Only the escaping radiance illuminates nearby opaque surfaces.
        const float tau=area/std::max(.001f,pi*sourceRadius*sourceRadius);
        candelas=power*(-std::expm1(-tau))/tau;
    }
}

void Plume::rasterize(std::vector<Voxel>& field) const {
    field.assign(size*size*size, {});
    if (empty()) return;
    const float cell = extent/size;
    for (const auto& p:particles) {
        // Normalized poly6 kernel. Expansion spreads the same cross-section
        // over a larger volume. The outer cells remain empty for interpolation.
        const float h=std::max(p.radius,1.95f*cell);
        const float r=h/cell;
        const float u=(p.pos.x-center.x)/cell+(size-1)*.5f;
        const float v=(p.pos.y-center.y)/cell+(size-1)*.5f;
        const float w=(p.pos.z-center.z)/cell+(size-1)*.5f;
        const float fade=std::min(1.f,(1.f-p.age/p.lifetime)*3.f);
        const float scale=315.f/(64.f*pi*h*h*h)*p.area*fade;
        const float invR2=1.f/(r*r);
        const float radiation=luminance(ambient+p.heat)*.001f;
        for (int z=std::max(1,int(w-r)); z<=std::min(size-2,int(w+r)); ++z)
        for (int y=std::max(1,int(v-r)); y<=std::min(size-2,int(v+r)); ++y) {
            const float yz=1.f-((w-z)*(w-z)+(v-y)*(v-y))*invR2;
            if (yz<=0.f) continue;
            const int row=(z*size+y)*size;
            for (int x=std::max(1,int(u-r)); x<=std::min(size-2,int(u+r)); ++x) {
                const float k=yz-(u-x)*(u-x)*invR2;
                if (k<=0.f) continue;
                const float amount=k*k*k*scale;
                auto& data=field[row+x];
                data.extinction+=amount;
                data.scatterRed+=amount*p.red;
                data.scatterBlue+=amount*p.blue;
                data.emission+=amount*radiation;
            }
        }
    }
}
}
