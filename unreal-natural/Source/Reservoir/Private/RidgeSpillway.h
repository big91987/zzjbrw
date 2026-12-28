#pragma once

#include <array>
#include <random>
#include <vector>

namespace ridge {

// Discharge of a free sheet over a horizontal sill. The inlet is parallel
// to Y and flow is towards -X. Distances and velocities are in SI units.
class Spillway {
public:
    static constexpr int lanes=64, hz=48, rows=hz+1;
    struct Parcel { float x, y, z, air; };
    struct Impact { double x, y; float speed, flow; };

    void open(double lipX, double lipY, float width, float drop, float speed, float depth);
    void reset();
    void advance();
    Impact impact(int lane) const;
    float discharge() const { return span*thickness*exitSpeed; }
    float current(double x, double y) const;
    const std::vector<Parcel>& field() const { return sheet; }

private:
    struct Outlet { float u=0, v=0, w=0, level=0; };
    using Row = std::array<Outlet,lanes>;
    double sourceX=0, sourceY=0;
    float span=0, fall=0, exitSpeed=0, thickness=0, flight=0;
    std::minstd_rand random;
    std::vector<Row> history;
    std::vector<Parcel> sheet;
    int head=0;
    void release();
    void integrate();
};

}
