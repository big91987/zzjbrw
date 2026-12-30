#pragma once

#include <complex>
#include <vector>

namespace ridge {

// A band of the wind-driven surface, in SI units. Energy is distributed
// over travelling waves, not painted into a stationary normal map.
class WindSea {
public:
    struct Sample { float height, dx, dy, slope2; };
    struct Motion { float height, speed; };

    WindSea(int side, float periodMetres);
    void configure(float windX, float windY, float fetch, float minWaveNumber);
    void advance(double time, float windSpeed);
    Motion sample(double x, double y) const;
    float limit() const;
    int size() const { return n; }
    float period() const { return length; }
    const std::vector<Sample>& pixels() const { return levels; }

private:
    using Pair = std::complex<float>;
    struct Mode {
        int k, opposite;
        float kx, ky, omega, phase, weight, magnitude;
    };
    int n;
    float length, reach = 0, previousWind = -1;
    std::vector<Mode> modes, gusts;
    float windDirX=1.f, windDirY=0.f;
    std::vector<int> reverse;
    std::vector<Pair> roots, heightSpeed, slope, work;
    std::vector<Sample> levels;
    void inverse(std::vector<Pair>& field);
};
}
