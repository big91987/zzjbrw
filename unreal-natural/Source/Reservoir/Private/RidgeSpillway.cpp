#include "RidgeSpillway.h"

#include <algorithm>
#include <cmath>

namespace ridge {
namespace {
constexpr float g = 9.81f;
}

void Spillway::open(double lipX, double lipY, float width, float drop, float speed, float depth) {
    sourceX=lipX;
    sourceY=lipY;
    span=width;
    fall=drop;
    exitSpeed=speed;
    thickness=depth;
    flight=std::sqrt(2.f*fall/g);
    reset();
}

void Spillway::reset() {
    random.seed(738914);
    head=0;
    history.clear();
    sheet.clear();
    if (discharge()<=0 || flight<=0 || flight>=1.f) return;
    history.resize(rows);
    sheet.resize(rows*lanes);
    // Start with a full sheet and a stationary distribution at the gate.
    for (int age=0;age<2*rows;++age) release();
    integrate();
}

void Spillway::release() {
    // A first-order correlated velocity fluctuation in each section of
    // the gate. The eddy time scales with the depth and discharge velocity.
    const float retention=std::exp(-exitSpeed/(hz*std::max(.16f,2.f*thickness)));
    const float strength=std::sqrt(1.f-retention*retention);
    const Row& last=history[head];
    head=(head+1)%rows;
    Row& row=history[head];
    std::uniform_real_distribution<float> noise(-1.73205f,1.73205f);
    Row innovation;
    for (auto& lane:innovation) lane={noise(random),noise(random),noise(random),noise(random)};
    float total=0;
    for (int i=0;i<lanes;++i) {
        auto evolve=[&](float Outlet::*q, float sigma) {
            const int a=std::max(0,i-1), b=std::min(i+1,lanes-1);
            const float n=(innovation[a].*q+2.f*innovation[i].*q+innovation[b].*q)*.4082483f;
            return retention*(last[i].*q)+strength*sigma*n;
        };
        const float v=(i==0 || i==lanes-1) ? 0.f : evolve(&Outlet::v,.011f*exitSpeed);
        row[i]={evolve(&Outlet::u,.027f*exitSpeed),v,
                evolve(&Outlet::w,.019f*exitSpeed),evolve(&Outlet::level,.075f*thickness)};
        total+=(exitSpeed+row[i].u)*(thickness+row[i].level);
    }
    // Preserve Q = width * mean(speed * thickness) for each release.
    const float factor=lanes*exitSpeed*thickness/total;
    for (auto& lane:row) lane.level=(thickness+lane.level)*factor-thickness;
}

void Spillway::integrate() {
    // The reference mesh is the mean ballistic arc. Integrate perturbations
    // from the time each element left the lip, including its original head.
    for (int j=0;j<rows;++j) {
        const auto& row=history[(head+rows-j)%rows];
        const float t=float(j)/hz;
        for (int i=0;i<lanes;++i) {
            const auto& a=row[i];
            const auto& b=row[std::min(lanes-1,i+1)];
            const auto& c=row[std::max(0,i-1)];
            const float shear=std::hypot(b.u-c.u,b.w-c.w)*lanes/(2.f*span);
            const float speed=std::hypot(exitSpeed+a.u,g*t-a.w);
            const float strain=std::max(0.f,speed/(exitSpeed+a.u)-1.f);
            // Air entrainment grows with accumulated strain in the sheet.
            const float air=-std::expm1(-.42f*(strain+.8f*t*shear));
            sheet[j*lanes+i]={-t*a.u, t*a.v, a.level+t*a.w, air};
        }
    }
}

void Spillway::advance() {
    if (sheet.empty()) return;
    release();
    integrate();
}

Spillway::Impact Spillway::impact(int lane) const {
    const auto& a=history[(head+rows-int(std::round(flight*hz)))%rows][lane];
    const float vz=std::sqrt(a.w*a.w+2.f*g*(fall+a.level));
    const float duration=(a.w+vz)/g;
    const float offset=((lane+.5f)/lanes-.5f)*span*(1.f-.074f*duration);
    return {sourceX-(exitSpeed+a.u)*duration,sourceY+offset+a.v*duration,vz,
            span*(thickness+a.level)*(exitSpeed+a.u)/lanes};
}

float Spillway::current(double x, double y) const {
    if (sheet.empty()) return 0.f;
    const float distance=float(sourceX-x)-flight*exitSpeed;
    if (distance<-.45f || distance>12.f) return 0.f;
    // Spread the discharge across the surface mixing layer downstream.
    const float along=std::max(0.f,distance);
    const float width=span+.36f*along;
    const float cross=float(std::abs(y-sourceY))/width;
    const float immersion=std::max(.36f,thickness)+.13f*along;
    const float edge=std::clamp((.58f-cross)*6.25f,0.f,1.f);
    const float ramp=std::clamp(1.f+distance/.45f,0.f,1.f);
    return -ramp*edge*discharge()/(width*immersion)*std::min(1.f,12.f-along);
}

}
