#pragma once

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <vector>

namespace ridge {
// Godot Packed*Arrays are little-endian columns, not UE structs. Read using
// memcpy so a Metal buffer's SIMD alignment can never change the disk layout.
struct Vec2f { float x, y; };
struct Vec3f {
    float x, y, z;
    Vec3f operator+(Vec3f b) const { return {x+b.x, y+b.y, z+b.z}; }
    Vec3f operator-(Vec3f b) const { return {x-b.x, y-b.y, z-b.z}; }
    Vec3f operator*(float f) const { return {x*f, y*f, z*f}; }
    float dot(Vec3f b) const { return x*b.x+y*b.y+z*b.z; }
    Vec3f cross(Vec3f b) const { return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x}; }
    Vec3f unit() const { return *this * (1.f / std::sqrt(std::max(1.e-12f, dot(*this)))); }
    Vec3f axes() const { return {-z,x,y}; }
    Vec3f cm() const { return axes() * 100.f; }
};
struct Tint { float r, g, b, a; };
struct Matrix {
    Vec3f x, y, z, p;
    Vec3f normal(Vec3f v) const { return x*v.x+y*v.y+z*v.z; }
    Vec3f point(Vec3f v) const { return normal(v)+p; }
    // Apply the same basis change on both sides. A rotated/scaled local
    // point now maps to the same world point as in the original scene.
    Matrix unreal() const { return {z.axes()*-1.f,x.axes(),y.axes(),p.cm()}; }
    Matrix blend(const Matrix& m, float f) const {
        // Interpolate consecutive 30 Hz samples and restore orthogonality.
        const Vec3f a = (x+(m.x-x)*f).unit();
        const Vec3f n = a.cross(y+(m.y-y)*f).unit();
        return {a,n.cross(a),n,p+(m.p-p)*f};
    }
};
static_assert(sizeof(Matrix)==48 && sizeof(Vec2f)==8 && sizeof(Tint)==16);
struct Blob {
    const uint8_t* bytes = nullptr;
    size_t size = 0;
    bool fits(size_t offset, size_t count) const {
        return bytes && offset <= size && count <= size - offset;
    }
    template<typename T> T get(size_t offset) const {
        T value{};
        std::memcpy(&value,bytes+offset,sizeof(T));
        return value;
    }
};

struct Surface {
    Blob data;
    size_t start = 0, count = 0, indices = 0;
    bool valid() const {
        return count >= 3 && count < 10000000 && indices >= 3 && indices % 3 == 0 &&
            indices < 60000000 && data.fits(start,56*count+4*indices);
    }
    Vec3f vertex(size_t i) const { return data.get<Vec3f>(start+i*12); }
    Vec3f normal(size_t i) const { return data.get<Vec3f>(start+count*12+i*12); }
    Vec2f uv(size_t i) const { return data.get<Vec2f>(start+count*24+i*8); }
    Vec2f uv2(size_t i) const { return data.get<Vec2f>(start+count*32+i*8); }
    Tint color(size_t i) const { return data.get<Tint>(start+count*40+i*16); }
    uint32_t index(size_t i) const { return data.get<uint32_t>(start+count*56+i*4); }
    uint32_t unrealIndex(size_t i) const {
        // The basis has negative determinant. Reverse each face exactly once.
        const size_t slot=i%3;
        return index(i-slot+(slot==0?0:3-slot));
    }
};

struct Clip {
    size_t offset = 0, frames = 0;
    double duration = 0;
    bool valid(Blob data, size_t channels) const {
        return frames > 1 && frames < 6000 && duration > 0. && duration < 180.
            && channels > 0 && channels <= 256 && data.fits(offset,frames*channels*sizeof(Matrix));
    }
    Matrix sample(Blob data, size_t channels, size_t channel, double phase) const {
        double t = (phase - std::floor(phase))*frames;
        size_t current = size_t(t) % frames, next = (current + 1) % frames;
        auto read = [&](size_t i) { return data.get<Matrix>(offset+(i*channels+channel)*sizeof(Matrix)); };
        return read(current).blend(read(next), float(t-std::floor(t)));
    }
};

struct Skin {
    Surface surface;
    int rigid = -1;
    size_t joints = 0, weights = 0, blink = 0;
    bool valid(size_t channels) const {
        if (!surface.valid()) return false;
        if (rigid >= 0) return size_t(rigid)<channels;
        if (!surface.data.fits(joints,surface.count*16) || !surface.data.fits(weights,surface.count*16)
            || (blink && !surface.data.fits(blink,surface.count*12))) return false;
        for (size_t i=0;i<surface.count*4;++i) {
            if (surface.data.get<uint32_t>(joints+4*i)>=channels) return false;
        }
        return true;
    }
    void deform(size_t i, const Matrix* palette, float closeEye, Vec3f& p, Vec3f& n) const {
        auto v=surface.vertex(i);
        auto normal=surface.normal(i);
        if (rigid>=0) {
            p=palette[rigid].point(v);
            n=palette[rigid].normal(normal).unit();
            return;
        }
        if (blink && closeEye>0.f) v=v+surface.data.get<Vec3f>(blink+12*i)*closeEye;
        p={}; n={};
        float total=0;
        for (size_t j=0;j<4;++j) {
            size_t off=i*16+j*4;
            float w=surface.data.get<float>(weights+off);
            if (w<=0) continue;
            const Matrix& bone=palette[surface.data.get<uint32_t>(joints+off)];
            p=p+bone.point(v)*w;
            n=n+bone.normal(normal)*w;
            total+=w;
        }
        // Quantized 16-bit skin weights may sum to just under one.
        p=p*(1.f/std::max(total,.00001f));
        n=n.unit();
    }
};
}
