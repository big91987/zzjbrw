#pragma once

#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <functional>
#include <vector>

// Gameplay uses the source survey's X/Z metres. Only the renderer changes axes.
namespace ridge {
struct Point {
    double x = 0, z = 0;
    Point operator+(Point p) const { return {x + p.x, z + p.z}; }
    Point operator-(Point p) const { return {x - p.x, z - p.z}; }
    Point operator*(double k) const { return {x * k, z * k}; }
    double dot(Point p) const { return x * p.x + z * p.z; }
    double length() const { return std::sqrt(dot(*this)); }
};
inline Point forward(double yaw) { return {-std::sin(yaw), -std::cos(yaw)}; }
inline Point right(double yaw) { return {std::cos(yaw), -std::sin(yaw)}; }

struct Ground {
    struct Obstacle { float x, z, radius, top; };
    int cells = 0;
    double step = 0, water = 0;
    std::vector<float> heights;
    std::vector<Obstacle> obstacles;
    bool load(const uint8_t* data, size_t length);
    double height(Point p) const;
    bool clear(Point p, double yaw, bool tank) const;
};

struct Scout {
    Point start;
    double yaw = 0, viewYaw = 0, pitch = 0;
    double cruise = 0, reverse = 0, boost = 0;
    double length = 0, gauge = 0, radius = 0, wheelRadius = 0, beltHeight = 0;
    int shoes = 0;
    static constexpr int axles = 6;
    bool valid() const;
    double loop() const;
};

struct Controls {
    double throttle = 0, lateral = 0;
    bool brake = false, boost = false, orbit = false;
    bool viewDrive = true, aiming = false, centerView = false;
};
struct Contact {
    double x, y, z, pitch;
};

struct Motion {
    Scout spec;
    Point hull, walker;
    double view = 0, pitch = 0, yaw = 0, turret = 0, turretSpeed = 0, orbitPitch = 0;
    double speed = 0, steer = 0, stepSpeed = 0, facing = 0, orbitOffset = 0;
    double driveHeading = 0, followTime = 0;
    bool hasDriveHeading = false;
    double floor = 0, slopeSide = 0, slopeBack = 0;
    std::array<double, 12> lift{};
    std::function<double(Point)> wheelHeight;
    // Only evaluated on the actual substep, never on braking look-ahead.
    std::function<bool(Point,double)> contact;
    std::array<double, 2> travel{}, wheelAngle{};
    double walkPhase = 0;
    bool walking = false, stopped = false;
    void reset(const Ground& ground, const Scout& scout);
    void look(double deltaYaw, double deltaPitch, bool orbit);
    void advance(const Ground& ground, Controls input, double dt);
    bool changeSeat(const Ground& ground);
    Contact shoe(int side, int index) const;
    Contact wheel(int side, int index) const;
    double cameraYaw() const { return view + orbitOffset; }
    double cameraPitch() const { return pitch + orbitPitch; }
    double boomLimit(const Ground& ground, Point pivot, double eye, double reach) const;
private:
    void drive(const Ground& ground, Controls input, double dt);
    void walk(const Ground& ground, Controls input, double dt);
    void suspension(const Ground& ground, double dt);
};
}
