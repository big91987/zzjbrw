#include "RidgeMotion.h"
#include "ReservoirStreams.h"

#include <fstream>
#include <iostream>
#include <random>
#include <string>

using namespace ridge;
static int faults=0;
static void check(bool ok,const char* message) {
    if (!ok) { std::cerr << "FAIL " << message << '\n'; ++faults; }
}
static std::vector<uint8_t> readBytes(const std::string& file) {
    std::ifstream input(file,std::ios::binary|std::ios::ate);
    if (!input) return {};
    std::vector<uint8_t> bytes(size_t(input.tellg()));
    input.seekg(0);
    input.read(reinterpret_cast<char*>(bytes.data()),std::streamsize(bytes.size()));
    return bytes;
}
static void testHunter(const std::string& folder,std::istream& input) {
    auto bytes=readBytes(folder+"/hunter.bin");
    Blob raw{bytes.data(),bytes.size()};
    size_t channels, sections;
    input >> channels >> sections;
    std::vector<Skin> skins(sections);
    for (auto& skin:skins) {
        auto& a=skin.surface;
        a.data=raw;
        input >> a.start >> a.count >> a.indices >> skin.rigid >> skin.joints >> skin.weights >> skin.blink;
        if (!skin.valid(channels)) { check(false,"driver surface"); return; }
    }
    size_t count; input>>count;
    for (size_t c=0;c<count;++c) {
        std::string name;
        Clip clip;
        input>>name>>clip.offset>>clip.frames>>clip.duration;
        if (!clip.valid(raw,channels)) { check(false,"clip length");return; }
        std::vector<Matrix> palette(channels);
        double high=-100, low=100, maxSpan=0;
        for (size_t frame=0;frame<clip.frames;++frame) {
            double phase=(frame+.35)/clip.frames;
            for(size_t j=0;j<channels;++j) palette[j]=clip.sample(raw,channels,j,phase);
            for(auto& skin:skins) {
                for(size_t i=0;i<skin.surface.count;++i) {
                    Vec3f p,n;
                    skin.deform(i,palette.data(),frame==1?1.f:0.f,p,n);
                    high=std::max(high,double(p.y));
                    low=std::min(low,double(p.y));
                    maxSpan=std::max(maxSpan,std::hypot(double(p.x),double(p.z)));
                    if (!std::isfinite(p.x+p.y+p.z+n.x+n.y+n.z) || std::abs(n.dot(n)-1.f)>.01f) {
                        check(false,"skin binding or normal");return;
                    }
                }
            }
        }
        std::cout<<"Pose "<<name<<" m "<<low<<" .. "<<high<<" reach "<<maxSpan<<'\n';
        check(high>1.35 && high<2.33 && low>-.44 && low<.44 && maxSpan<1.55,"posed dimensions");
    }
}
static void testCameraAndBanks(const Ground& g, const Scout& s) {
    Motion m;
    m.reset(g,s);
    const auto start=s.start;
    const double eye=m.floor+3.04;
    check(m.boomLimit(g,start,eye,9.55)>9.54,"unobstructed opening camera");
    m.view=1.5707963267948966;
    m.pitch=0.;
    const double clipped=m.boomLimit(g,start,eye,16.);
    check(clipped>8. && clipped<10.,"trunk retracts camera before crossing");
    check(m.changeSeat(g),"dismount for shoulder camera");
    const Point gap=m.walker-m.hull;
    m.view=std::atan2(-gap.x,-gap.z);
    check(m.boomLimit(g,m.walker,g.height(m.walker)+1.67,3.35)<2.4,"on foot camera avoids armour");
    m.reset(g,s);
    std::mt19937 random(971);
    size_t transitions=0;
    for (int segment=0;segment<360;++segment) {
        Controls input;
        input.throttle=segment%5==0?-1.:1.;
        input.boost=(random()%2)!=0;
        input.brake=segment%7==0;
        input.orbit=segment%13==0;
        input.lateral=segment%11==0?1.:0.;
        m.look(double(int(random()%500)-250)*.008,double(int(random()%100)-50)*.009,input.orbit);
        for (int frame=0;frame<30;++frame) {
            m.advance(g,input,1./60);
            if (!g.clear(m.hull,m.yaw,true) || m.speed>s.boost+.00001 || m.speed<-s.reverse-.00001 ||
                !std::isfinite(m.floor+m.slopeBack+m.slopeSide+m.cameraYaw()+m.cameraPitch())) {
                check(false,"ground, pose and speed limits on long mixed route");
                return;
            }
            if (m.walking && !g.clear(m.walker,m.facing,false)) {
                check(false,"foot position left playable ground"); return;
            }
        }
        if (input.brake || m.stopped) {
            if(m.changeSeat(g))++transitions;
            if(m.walking && (m.walker-m.hull).length()>4.8)m.reset(g,s);
        }
        if (segment%29==28)m.reset(g,s);
    }
    check(transitions>10,"repeated seat changes on mixed route");
    std::cout<<"Mixed route 10800 frames, seat changes "<<transitions<<'\n';
}
int main(int argc,char**argv) {
    if(argc!=2)return 2;
    const std::string folder=argv[1];
    auto bytes=readBytes(folder+"/ground.bin");
    Ground g;
    if(!g.load(bytes.data(),bytes.size()))return 3;
    check(!g.load(bytes.data(),bytes.size()-1),"reject partial terrain");
    Scout s;
    std::cin >> s.start.x >> s.start.z >> s.yaw >> s.viewYaw >> s.pitch >> s.cruise >> s.reverse >> s.boost >>
        s.length >> s.gauge >> s.radius >> s.wheelRadius >> s.beltHeight >> s.shoes;
    if(!s.valid())return 4;
    check(std::abs(g.height({-120,-26})-1.6)<.35,"waterline survey");
    check(g.clear(s.start,s.yaw,true),"spawn clearance");
    check(!g.clear({-115.,-75.},0,true),"lake blocks tank");
    check(!g.clear({-115.,22.},0,true),"tree at ridge");
    Motion t;
    for(int hz : {30,60,120}) {
        t.reset(g,s);
        const double dt=1./hz;
        for(int i=0;i<4*hz;++i)t.advance(g,{1,0},dt);
        std::cout<<hz<<" Hz ridge "<<t.hull.x<<" "<<t.hull.z<<" m  "<<t.speed*3.6<<" km/h\n";
        check(std::abs(t.speed*3.6-24)<.02,"cruise held");
        check(std::abs(t.yaw-s.viewYaw)<.005,"W aims chassis toward view");
        check(!t.changeSeat(g),"no dismount at speed");
        for(int i=0;i<9*hz;++i)t.advance(g,{1,0,false,true},dt);
        check(t.speed<.05 && g.height(t.hull)>=g.water,"stop short of shore");
        check(g.clear(t.hull,t.yaw,true),"no submerged hull");
        for(int i=0;i<hz;++i)t.advance(g,{-1,0},dt);
        check(t.speed<-3.9,"reverse from shoreline");
        for(int i=0;i<hz;++i)t.advance(g,{0,0,true},dt);
        check(t.speed==0. && t.changeSeat(g),"exit at rest");
        const Point outside=t.walker;
        for(int i=0;i<hz;++i)t.advance(g,{0,1},dt);
        check((t.walker-outside).length()>1.4,"walk beside tank");
        for(int i=0;i<2*hz;++i)t.advance(g,{0,1,false,true},dt);
        check(!t.changeSeat(g),"no remote boarding");
        for(int side=0;side<2;++side) {
            Contact prev=t.shoe(side,s.shoes-1);
            for(int j=0;j<s.shoes;++j) {
                Contact p=t.shoe(side,j);
                double dist=std::hypot(p.y-prev.y,p.z-prev.z);
                check(std::abs(dist-s.loop()/s.shoes)<.025,"continuous tread");
                prev=p;
            }
        }
    }
    t.reset(g,s);
    check(t.changeSeat(g)&&t.changeSeat(g),"exit and reboard");
    t.look(2.86,2.,false);
    t.advance(g,{1,0},.016);
    check(t.speed==0 && std::abs(t.turret-s.viewYaw)<.01 && t.pitch<=.44,"pivot first, limited traverse and pitch");
    t.reset(g,s);
    const double saved=t.view;
    t.look(1.2,.35,true);
    check(t.view==saved && t.cameraYaw()!=saved && t.pitch==s.pitch &&
          t.cameraPitch()>s.pitch+.3,"free look independent");
    for(int i=0;i<60;++i)t.advance(g,{},1./60);
    check(std::abs(t.orbitOffset)+std::abs(t.orbitPitch)<.001,"free look return");
    t.reset(g,s);
    t.view=0;
    for(int i=0;i<140;++i)t.advance(g,{1,0,false,true},1./60);
    check(t.speed>10,"only Shift reaches boost");
    testCameraAndBanks(g,s);
    testHunter(folder,std::cin);
    if(!std::cin) return 5;
    std::cout<<"MOTION failures="<<faults<<'\n';
    return faults?1:0;
}
