#include "RidgeWind.h"

#include <algorithm>
#include <cassert>
#include <cmath>
#include <random>

#if defined(__APPLE__) && !defined(RIDGE_PORTABLE_FFT)
#include <vecLib/vDSP.h>
#endif

namespace ridge {
namespace {
constexpr float tau = 6.28318530718f;
constexpr float gravity = 9.81f;
constexpr float tension = .000072f; // surface tension / density, m^3 s^-2
}

WindSea::WindSea(int side, float periodMetres) : n(side), length(periodMetres) {
    assert(n>1 && (n&(n-1))==0 && length>0);
    reverse.resize(n);
    roots.resize(n/2);
    for (int i=0; i<n; ++i) {
        int k=i, j=0;
        for (int stride=1; stride<n; stride*=2) { j=(j<<1)|(k&1); k>>=1; }
        reverse[i]=j;
        if (i<n/2) roots[i]=std::polar(1.f,tau*i/n);
    }
    heightSpeed.resize(n*n);
    slope.resize(n*n);
    work.resize(n*n);
    levels.resize((4*n*n-1)/3);
}

// Leave the corners of the discrete frequency grid unoccupied. An isotropic
// cutoff keeps the highest frequencies from favouring diagonal directions.
float WindSea::limit() const { return .41f*tau*n/length; }

void WindSea::configure(float windX, float windY, float fetch, float minWaveNumber) {
    reach = std::max(fetch,1.f);
    windDirX=windX;
    windDirY=windY;
    previousWind = -1.f;
    modes.clear();
    gusts.clear();
    std::minstd_rand rng(7041+n);
    std::uniform_real_distribution<float> phase(0.f,tau);
    const float dk = tau/length;
    float total=0.f;
    for (int j=1-n/2; j<n/2; ++j) for (int i=1-n/2; i<n/2; ++i) {
        const float kx=i*dk, ky=j*dk, k=std::sqrt(kx*kx+ky*ky);
        if (k<=minWaveNumber || k>limit()) continue;
        const float along = (kx*windX+ky*windY)/k;
        if (along<=0.f) continue;
        const float omega=std::sqrt(k*(gravity+tension*k*k));
        // JONSWAP is a density per radian/s, whereas this grid is Cartesian
        // wave number. Convert with the group velocity and polar Jacobian.
        const float group=(gravity+3.f*tension*k*k)/(2.f*omega);
        const float direction=16.f/(3.f*tau)*along*along*along*along;
        const float w2=omega*omega;
        const float weight=gravity*gravity/(w2*w2*omega)*direction*group*dk*dk/k;
        const int pos=((n+j)%n)*n+(n+i)%n;
        const int neg=((n-j)%n)*n+(n-i)%n;
        modes.push_back({pos,neg,kx,ky,omega,phase(rng),weight,0.f});
        // Only the gravity band resolves metre-scale pressure patches.
        // Use a separate phase sequence so the original chop is unchanged.
        if (k<tau/1.2f && k>tau/9.f) {
            const float energy=direction/k;
            gusts.push_back({pos,neg,kx,ky,0.f,0.f,energy,0.f});
            total+=energy;
        }
    }
    for (auto& m:gusts) {
        m.weight=std::sqrt(.5f*m.weight/total);
        m.phase=phase(rng);
    }
}

// Positive phase inverse, unnormalised because the spectral coefficients
// above are already in metres. Transpose between passes for contiguous rows.
void WindSea::inverse(std::vector<Pair>& field) {
#if defined(__APPLE__) && !defined(RIDGE_PORTABLE_FFT)
    // The same complex transform accelerated by the platform library.
    struct Plan {
        FFTSetup fft=vDSP_create_fftsetup(10,kFFTRadix2);
        ~Plan() { if (fft) vDSP_destroy_fftsetup(fft); }
    };
    static const Plan plan;
    if (plan.fft && n<=1024) {
        float* scratch=reinterpret_cast<float*>(work.data());
        DSPSplitComplex split{scratch,scratch+n*n};
        DSPComplex* io=reinterpret_cast<DSPComplex*>(field.data());
        vDSP_ctoz(io,2,&split,1,n*n);
        int bits=0;
        for (int width=n;width>1;width/=2) ++bits;
        vDSP_fft2d_zip(plan.fft,&split,1,n,bits,bits,FFT_INVERSE);
        vDSP_ztoc(&split,1,io,2,n*n);
        return;
    }
#endif
    for (int pass=0;pass<2;++pass) {
        for (int j=0;j<n;++j) {
            Pair* row = field.data()+j*n;
            for (int i=0;i<n;++i) if (reverse[i]>i) std::swap(row[i],row[reverse[i]]);
            for (int half=1;half<n;half*=2) {
                const int step=n/(2*half);
                for (int i=0;i<n;i+=half*2) for (int k=0;k<half;++k) {
                    const Pair a=row[i+k], b=row[i+k+half]*roots[k*step];
                    row[i+k]=a+b;
                    row[i+k+half]=a-b;
                }
            }
        }
        for (int block=0;block<n;block+=16)
            for (int j=0;j<n;++j) for (int i=block;i<std::min(n,block+16);++i)
                work[i*n+j]=field[j*n+i];
        field.swap(work);
    }
}

void WindSea::advance(double time, float windSpeed) {
    if (windSpeed<=0.f) {
        if (previousWind!=0.f) {
            std::fill(levels.begin(),levels.end(),Sample{});
            std::fill(heightSpeed.begin(),heightSpeed.end(),Pair{});
            previousWind=0.f;
        }
        return;
    }
    if (windSpeed!=previousWind) {
        const float peak=22.f*std::cbrt(gravity*gravity/(windSpeed*reach));
        const float alpha=.076f*std::pow(windSpeed*windSpeed/(reach*gravity),.22f);
        for (auto& wave:modes) {
            const float ratio=wave.omega/peak;
            const float spread=(ratio-1.f)/(ratio<1.f ? .07f : .09f);
            const float peakFactor=std::pow(3.3f,std::exp(-.5f*spread*spread));
            const float rolloff=std::exp(-1.25f/(ratio*ratio*ratio*ratio));
            // Match the equilibrium high-frequency tail as the gravity
            // spectrum enters the short gravity-capillary regime.
            const float tail=std::clamp((ratio-1.25f)/1.25f,0.f,1.f);
            const float density=alpha+(.0081f-alpha)*tail*tail*(3.f-2.f*tail);
            const float variance=wave.weight*density*rolloff*peakFactor;
            wave.magnitude=std::sqrt(.5f*variance);
        }
        // Linear response to convected wind-pressure fluctuations
        // (Phillips). The forcing and the free waves have different
        // frequencies. Finite gust duration and fetch limit resonance.
        constexpr float airDensity=1.22f, waterDensity=1000.f;
        const float pressure=.20f*airDensity*windSpeed*windSpeed;
        for (auto& wave:gusts) {
            const float k=std::hypot(wave.kx,wave.ky);
            const float omega=std::sqrt(k*gravity);
            wave.omega=.60f*windSpeed*(wave.kx*windDirX+wave.ky*windDirY);
            const float damping=omega*.065f+windSpeed/reach;
            const float response=std::hypot(k*gravity-wave.omega*wave.omega,2.f*damping*wave.omega);
            wave.magnitude=wave.weight*k*pressure/(waterDensity*response);
        }
        previousWind=windSpeed;
    }

    std::fill(heightSpeed.begin(),heightSpeed.end(),Pair{});
    std::fill(slope.begin(),slope.end(),Pair{});
    for (const auto& band:{&modes,&gusts}) for (const Mode& m:*band) {
        if (m.magnitude<1.e-10f) continue;
        const double phase=m.phase-m.omega*time;
        const float angle=float(phase-std::nearbyint(phase/tau)*tau);
        const Pair z=std::polar(m.magnitude,angle);
        // Pack two real transforms together: elevation + i*vertical velocity,
        // and the two exact derivatives of this same displaced surface.
        heightSpeed[m.k]+=z*(1.f+m.omega);
        heightSpeed[m.opposite]+=std::conj(z)*(1.f-m.omega);
        const Pair d(-m.ky,m.kx);
        slope[m.k]+=z*d;
        slope[m.opposite]-=std::conj(z)*d;
    }
    inverse(heightSpeed);
    inverse(slope);
    for (int i=0;i<n*n;++i)
        levels[i]={heightSpeed[i].real(),slope[i].real(),slope[i].imag(),std::norm(slope[i])};

    // Preserve the second moment as waves fall below the pixel footprint.
    // Its difference from the squared mean slope sets the reflection lobe.
    Sample* src=levels.data();
    for (int width=n;width>1;width/=2) {
        Sample* dst=src+width*width;
        for (int j=0;j<width;j+=2) for (int i=0;i<width;i+=2) {
            const Sample *a=src+j*width+i, *b=a+width;
            auto average=[&](float Sample::*key) {
                return .25f*(a[0].*key+a[1].*key+b[0].*key+b[1].*key);
            };
            dst[j/2*(width/2)+i/2]={average(&Sample::height), average(&Sample::dx),
                                    average(&Sample::dy), average(&Sample::slope2)};
        }
        src=dst;
    }
}

WindSea::Motion WindSea::sample(double x, double y) const {
    const double u=x*(n/double(length)), v=y*(n/double(length));
    const double fu=std::floor(u), fv=std::floor(v);
    const float a=float(u-fu), b=float(v-fv);
    const int i=int(fu)&(n-1), next=(i+1)&(n-1), j=int(fv)&(n-1);
    auto row=[&](int r) { return heightSpeed[r*n+i]*(1.f-a)+heightSpeed[r*n+next]*a; };
    const Pair p=row(j)*(1.f-b)+row((j+1)&(n-1))*b;
    return {p.real(),p.imag()};
}
}
