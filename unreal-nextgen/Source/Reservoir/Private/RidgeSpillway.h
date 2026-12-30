#pragma once

#include "RidgePlunge.h"
#include <array>
#include <random>
#include <vector>

namespace ridge {

// Discharge of a free sheet over a horizontal sill. The inlet is parallel
// to Y and flow is towards -X. Distances and velocities are in SI units.
class Spillway {
public:
    static constexpr int lanes=128, hz=48, rows=hz+1;
    static constexpr int lengthCells=24;
    static constexpr float apron=1.55f;
    // The plunge pool needs much finer sampling than the open lake.
    static constexpr int poolSize=lanes;
    static constexpr float cell=8.f/poolSize;
    struct Parcel {
        float x, y, z, air;
        // Negative values measure separation of neighbouring jets.
        // Their rims and spray still occupy part of a stretched cell.
        float film, thickness, mixedDepth;
        float aeratedCover() const {
            return air*(film<0.f ? 1.f+film : 1.f);
        }
    };
    struct Jet {
        double x, y;
        float height, vx, vy, vz, flow;
    };
    struct Impact { double x, y; float speed, flow, air; };

    void configure(double lipX, double lipY, float width, float drop, float speed, float depth);
    void reset(const std::function<float(float,float)>& bedDepth);
    void advance();
    Impact impact(int lane, float level=0.f) const;
    // Negative rows are cells on the apron, zero is release from the lip.
    Jet jet(int lane, int age) const;
    int landingRow() const { return int(flight*hz+.5f); }
    float discharge() const { return span*thickness*exitSpeed; }
    float current(double x, double y) const;
    const std::vector<Parcel>& field() const { return sheet; }
    double poolX() const { return sourceX-flight*exitSpeed-.75*poolSize*cell; }
    double poolY() const { return sourceY-.5*poolSize*cell; }
    double landingX() const { return sourceX-flight*exitSpeed; }
    double landingY() const { return sourceY; }
    float width() const { return span; }
    float height() const { return fall; }
    float reach() const { return flight*exitSpeed; }
    float speed() const { return exitSpeed; }
    const PlungePool& receiver() const { return basin; }
    float froth(double x, double y) const;
    const std::vector<float>& pool() const { return bubbles; }
    const std::vector<float>& surfaceFoam() const { return foam; }

private:
    struct Outlet { float u=0, v=0, w=0, level=0; };
    using Row = std::array<Outlet,lanes>;
    double sourceX=0, sourceY=0;
    float span=0, fall=0, exitSpeed=0, thickness=0, flight=0;
    float crestHead=0, turbulence=0;
    // Depth and the two horizontal volume fluxes (h, hu, hv) between
    // the raised gate and the end of the apron.
    std::vector<Vec3f> chute, downstream;
    std::vector<Row> inlet;
    void routeToLip(Row& row);
    std::minstd_rand random;
    std::vector<Row> history;
    std::vector<Parcel> sheet;
    PlungePool basin;
    std::vector<float> bubbles, foam;
    // Gas depth and the two components of its flux relative to the current.
    std::vector<Vec3f> surfaceFilm;
    struct Surfacing { float air, vx, vy, vent, depth, pressure; Vec3f carriedFilm; };
    std::vector<Surfacing> rising;
    // Fine waves on the aerated surface. Fluxes cross the +X and +Y faces.
    struct Wave { float column, height, fluxX, fluxY, meanPressure; };
    std::vector<Wave> waves;
    int head=0;
    void release();
    void integrate();
    void impactWaves();
    void plunge();
};

}
