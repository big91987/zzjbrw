#include "RidgeLake.h"
#include "RidgeMotion.h"

#include <algorithm>
#include <cmath>

namespace ridge {
namespace {
constexpr float gravity = 9.81f;
constexpr double interval = 1. / Spillway::hz;
}

int Lake::build(const Ground& ground, float minX, float minY, float maxX, float maxY,
                float windX, float windY, std::span<const BedTriangle> rocks,
                const std::function<float(float,float)>& bedDepth) {
    x0 = minX;
    y0 = minY;
    width = 1 + int(std::ceil((maxX - minX) / spacing));
    height = 1 + int(std::ceil((maxY - minY) / spacing));
    const float length = std::hypot(windX, windY);
    dirX = length > 0 ? windX / length : 1.f;
    dirY = length > 0 ? windY / length : 0.f;
    spillway = {};
    oldDepth.clear();
    cells.assign(width * height, {});
    surface.resize(cells.size());
    for (int j=1; j<height-1; ++j)
        for (int i=1; i<width-1; ++i) {
            const float x=x0+spacing*i, y=y0+spacing*j;
            const float survey=float(ground.water - ground.height({y,-x}));
            cells[j*width+i].depth = bedDepth && std::abs(survey)<1.25f ? bedDepth(x,y) : survey;
        }

    // Project the actual placed triangles, retaining the highest solid surface
    // under each sample. Overlapping outcrops must give the same result in
    // either order. A mesh's rectangular bounds alone would close side channels.
    int blocked = 0;
    for (const auto& [a,b,c] : rocks) {
        const Vec3f ab=b-a, ac=c-a;
        const float det=ab.x*ac.y-ab.y*ac.x;
        if (std::abs(det)<1.e-8f) continue;
        const int left=std::max(1,int(std::ceil((std::min({a.x,b.x,c.x})-x0)/spacing)));
        const int right=std::min(width-2,int(std::floor((std::max({a.x,b.x,c.x})-x0)/spacing)));
        const int top=std::max(1,int(std::ceil((std::min({a.y,b.y,c.y})-y0)/spacing)));
        const int bottom=std::min(height-2,int(std::floor((std::max({a.y,b.y,c.y})-y0)/spacing)));
        for (int j=top; j<=bottom; ++j) for (int i=left; i<=right; ++i) {
            const float x=x0+i*spacing-a.x, y=y0+j*spacing-a.y;
            const float u=(x*ac.y-y*ac.x)/det, v=(ab.x*y-ab.y*x)/det;
            if (u<-.00001f || v<-.00001f || u+v>1.00001f) continue;
            const float level=a.z+ab.z*u+ac.z*v;
            auto& depth=cells[j*width+i].depth;
            if (depth>0 && level>=0) ++blocked;
            depth=std::min(depth,-level);
        }
    }
    updateBanks();
    reset();
    return blocked;
}

int Lake::excavate(float x, float y, float radius, const std::function<float(float,float)>& bedDepth) {
    const int left=std::max(1,int(std::ceil((x-radius-x0)/spacing)));
    const int right=std::min(width-2,int(std::floor((x+radius-x0)/spacing)));
    const int top=std::max(1,int(std::ceil((y-radius-y0)/spacing)));
    const int bottom=std::min(height-2,int(std::floor((y+radius-y0)/spacing)));
    const size_t before=oldDepth.size();
    int flooded=0;
    for (int j=top; j<=bottom; ++j) for (int i=left; i<=right; ++i) {
        const float px=x0+i*spacing, py=y0+j*spacing;
        if ((px-x)*(px-x)+(py-y)*(py-y)>radius*radius) continue;
        const int n=j*width+i;
        auto& c=cells[n];
        const float depth=bedDepth(px,py);
        if (!(depth>c.depth+.001f) || !std::isfinite(depth)) continue;
        oldDepth.emplace_back(n,c.depth);
        if (c.depth<=0.f && depth>0.f) {
            ++flooded;
            surface[n]={};
        }
        c.depth=depth;
    }
    if (before!=oldDepth.size()) {
        updateBanks();
        updateCurrent();
    }
    return flooded;
}

void Lake::updateBanks() {
    for (auto& c:cells) c.fetch=c.c2=c.damping=0.f;
    // The wind spectrum spreads energy as cos^4 of the angle from the wind.
    // Integrate fetch over that same fan. A single ray casts an infinitely
    // sharp stripe of calm water behind even the narrowest rock.
    std::vector<float> travel(cells.size(), 0.f);
    // Reverse rays estimate the smaller, returning swell after reflection
    // and scattering at the opposing bank. Both paths stop at solid rock.
    std::vector<float> back(cells.size(), 0.f);
    float weights = 0.f;
    for (int ray=-8; ray<=8; ++ray) {
        const float angle = ray * (3.141592654f/18.f);
        const float co = std::cos(angle), sn = std::sin(angle);
        const float w = co*co*co*co;
        weights += w;
        for (float direction : {1.f,-1.f}) {
        const float dx = direction*(dirX*co-dirY*sn), dy = direction*(dirY*co+dirX*sn);
        // Sweep from upwind. The preceding grid line is already solved.
        // Interpolate the two bracketing distances, stopping at dry cells.
        const int sx = dx < 0 ? -1 : 1, sy = dy < 0 ? -1 : 1;
        const bool alongX = std::abs(dx) >= std::abs(dy);
        const int up = alongX ? sx : sy*width;
        const float major = alongX ? std::abs(dx) : std::abs(dy);
        const float fraction = std::abs(alongX ? dy : dx) / major;
        const float ds = spacing/major;
        for (int j=sy>0 ? 1 : height-2; j>0 && j<height-1; j+=sy) {
            for (int i=sx>0 ? 1 : width-2; i>0 && i<width-1; i+=sx) {
                const int n = j*width+i;
                if (cells[n].depth <= 0) continue;
                auto distance = [&](int k) { return travel[k]>0 ? travel[k]+ds : .5f*ds; };
                const float a = distance(n-up), b = distance(n-sx-sy*width);
                travel[n] = a + fraction*(b-a);
                if (direction>0.f) cells[n].fetch += w*travel[n];
                else back[n] += w*travel[n];
            }
        }
        }
    }
    float maxFetch = 0;
    for (auto& c:cells) {
        if (c.depth <= 0) continue;
        c.fetch /= weights;
        maxFetch = std::max(maxFetch, c.fetch);
        // Phase speed at 1.3 rad/m approaches sqrt(g * depth) in the shallows.
        c.c2 = gravity * std::tanh(1.3f * c.depth) / 1.3f;
        c.damping = float(std::exp(-interval * (.97f + 2.4f * std::exp(-c.depth * 2.f))));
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
    for (size_t i=0;i<cells.size();++i) {
        auto& c=cells[i];
        if (c.depth<=0.f) continue;
        // Conserve wave energy flux as the gravity-wave group speed falls.
        // Short waves continue to form locally under a breeze.
        const float shoaling=std::pow(std::max(.23f,std::tanh(3.8f*c.depth)),-.25f);
        c.fetch = shoaling*std::sqrt((c.fetch+.12f*back[i]/weights+1.f)/(reach+1.f));
    }
    // Spread the damp fringe through the first metre of porous ground.
    // Record a wet-side parent per cell, so drying never imports the dry
    // sentinel and no water volume is assigned to these outer nodes.
    damp.clear();
    std::vector<int> edge=bank;
    std::vector<bool> seen(cells.size(),false);
    for (int k:edge) seen[k]=true;
    for (int layer=0; layer<3; ++layer) {
        std::vector<int> next;
        for (int n:edge) for (int k : {n-1,n+1,n-width,n+width}) {
            if (k<width || k>=width*(height-1) || k%width==0 || k%width==width-1 ||
                seen[k] || cells[k].depth>0 || cells[k].depth<-.65f) continue;
            seen[k]=true;
            damp.emplace_back(k,n);
            next.push_back(k);
        }
        edge.swap(next);
    }
    chop.configure(dirX,dirY,reach,0.f);
    ripple.configure(dirX,dirY,reach,chop.limit());
}

void Lake::setSpillway(double lipX, double lipY, float widthMetres,
                       float heightMetres, float speed, float thickness) {
    spillway.configure(lipX,lipY,widthMetres,heightMetres,speed,thickness);
    reset();
}

void Lake::reset() {
    if (!oldDepth.empty()) {
        for (auto it=oldDepth.rbegin(); it!=oldDepth.rend(); ++it) cells[it->first].depth=it->second;
        oldDepth.clear();
        updateBanks();
    }
    spillway.reset([&](float x,float y) {
        const float u=float(spillway.landingX()+x-x0)/spacing;
        const float v=float(spillway.landingY()+y-y0)/spacing;
        if (u<0 || v<0 || u>=width-1 || v>=height-1) return 0.f;
        const int n=int(u)+int(v)*width;
        auto row=[&](int a) { return std::lerp(cells[a].depth,cells[a+1].depth,u-int(u)); };
        return std::lerp(row(n),row(n+width),v-int(v));
    });
    chop.advance(0,0);
    ripple.advance(0,0);
    for (Cell& c : cells) c.displacement = c.fluxX = c.fluxY = c.jet = 0.f;
    std::fill(surface.begin(), surface.end(), Sample{});
    updateCurrent();
    remainder = 0;
    moving = false;
    first = true;
}

void Lake::updateCurrent() {
    downstream.clear();
    if (!spillway.field().empty()) {
        for (int j=1;j<height-1;++j) for (int i=1;i<width-1;++i) {
            const int n=j*width+i;
            if (cells[n].depth<=0.f) continue;
            cells[n].jet=spillway.current(x0+i*spacing,y0+j*spacing);
            if (cells[n].jet<0.f) downstream.push_back(n);
        }
    }
}

void Lake::discharge() {
    // Along -X, the upwind cell has a larger index and is still unmodified.
    for (int n:downstream) {
        auto& s=surface[n];
        const float fraction=std::min(1.f,-cells[n].jet*float(interval)/spacing);
        // Use the preceding column even for lateral mixing, so this update
        // is independent of the order of the cells across the current.
        const float cross=std::clamp(.12f+std::abs(s.currentY)*.15f,.12f,.38f);
        const float incoming=surface[n+1].foam*(1.f-2.f*cross)+
            cross*(surface[n+1-width].foam+surface[n+1+width].foam);
        s.foam+=(incoming-s.foam)*fraction;
        s.froth=spillway.froth(x0+(n%width)*spacing,y0+(n/width)*spacing);
    }
    // Combine neighbouring streams within one solver cell. Incoming
    // vertical momentum drives a depression and a compensating rim.
    constexpr int group=Spillway::lanes/32;
    constexpr float radius=.38f;
    const float mixingVolume=3.14159265f*radius*radius*.45f;
    for (int i=0;i<Spillway::lanes;i+=group) {
        float flow=0, momentum=0, air=0;
        double x=0, y=0;
        for (int j=0;j<group;++j) {
            const auto a=spillway.impact(i+j);
            x+=a.x*a.flow; y+=a.y*a.flow;
            flow+=a.flow;
            momentum+=a.speed*a.flow;
            air+=a.flow*a.air;
        }
        const float impulse=momentum*float(interval)/mixingVolume;
        x/=flow; y/=flow;
        disturb(x,y,radius,impulse,.59f*impulse*air/flow);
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

int Lake::steps(double dt) const {
    return int((remainder+std::clamp(dt,0.,.125)+1.e-10)/interval);
}

void Lake::advance(double time, double dt, float windSpeed, std::span<Spillway> prepared) {
    const double step = std::clamp(dt, 0., .125);
    if (moving || !spillway.field().empty()) {
        const int count=steps(dt);
        remainder += step;
        for (int i=0; i<count; ++i) {
            // Apply identical impulses at identical simulation times at all
            // rendering rates, including frames spanning two solver steps.
            if (!spillway.field().empty())
            {
                const float decay=std::exp(-.85f*float(interval));
                for (int n:downstream) surface[n].foam*=decay;
                // Discharge flows one way into this lake. A prepared
                // step supplies exactly the same boundary data as an
                // inline solve. Never skip an intermediate impulse.
                if (i<int(prepared.size())) std::swap(spillway,prepared[i]);
                else spillway.advance();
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
            p.exposure = std::min(1.5f, gust*c.fetch);
            const float h = std::clamp(c.displacement,
                                       -std::min(maxHeight,c.depth*.85f), maxHeight);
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
    // Extrapolate wave motion into the last partial cell at the bank.
    // Interpolate crests only from wet neighbours, never across a dry island.
    for (const int n : bank) {
        float crest=0.f, exposure=0.f, rise=0.f, count=0.f;
        for (int v=-width; v<=width; v+=width)
            for (int u=-1; u<=1; ++u) {
                const int k = n+v+u;
                if (cells[k].depth<=0) continue;
                crest = std::max(crest, surface[k].recentHigh);
                exposure += surface[k].exposure;
                rise += surface[k].elevation;
                count += 1.f;
            }
        Sample& s=surface[n];
        s.exposure=exposure/count;
        s.elevation=rise/count;
        s.recentHigh=std::max(crest, s.recentHigh - .004f*float(step));
    }
    for (const auto& [n,parent]:damp)
        surface[n].recentHigh=surface[parent].recentHigh-.025f;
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
           blend(surface,&Sample::currentX), blend(surface,&Sample::currentY),
           spillway.froth(x,y)};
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
