#pragma once

#include <cstdint>
#include <vector>

namespace ridge {
struct Ground;
struct Lake;
float luminance(float kelvin); // photopic cd/m²

// A moving cloud of smoke, dust or exhaust. Metres and seconds, +Z up.
struct Plume {
    struct Vec { float x, y, z; };
    struct Voxel { float extinction, scatterRed, scatterBlue, emission; };
    static constexpr int size = 48;
    static constexpr float mistDiameter = .00007f;

    Vec center{}, lightCenter{};
    float extent = 0, candelas = 0, kelvin = 0, sourceRadius = 0;

    void burn(Vec site, Vec launch, float radius, float lifetime, uint32_t seed);
    void puff(Vec site, Vec launch, float radius, float finalRadius, float drag,
              float red, float blue, float opacity, float lifetime, uint32_t seed);
    void mist(Vec site, Vec launch, float volumeCubicM);
    void advance(const Ground& ground, Vec air, float dt, const Lake* lake=nullptr);
    void rasterize(std::vector<Voxel>& field) const;
    bool empty() const { return particles.empty(); }

private:
    struct Parcel {
        Vec pos, vel;
        float radius, diffusion, drag, area, red, blue;
        float heat, age, lifetime;
        float settling = 0;
    };
    std::vector<Parcel> particles;
};
}
