#pragma once

#include "ReservoirStreams.h"
#include <array>
#include <functional>
#include <span>
#include <vector>

namespace ridge {

// A small, open, three-dimensional receiving pool. Local metres relative
// to the mean landing point, Z up, discharge towards negative X.
class PlungePool {
public:
    struct Particle { Vec3f p, v; float air; };
    static constexpr float dx=.10f, volume=dx*dx*dx/4.f;
    void reset(float width, const std::function<float(float,float)>& bedDepth);
    void advance(std::span<const Particle> incoming,float flow,float dt);
    const std::vector<Particle>& water() const { return liquid; }
    float pressureWeight(float x) const {
        const float f=std::clamp(((x-origin.x)/dx-1.f)/(overlap-1),0.f,1.f);
        return f*f*(3.f-2.f*f);
    }
    static constexpr float ventTime=.43f;
    double exchanged() const { return passed*double(volume); }
    float divergenceBefore=0, divergenceAfter=0;

private:
    // A MAC lattice. The three velocities at (i,j,k) are on the
    // incoming faces. Pressure and the free-surface flag are cell centred.
    struct Face { float speed,weight,change; };
    struct Cell { float pressure,rhs,diagonal; int count; };
    static constexpr int nx=26,outlet=18,overlap=8;
    int ny=0,nz=0,layer=0,depth=0;
    Vec3f origin{};
    std::array<std::vector<Face>,3> faces;
    std::vector<Cell> cells;
    std::vector<Particle> liquid;
    std::vector<int> bottom,wet,drain;
    std::array<std::vector<int>,3> blocked;
    double pending=0;
    int64_t passed=0;
    int column(Vec3f p) const;
    void project(float flow,float dt);
    void transport(float dt);
};
}
