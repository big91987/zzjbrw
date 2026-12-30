#pragma once

#include "ReservoirStreams.h"

namespace ridge {
class Spillway;

// Surface nets of the liquid volume above the basin, in metres relative
// to the mean landing point. Preserve the material coordinates of each
// stream through the reconstruction for optical depth and capillary waves.
struct LiquidSurface {
    struct Vertex {
        Vec3f position,normal,velocity;
        float flight,thickness,air,breakup;
    };
    std::vector<Vertex> vertices;
    std::vector<uint32_t> triangles;
    void build(const Spillway& gate,float spacing);
private:
    struct Node {
        float water=0,air=0,flight=0,thickness=0,speedSquared=0;
        Vec3f momentum{};
        uint32_t vertex=0;
    };
    struct Row { int first=0,last=0; };
    std::vector<Node> field;
    std::vector<Row> occupied;
    Vec3f origin{};
    float dx=0;
    int nx=0,ny=0,nz=0;
    void splat(Vec3f p,Vec3f v,float radius,float volume,float air,float flight,float thickness);
    void extract();
};
}
