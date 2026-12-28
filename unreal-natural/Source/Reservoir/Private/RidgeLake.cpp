#include "RidgeLake.h"
#include "RidgeMotion.h"

#include <algorithm>
#include <cmath>

namespace ridge {
namespace {
constexpr float gravity = 9.81f;
constexpr double interval = 1. / Spillway::hz;
}

void Lake::build(const Ground& ground, float minX, float minY, float maxX, float maxY,
                 float windX, float windY) {
    x0 = minX;
    y0 = minY;
    width = 1 + int(std::ceil((maxX - minX) / spacing));
    height = 1 + int(std::ceil((maxY - minY) / spacing));
    const float length = std::hypot(windX, windY);
    dirX = length > 0 ? windX / length : 1.f;
    dirY = length > 0 ? windY / length : 0.f;
    spillway = {};
    cells.assign(width * height, {});
    surface.resize(cells.size());
    float maxFetch = 0;
    // Fetch is the stretch of open water upwind. Follow the surveyed bank,
    // including islands, instead of using distance to the nearest shoreline.
    for (int j = 1; j < height - 1; ++j) {
        for (int i = 1; i < width - 1; ++i) {
            const double x = x0 + spacing * i, y = y0 + spacing * j;
            Cell& c = cells[j * width + i];
            c.depth = float(ground.water - ground.height({y, -x}));
            if (c.depth <= 0) continue;
            float fetch = 0;
            for (float d = 1; d <= std::hypot(maxX-minX,maxY-minY); d += 1.5f) {
                const double u = x - dirX * d, v = y - dirY * d;
                if (u < minX || u > maxX || v < minY || v > maxY || ground.height({v,-u}) >= ground.water) break;
                fetch = d;
            }
            c.fetch = fetch;
            maxFetch = std::max(maxFetch, fetch);
            // Phase speed of a disturbance with representative wave number
            // 1.3 rad/m. In the shallows this converges to sqrt(g * depth).
            c.c2 = gravity * std::tanh(1.3f * c.depth) / 1.3f;
            c.damping = float(std::exp(-interval * (.97f + 2.4f * std::exp(-c.depth * 2.f))));
        }
    }
    // Include the dry corners of partially submerged cells when sampling the
    // wet film. Otherwise bilinear filtering interpolates the dry sentinel
    // into the waterline, moving the film several decimetres below the bank.
    bank.clear();
    for (int j = 1; j < height-1; ++j) {
        for (int i = 1; i < width-1; ++i) {
            const int n = j*width+i;
            if (cells[n].depth > 0) continue;
            bool adjacent = false;
            for (int v=-width; v<=width; v+=width)
                for (int u=-1; u<=1; ++u) adjacent |= cells[n+v+u].depth > 0;
            if (adjacent) bank.push_back(n);
        }
    }
    // Spectrum at the exposed reach. Local energy falls in proportion to
    // the effective upwind distance, including the lee of each island.
    const float reach = std::max(1.f,maxFetch*.75f);
    for (auto& c:cells) if (c.depth>0.f) c.fetch = std::sqrt((c.fetch+1.f)/(reach+1.f));
    chop.configure(dirX,dirY,reach,0.f);
    ripple.configure(dirX,dirY,reach,chop.limit());
    reset();
}

void Lake::setSpillway(double lipX, double lipY, float widthMetres,
                       float heightMetres, float speed, float thickness) {
    spillway.open(lipX,lipY,widthMetres,heightMetres,speed,thickness);
    reset();
}

void Lake::reset() {
    spillway.reset();
    chop.advance(0,0);
    ripple.advance(0,0);
    for (Cell& c : cells) c.displacement = c.fluxX = c.fluxY = c.jet = 0.f;
    std::fill(surface.begin(), surface.end(), Sample{});
    downstream.clear();
    if (!spillway.field().empty()) {
        for (int j=1;j<height-1;++j) for (int i=1;i<width-1;++i) {
            const int n=j*width+i;
            if (cells[n].depth<=0.f) continue;
            cells[n].jet=spillway.current(x0+i*spacing,y0+j*spacing);
            if (cells[n].jet<0.f) downstream.push_back(n);
        }
    }
    remainder = 0;
    moving = false;
    first = true;
}

void Lake::discharge() {
    spillway.advance();
    // Along -X, the upwind cell has a larger index and is still unmodified.
    for (int n:downstream) {
        auto& s=surface[n];
        const float fraction=std::min(1.f,-cells[n].jet*float(interval)/spacing);
        s.foam+=(surface[n+1].foam-s.foam)*fraction;
    }
    // Combine neighbouring streams within one solver cell. Incoming
    // vertical momentum drives a depression and a compensating rim.
    constexpr int group=4;
    constexpr float radius=.53f;
    const float mixingVolume=3.14159265f*radius*radius*.45f;
    for (int i=0;i<Spillway::lanes;i+=group) {
        float flow=0, momentum=0;
        double x=0, y=0;
        for (int j=0;j<group;++j) {
            const auto a=spillway.impact(i+j);
            x+=a.x*a.flow; y+=a.y*a.flow;
            flow+=a.flow;
            momentum+=a.speed*a.flow;
        }
        const float impulse=momentum*float(interval)/mixingVolume;
        disturb(x/flow,y/flow,radius,impulse,2.f*impulse);
    }
}

void Lake::disturb(double x, double y, float radius, float speed, float air) {
    const float u = float(x - x0) / spacing, v = float(y - y0) / spacing;
    const float r = std::max(radius / spacing, 1.25f);
    if (u < 0 || v < 0 || u > width - 1 || v > height - 1 || speed == 0) return;
    // A pressure pulse moves water across shared faces. The difference
    // between two neighbouring Gaussian samples gives an outward impulse
    // whose divergence is speed*(d²-1)*exp(-d²) in the continuum limit.
    // No water can be transferred to land, even for a pulse on the bank.
    const float pressure = .25f * speed * r*r * spacing;
    for (int j = std::max(0, int(v - 2.8f*r)); j <= std::min(height-1, int(v + 2.8f*r)); ++j) {
        for (int i = std::max(0, int(u - 2.8f*r)); i <= std::min(width-1, int(u + 2.8f*r)); ++i) {
            const int index = j*width+i;
            Cell& c = cells[index];
            if (c.depth <= 0) continue;
            const float d2 = ((u-i)*(u-i) + (v-j)*(v-j)) / (r*r);
            const float influence = std::exp(-d2);
            const float kick = pressure * influence;
            if (cells[index+1].depth>0) c.fluxX += kick;
            if (cells[index-1].depth>0) cells[index-1].fluxX -= kick;
            if (cells[index+width].depth>0) c.fluxY += kick;
            if (cells[index-width].depth>0) cells[index-width].fluxY -= kick;
            Sample& p = surface[index];
            p.foam += (1.f-p.foam)*std::min(1.f,air*influence);
            p.foam = std::max(p.foam, std::min(1.f, std::max(0.f, std::abs(speed)-.26f) * influence));
            moving = true;
        }
    }
}

void Lake::propagate() {
    // Staggered linear shallow-water equations. Dissipation acts on
    // momentum, not on volume. The largest 2-D Courant number is 0.22.
    constexpr float scale = float(interval) / spacing;
    for (int j=1; j<height-1; ++j) for (int i=1; i<width-1; ++i) {
        const int n = j*width+i;
        Cell& c = cells[n];
        if (c.depth<=0) continue;
        auto transfer = [&](float& q, const Cell& next) {
            const float waveSpeed2 = std::min(c.c2,next.c2);
            const float limit = 3.f * waveSpeed2 / gravity;
            q += scale * waveSpeed2 * (c.displacement-next.displacement);
            q = .5f * (c.damping+next.damping) * std::clamp(q,-limit,limit);
        };
        transfer(c.fluxX,cells[n+1]);
        transfer(c.fluxY,cells[n+width]);
    }
    float peak=0;
    for (int j=1; j<height-1; ++j) for (int i=1; i<width-1; ++i) {
        const int n=j*width+i;
        Cell& c=cells[n];
        if (c.depth<=0) continue;
        const float net=cells[n-1].fluxX-c.fluxX + cells[n-width].fluxY-c.fluxY;
        c.displacement += scale*net;
        peak=std::max(peak,std::abs(c.displacement)+.20f*std::abs(net)/spacing);
    }
    if (peak < .00025f) {
        for (Cell& c : cells) c.displacement = c.fluxX = c.fluxY = 0;
        moving=false;
    }
}

void Lake::advance(double time, double dt, float windSpeed) {
    const double step = std::clamp(dt, 0., .125);
    if (moving || !spillway.field().empty()) {
        remainder += step;
        while (remainder + 1.e-10 >= interval) {
            // Apply identical impulses at identical simulation times at all
            // rendering rates, including frames spanning two solver steps.
            if (!spillway.field().empty())
            {
                const float decay=std::exp(-1.55f*float(interval));
                for (int n:downstream) surface[n].foam*=decay;
                discharge();
            }
            if (moving) propagate();
            remainder -= interval;
        }
    }
    chop.advance(time,windSpeed);
    ripple.advance(time,windSpeed);
    const float invDt = !first && dt > .0001 ? float(1./dt) : 0.f;
    const float fade = float(std::exp(-1.55 * step));
    for (int j = 0; j < height; ++j) {
        for (int i = 0; i < width; ++i) {
            const int index = j * width + i;
            const Cell& c = cells[index];
            if (c.depth <= 0) continue;
            Sample& p = surface[index];
            const float x = x0 + i*spacing, y = y0 + j*spacing;
            const float along = x*dirX + y*dirY - float(time)*windSpeed;
            const float across = y*dirX - x*dirY;
            const float gust = 1.f + .24f*std::sin(.19f*along + .09f*across)
                                   + .16f*std::sin(.36f*along - .23f*across);
            p.wind = windSpeed * gust * (.46f + .54f*c.fetch);
            p.exposure = std::min(1.5f, gust*c.fetch) * std::min(1.f,c.depth*6.f);
            const float h = std::clamp(c.displacement,
                                       -std::min(maxHeight, c.depth*.45f), std::min(maxHeight, c.depth*.45f));
            p.verticalSpeed = std::clamp((h - p.elevation) * invDt, -3.f, 3.f);
            p.elevation = h;
            // Keep an exposed film where a crest has just receded.
            const float level = h + p.exposure*chop.sample(x,y).height;
            p.recentHigh = std::max(level, p.recentHigh - .004f * float(step));
            // Convert face discharge to velocity in the effective wave
            // depth. The spillway current is a separate, steady throughflow.
            const float halfInvDepth = .5f*gravity/c.c2;
            p.currentX = c.jet + (c.fluxX+cells[index-1].fluxX)*halfInvDepth;
            p.currentY = (c.fluxY+cells[index-width].fluxY)*halfInvDepth;
            if (c.jet==0.f) p.foam *= fade;
        }
    }
    // Keep the contact line pinned to the still-water level in calm conditions.
    // Interpolate crests only from wet neighbours, never across a dry island.
    for (const int n : bank) {
        float crest = 0.f;
        for (int v=-width; v<=width; v+=width)
            for (int u=-1; u<=1; ++u) {
                const int k = n+v+u;
                if (cells[k].depth>0) crest = std::max(crest, surface[k].recentHigh);
            }
        surface[n].recentHigh = std::max(crest, surface[n].recentHigh - .004f*float(step));
    }
    first = false;
}

bool Lake::sample(double x, double y, Sample& out) const {
    const double u = (x-x0)/spacing, v = (y-y0)/spacing;
    if (u < 0 || v < 0 || u >= width-1 || v >= height-1) return false;
    const int index = int(v)*width+int(u);
    const float a = float(u-int(u)), b = float(v-int(v));
    auto blend = [&](const auto& field, auto member) {
        auto row = [&](int n) { return field[n].*member * (1-a) + field[n+1].*member * a; };
        return row(index)*(1-b) + row(index+width)*b;
    };
    // Use signed clearance on both sides of the bank. Clamping the dry
    // samples to zero causes contacts up to one grid cell onto land.
    const auto waves = chop.sample(x,y);
    const float exposure = blend(surface, &Sample::exposure);
    const float level = blend(surface,&Sample::elevation)+waves.height*exposure;
    if (blend(cells, &Cell::depth)+level <= .01f) return false;
    out = {level, blend(surface,&Sample::verticalSpeed)+waves.speed*exposure,
           blend(surface,&Sample::wind), blend(surface,&Sample::foam),
           blend(surface,&Sample::recentHigh), exposure,
           blend(surface,&Sample::currentX), blend(surface,&Sample::currentY)};
    return true;
}

bool Lake::intersect(double x, double y, double z, double endX, double endY, double endZ,
                     double& fraction) const {
    // Only march the part of the segment within the possible wave envelope.
    // Half-cell steps also catch a crest between two dry endpoints.
    const double dx = endX - x, dy = endY - y, dz = endZ - z;
    if (std::min(z,endZ)>maxHeight || std::max(z,endZ)<-maxHeight) return false;
    double a = 0, b = 1;
    if (std::abs(dz)>1.e-9) {
        const double low = (-maxHeight-z)/dz, high = (maxHeight-z)/dz;
        a = std::max(a, std::min(low,high));
        b = std::min(b, std::max(low,high));
    }
    auto above = [&](double t, double& gap) {
        Sample value;
        if (!sample(x+dx*t, y+dy*t, value)) return false;
        gap = z + dz*t - value.elevation;
        return true;
    };
    const int count = std::max(1, int(std::ceil((b-a)*std::hypot(dx,dy)*2./spacing)));
    double prev = a, gap = 0;
    bool air = above(prev, gap) && gap >= 0;
    for (int i=1; i<=count; ++i) {
        const double t = a + (b-a)*i/count;
        const bool wet = above(t, gap);
        if (wet && gap<=0. && air) {
            double hi = t;
            for (int j=0; j<10; ++j) {
                const double mid = (prev+hi)*.5;
                if (!above(mid, gap)) break;
                if (gap>0) prev=mid;
                else hi=mid;
            }
            fraction = hi;
            return true;
        }
        air = wet && gap>=0.;
        prev = t;
    }
    return false;
}
}
