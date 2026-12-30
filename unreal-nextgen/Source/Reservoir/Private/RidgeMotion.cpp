#include "RidgeMotion.h"

#include <algorithm>
#include <cstring>

namespace ridge {
namespace {
constexpr double Pi = 3.141592653589793;
double wrap(double value) { return std::remainder(value, 2 * Pi); }
double move(double value, double target, double step) {
    return value + std::clamp(target - value, -step, step);
}
double smooth(double from, double to, double x) {
    double t = std::clamp((x - from) / (to - from), 0., 1.);
    return t * t * (3. - 2. * t);
}
double cyclic(double x, double length) { return x - length * std::floor(x / length); }
}

bool Ground::load(const uint8_t* data, size_t length) {
    struct Header { uint32_t cells; float step, water; uint32_t count; } header{};
    static_assert(sizeof(Header) == 16 && sizeof(Obstacle) == 16);
    if (!data || length < sizeof(header)) return false;
    std::memcpy(&header, data, sizeof(header));
    if (header.cells < 2 || header.cells > 4096 || !(header.step > 0 && header.step < 100)
        || !std::isfinite(header.water) || header.count > 100000) return false;
    const size_t n = (header.cells + 1) * (header.cells + 1);
    const size_t offset = sizeof(header) + n * sizeof(float);
    if (offset + sizeof(Obstacle) * header.count != length) return false;
    Ground next;
    next.cells = int(header.cells);
    next.step = header.step;
    next.water = header.water;
    next.heights.resize(n);
    next.obstacles.resize(header.count);
    std::memcpy(next.heights.data(), data + sizeof(header), n * sizeof(float));
    if (header.count) std::memcpy(next.obstacles.data(), data + offset, length - offset);
    for (float h : next.heights) if (!std::isfinite(h)) return false;
    for (auto t : next.obstacles)
        if (!(t.radius > 0 && t.radius < 100) || !std::isfinite(t.x + t.z + t.top)) return false;
    *this = std::move(next);
    return true;
}

double Ground::height(Point p) const {
    const double x = std::clamp(p.x / step + .5 * cells, 0., cells - 1.e-6);
    const double z = std::clamp(p.z / step + .5 * cells, 0., cells - 1.e-6);
    const int corner = int(z) * (cells + 1) + int(x);
    const double u = x - int(x), v = z - int(z);
    // The road follows the rendered triangle, including its diagonal.
    return heights[corner] * (1. - std::max(u, v))
        + heights[corner + (u > v ? 1 : cells + 1)] * std::abs(u - v)
        + heights[corner + cells + 2] * std::min(u, v);
}

bool Ground::clear(Point p, double heading, bool tank) const {
    // This drive spans the southern bank, from the western stand to the quarry road.
    if (p.x < -195. || p.x > -38. || p.z < -44. || p.z > 34.) return false;
    const Point along = forward(heading), across = right(heading);
    const double y = height(p);
    if (y < water + (tank ? .08 : -.13)) return false;
    if (tank) {
        for (double side : {-1.35, 1.35}) for (double end : {-2.31, 2.31}) {
            const double h = height(p + along * end + across * side);
            if (h < water - .08 || std::abs(h - y) > 1.68) return false;
        }
    }
    for (const auto& t : obstacles) {
        Point gap{t.x - p.x, t.z - p.z};
        if (std::abs(gap.x) > 3.4 + t.radius || std::abs(gap.z) > 3.4 + t.radius ||
            t.top < y + (tank ? .38 : .24)) continue;
        const double dx = std::max(0., std::abs(gap.dot(across)) - (tank ? 1.29 : 0.));
        const double dz = std::max(0., std::abs(gap.dot(along)) - (tank ? 2.12 : 0.));
        const double r = t.radius + (tank ? .36 : .32);
        if (dx * dx + dz * dz < r * r) return false;
    }
    return true;
}

bool Scout::valid() const {
    return length > 1 && length < 10 && gauge > .4 && gauge < 4 && radius > .05 && radius < 2
        && wheelRadius > .05 && wheelRadius < 2 && beltHeight > radius && beltHeight < 2
        && shoes >= 16 && shoes <= 256 && cruise > 0 && cruise < boost && boost < 65
        && reverse > 0 && reverse < 15 && std::isfinite(start.x + start.z + yaw + viewYaw + pitch);
}
double Scout::loop() const { return 2. * length + 2. * Pi * radius; }

void Motion::reset(const Ground& ground, const Scout& scout) {
    *this = Motion{};
    spec = scout;
    hull = walker = spec.start;
    yaw = spec.yaw;
    turret = view = spec.viewYaw;
    pitch = spec.pitch;
    suspension(ground, 1.);
}

void Motion::look(double deltaYaw, double deltaPitch, bool orbit) {
    if (orbit && !walking) {
        orbitOffset = wrap(orbitOffset + deltaYaw);
        orbitPitch = std::clamp(cameraPitch() + deltaPitch, -.83, .44) - pitch;
        return;
    }
    view = wrap(view + deltaYaw);
    if (deltaYaw != 0. && hasDriveHeading) driveHeading = view;
    pitch = std::clamp(pitch + deltaPitch, walking ? -1.13 : -.83, walking ? .86 : .44);
    orbitPitch = std::clamp(cameraPitch(), walking ? -1.13 : -.83, walking ? .86 : .44) - pitch;
}

void Motion::advance(const Ground& ground, Controls input, double dt) {
    if (!(dt > 0.) || !std::isfinite(dt)) return;
    dt = std::min(dt, .1);
    const int n = int(std::ceil(dt * 120.));
    for (int i = 0; i < n; ++i) {
        const double h = dt / n;
        if (!input.orbit) {
            const double decay = std::exp(-11. * h);
            orbitOffset *= decay;
            orbitPitch *= decay;
        }
        if (walking) walk(ground, input, h);
        else drive(ground, input, h);
    }
}

void Motion::drive(const Ground& ground, Controls in, double dt) {
    // Match Godot tank_controller.gd: lock drive_heading on W press, update it on
    // manual A/D turns so releasing A/D never yanks the hull back, and immediately
    // clear steering when W is released or braking so the tank never spins on its own.
    const bool guide = in.viewDrive && in.throttle > 0 && !in.brake;
    const bool manual = std::abs(in.lateral) > .1 || (!in.orbit && in.centerView);
    double gap = 0.;
    double requested = -in.lateral;
    double throttle = in.throttle;
    bool braking = in.brake;

    if (!guide) {
        if (hasDriveHeading && std::abs(in.lateral) <= .1) steer = 0.;
        hasDriveHeading = false;
    } else if (!manual) {
        if (!hasDriveHeading) {
            driveHeading = in.orbit ? yaw : view;
            hasDriveHeading = true;
        }
        gap = wrap(driveHeading - yaw);
        // Once a pivot has begun, do not alternate tracks at the 180-degree seam.
        if (std::abs(gap) > Pi - .032 && std::abs(steer) > .1) {
            gap = std::copysign(std::abs(gap), steer);
        }
        requested = std::clamp(gap * 4.8, -1., 1.);
        throttle *= 1. - smooth(12. * Pi / 180., 63. * Pi / 180., std::abs(gap));
        if (throttle == 0. && std::abs(speed) > .01) braking = true;
    }

    const bool boosting = in.boost && throttle > 0 && (!guide || manual || std::abs(gap) < .38);
    double target = throttle * (throttle < 0 ? spec.reverse : (boosting ? spec.boost : spec.cruise));
    if (braking) target = 0.;
    const double brake = 26.;
    double rate = std::min(1.58 - smooth(3., 28., std::abs(speed)), 12.67 / std::max(1., std::abs(speed)));
    steer = move(steer, requested, dt * (requested == 0 ? 7.5 : 5.));
    double turn = steer * rate * dt;
    if (guide && !manual) {
        if (turn * gap < 0) turn = 0;
        if (std::abs(turn) >= std::abs(gap)) { turn = gap; steer = 0; }
    } else if (speed < -.4) turn = -turn;
    if (!ground.clear(hull, yaw + turn, true) ||
        (turn!=0. && contact && contact(hull,yaw+turn))) turn = 0.;
    yaw = wrap(yaw + turn);
    if (guide && manual) {
        // Releasing A/D holds the heading the driver just steered to.
        driveHeading = yaw;
        hasDriveHeading = true;
    }
    if (in.viewDrive && manual && !in.centerView && !in.orbit && !in.aiming) {
        view = wrap(view + turn);
    }
    const Point direction = forward(yaw);
    // Probe the actual braking distance along the chosen direction. Test the final
    // footprint again to handle changing heading at the shore or beside a trunk.
    if (std::abs(target) > .01) {
        const double bound = std::max(std::abs(speed), std::abs(target));
        const double brakingDistance = bound * bound / (2. * brake) + bound * dt + .35;
        const Point travelDir = direction * (target < 0 ? -1. : 1.);
        for (double length = .35; length < brakingDistance + .55; length += .55) {
            if (ground.clear(hull + travelDir * length, yaw, true)) continue;
            double safe = std::sqrt(2. * brake * std::max(0., length - .56 - bound * dt));
            target = std::copysign(std::min(std::abs(target), safe), target);
            break;
        }
    }
    const bool slow = braking || (throttle != 0 && std::abs(target) < std::abs(speed));
    const double accel = slow ? brake : speed * target < 0 ? 19. : boosting ? 12.5 : target == 0 ? 6.4 : 6.6;
    speed = move(speed, target, accel * dt);
    Point next = hull + direction * (speed * dt);
    const bool blocked = !ground.clear(next, yaw, true) ||
        (speed!=0. && contact && contact(next,yaw));
    stopped = blocked || (throttle != 0 && !braking && target == 0.);
    if (blocked) speed = 0.;
    else hull = next;

    const double aim = wrap(view - turret);
    const double motor = std::copysign(std::min(70. * Pi / 180., std::sqrt(4. * Pi * std::abs(aim))), aim);
    turretSpeed = move(turretSpeed, motor, 2. * Pi * dt);
    if (std::abs(aim) < std::abs(turretSpeed * dt) && turretSpeed * aim >= 0.) {
        turret = view;
        turretSpeed = 0;
    } else turret = wrap(turret + turretSpeed * dt);
    for (int side = 0; side < 2; ++side) {
        const double d = speed * dt + (2 * side - 1) * turn * spec.gauge;
        travel[side] = cyclic(travel[side] + d, spec.loop());
        wheelAngle[side] = wrap(wheelAngle[side] - d / spec.wheelRadius);
    }
    suspension(ground, dt);
}

void Motion::suspension(const Ground& ground, double dt) {
    std::array<Contact,12> points;
    double mean = 0, xx = 0, zz = 0, xy = 0, zy = 0;
    const Point back = forward(yaw) * -1., across = right(yaw);
    for (int i = 0; i < 12; ++i) {
        Contact p = wheel(i / 6, i % 6);
        const Point site = hull + across * p.x + back * p.z;
        p.y = wheelHeight ? wheelHeight(site) : ground.height(site);
        points[i] = p;
        mean += p.y;
        xx += p.x * p.x; zz += p.z * p.z;
        xy += p.x * p.y; zy += p.z * p.y;
    }
    mean /= 12.;
    const double response = 1. - std::exp(-14.8 * dt);
    floor += (mean - floor) * (1. - std::exp(-31. * dt));
    slopeSide += (xy / xx - slopeSide) * response;
    slopeBack += (zy / zz - slopeBack) * response;
    for (int i = 0; i < 12; ++i) {
        auto p = points[i];
        double rise = std::clamp(p.y - floor - slopeSide * p.x - slopeBack * p.z, -.168, .084);
        lift[i] += (rise - lift[i]) * (1. - std::exp(-56. * dt));
    }
}

Contact Motion::wheel(int side, int index) const {
    return {(2 * side - 1) * spec.gauge, spec.beltHeight + lift[side * 6 + index],
        spec.length * (double(index) / 5. - .5), wheelAngle[side]};
}

Contact Motion::shoe(int side, int index) const {
    const double loop = spec.loop();
    double t = cyclic(travel[side] + index * loop / spec.shoes, loop);
    const bool top = t >= .5 * loop;
    if (top) t -= .5 * loop;
    const double a = std::max(0., t - spec.length) / spec.radius;
    const double z = (top ? -1. : 1.) * (std::min(t, spec.length) - .5 * spec.length + spec.radius * std::sin(a));
    const double u = std::clamp(5. * (z / spec.length + .5), 0., 5.);
    const int axle = std::min(4, int(u));
    const double f = u - axle;
    const double first = lift[6 * side + axle], diff = lift[6 * side + axle + 1] - first;
    const double slope = 30. * f * (1. - f) * diff / spec.length;
    return {(2 * side - 1) * spec.gauge,
        spec.beltHeight + spec.radius * std::cos(a) * (top ? 1. : -1.) + first + diff * smooth(0.,1.,f),
        z, -a - std::atan(slope) + (top ? Pi : 0.)};
}

bool Motion::changeSeat(const Ground& ground) {
    if (walking) {
        if ((walker - hull).length() > 4.8) return false;
        walking = false;
        pitch = std::clamp(pitch, -.83, .44);
        return true;
    }
    if (std::abs(speed) > .8) return false;
    for (double side : {1., -1.}) for (double end : {-.5, 1., -1.5}) {
        const Point step = hull + right(yaw) * (side * 2.57) + forward(yaw) * end;
        if (!ground.clear(step, yaw, false) || ground.height(step) < ground.water ||
            std::abs(floor - ground.height(step)) > 1.18) continue;
        walker = step; facing = yaw; walking = true;
        stepSpeed = speed = steer = turretSpeed = orbitOffset = orbitPitch = walkPhase = 0.;
        stopped = false;
        return true;
    }
    return false;
}

double Motion::boomLimit(const Ground& ground, Point pivot, double eye, double reach) const {
    // Parameterize the whole sight line, not just its end. A pitched boom
    // can start and end above a ridge yet pass through a trunk on the way.
    const Point ray = forward(cameraYaw()) * -std::cos(cameraPitch());
    const double fall = std::sin(cameraPitch()), nearPlane = .19;
    double limit = reach;
    for (const auto& tree : ground.obstacles) {
        const Point gap = Point{tree.x, tree.z} - pivot;
        const double t = gap.dot(ray) / ray.dot(ray);
        const double radius = tree.radius + nearPlane;
        const Point across = gap - ray*t;
        const double span = radius*radius-across.dot(across);
        if (span <= 0.) continue;
        const double edge = std::sqrt(span / ray.dot(ray));
        if (t + edge < .01 || t - edge > limit) continue;
        const double start = std::max(.01, t - edge);
        const double top = tree.top + nearPlane;
        if (eye - fall*start < top) limit = std::min(limit, start);
        else if (fall > 0.) {
            const double hit = (eye - top)/fall;
            if (hit <= t + edge) limit = std::min(limit, hit);
        }
    }
    for (double t = .08; t < limit+.08; t += .08) {
        const Point sample = pivot + ray*std::min(t,limit);
        const double y = eye - fall*std::min(t,limit);
        if (y < std::max(ground.height(sample), ground.water)+nearPlane) return std::max(.01,t-.08);
        const Point gap = sample - hull;
        if (walking && y < floor + 2.94 && std::abs(gap.dot(right(yaw))) < 1.89 &&
            std::abs(gap.dot(forward(yaw))) < 2.94) return std::max(.01,t-.08);
    }
    return limit;
}

void Motion::walk(const Ground& ground, Controls in, double dt) {
    Point moveDir = forward(view) * in.throttle + right(view) * in.lateral;
    double magnitude = moveDir.length();
    if (magnitude > 0.) {
        moveDir = moveDir * (1. / magnitude);
        double turn = wrap(std::atan2(-moveDir.x, -moveDir.z) - facing);
        facing = wrap(facing + turn * (1. - std::exp(-16. * dt)));
    } else moveDir = forward(facing);
    stepSpeed = move(stepSpeed, magnitude > 0. ? (in.boost ? 7.1 : 1.76) : 0., 19. * dt);
    auto clear = [&](Point p) {
        Point gap = p - hull;
        return (std::abs(gap.dot(right(yaw))) > 2.01 || std::abs(gap.dot(forward(yaw))) > 3.04)
            && ground.clear(p, facing, false);
    };
    Point delta = moveDir * (stepSpeed * dt);
    Point next = walker + delta;
    if (!clear(next)) {
        if (clear({next.x,walker.z})) next.z = walker.z;
        else if (clear({walker.x,next.z})) next.x = walker.x;
        else next = walker;
    }
    const double distance = (next - walker).length();
    stopped = distance < .00001 && magnitude > 0.;
    if (stopped) stepSpeed = 0.;
    walkPhase = cyclic(walkPhase + distance / (2.32 + 2.39 * smooth(2., 7., stepSpeed)), 1.);
    walker = next;
}
}
