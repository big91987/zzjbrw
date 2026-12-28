#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace ridge {
// Reconstruct a tile's relief from measured tangent-space slopes. Units are
// fractions of the physical tile width. No lighting or albedo enters the solve.
class SurfaceRelief {
    static constexpr int N = 128;
    std::vector<float> height;
    static int address(int x, int y) {
        return ((y + N) % N) * N + ((x + N) % N);
    }
public:
    bool read(const uint8_t* bgra, int width, int rows) {
        if (!bgra || width < N || rows < N || width != rows || width % N) return false;
        std::vector<float> dx(N*N), dy(N*N), rhs(N*N), next(N*N);
        height.assign(N*N, 0);
        const int step = width/N;
        const float scale = 1.f / (step*step*N);
        for (int y=0; y<rows; ++y) {
            for (int x=0; x<width; ++x) {
                int i = (y/step)*N + x/step;
                const uint8_t* pixel = bgra + (y*width + x)*4;
                const float z = std::max(float(pixel[0])-127.5f, 43.f);
                // OpenGL normal Y is opposite to increasing image rows.
                dx[i] -= scale * (float(pixel[2])-127.5f) / z;
                dy[i] += scale * (float(pixel[1])-127.5f) / z;
            }
        }
        for (int y=0; y<N; ++y)
        for (int x=0; x<N; ++x) {
            rhs[y*N+x] = .5f * (dx[address(x+1,y)] - dx[address(x-1,y)]
                                + dy[address(x,y+1)] - dy[address(x,y-1)]);
        }
        // Periodic Poisson integration. Remove the null mode (absolute height)
        // and leave long terrain grades to the elevation survey.
        for (int n=0; n<240; ++n) {
            for (int y=0; y<N; ++y)
            for (int x=0; x<N; ++x) {
                next[y*N+x] = .25f * (height[address(x-1,y)] + height[address(x+1,y)]
                                + height[address(x,y-1)] + height[address(x,y+1)] - rhs[y*N+x]);
            }
            height.swap(next);
        }
        return true;
    }
    float sample(float u, float v) const {
        const float x = (u-std::floor(u))*N-.5f, y = (v-std::floor(v))*N-.5f;
        const int a = int(std::floor(x)), b = int(std::floor(y));
        auto row = [&](int j) { return std::lerp(height[address(a,j)], height[address(a+1,j)], x-a); };
        return std::lerp(row(b), row(b+1), y-b);
    }
};
}
