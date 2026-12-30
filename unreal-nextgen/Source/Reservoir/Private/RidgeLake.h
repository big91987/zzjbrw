#pragma once

#include "RidgeWind.h"
#include "RidgeSpillway.h"
#include "ReservoirStreams.h"
#include <algorithm>
#include <functional>
#include <span>
#include <vector>

namespace ridge {
struct Ground;

// Metres in the engine's horizontal plane (+X north, +Y east). The same
// samples drive mesh displacement, normals and the waterline on rigid bodies.
struct Lake {
    struct Sample {
        float elevation = 0, verticalSpeed = 0, wind = 0, foam = 0, recentHigh = -.45f, exposure = 0;
        float currentX = 0, currentY = 0;
        // Local rise from aeration and returning jets. These displacements
        // of the mixing layer do not add lake water or support a hull.
        float froth = 0;
        float surfaceHeight() const { return std::min(Lake::maxHeight, elevation+froth); }
    };
    static constexpr float spacing = .38f, maxHeight = .45f;
    float x0 = 0, y0 = 0;
    int width = 0, height = 0;
    std::vector<Sample> surface;
    // Non-overlapping gravity and gravity-capillary bands. The finer band
    // contributes slope and variance below the mesh resolution.
    WindSea chop{256,17.408f}, ripple{128,1.376f};
    Spillway spillway;
    double secondsSinceStep() const { return remainder; }

    // World metres, Z relative to the still lake. Returns displaced wet cells.
    struct BedTriangle { Vec3f a, b, c; };
    int build(const Ground& ground, float minX, float minY, float maxX, float maxY,
              float windX, float windY, std::span<const BedTriangle> rocks = {},
              const std::function<float(float,float)>& bedDepth = {});
    // Resurvey only the footprint of a cut. Return newly flooded cells.
    int excavate(float x, float y, float radius, const std::function<float(float,float)>& bedDepth);
    void setSpillway(double lipX, double lipY, float widthMetres,
                     float height, float speed, float thickness);
    void reset();
    int steps(double dt) const;
    void advance(double time, double dt, float windSpeed, std::span<Spillway> prepared = {});
    bool sample(double x, double y, Sample& out) const;
    void disturb(double x, double y, float radius, float speed, float air=0.f);
    // First air-to-water contact, heights relative to the reservoir datum.
    bool intersect(double x, double y, double z, double endX, double endY, double endZ,
                   double& fraction) const;

private:
    struct Cell {
        float depth = 0, fetch = 0, c2 = 0, damping = 0;
        float displacement = 0, jet = 0;
        // Discharge per metre of face (m²/s). A pair of neighbouring
        // cells shares one value, owned by the cell on the negative side.
        float fluxX = 0, fluxY = 0;
    };
    std::vector<Cell> cells;
    std::vector<std::pair<int,float>> oldDepth;
    std::vector<int> bank;
    std::vector<std::pair<int,int>> damp;

    float dirX = 1, dirY = 0;
    double remainder = 0;
    std::vector<int> downstream;
    void updateBanks();
    void updateCurrent();
    void discharge();
    bool moving = false, first = true;
    void propagate();
};
}
