"""The miners' air-raid lookout. The stair shares a landing with the gate."""

from math import cos, pi, sin, tau

from architecture import cable, pipe, steps, veranda
from letterpress import notice, page
from mesh_parts import assembly, beam, box, tube, turned
from nav_station import gauge
from town_materials import save


def gate_stair():
    # Leave the sweep of the gate and the rear loading shutter completely free.
    with assembly((16.844, 0, -28.747), yaw=pi):
        steps(9.454, 6.467, 1.647, 36, "iron")
        for i in range(0,36,3):
            box("hazard",((i+.11)*9.454/36,(i+1)*6.467/36+.003,0),(.046,.008,1.465),0)
        for j in [9,18,27,36]:
            x,y=j*9.454/36,j*6.467/36-.183
            for s in [-1,1]:
                z=.707*s
                box("chipped",(x,.162,z),(.421,.413,.395),.036)
                box("frame",(x,y*.5,z),(.139,y,.141))
                box("zinc",(x,.391,z),(.243,.081,.254))
                beam("iron",(x,y-.643),(x-.54,y-.366),.106,.094,z)
                if j>=18:
                    beam("rust",(x,.521),(x-2.356,y-1.84),.074,.068,z)
                    beam("rust",(x-2.356,.521),(x,y-.422),.074,.061,z)
            box("frame",(x,y,0),(.19,.128,1.748))
            with assembly((x,0,0),yaw=-pi*.5):
                beam("iron",(-.7,.425),(.7,y),.074,.058,0)
    box("frame",(6.793,6.411,-28.742),(1.251,.112,1.921))
    box("iron",(5.692,6.397,-27.904),(1.078,.14,.272))
    for z in [-29.537,-28.008]:
        box("iron",(6.21,6.242,z),(2.448,.217,.172))
        for x in [5.63,6.843,7.359]:
            tube("zinc",(x,6.19,z-.106),(x,6.19,z+.107),.04,n=6)
    veranda(6.106,7.395,6.467,-29.659)
    # Six steps up through the observation room's armoured skirt.
    with assembly((6.178,6.467,-27.928),yaw=-pi*.5):
        steps(1.936,1.181,1.723,6,"iron")
        box("iron",(2.378,1.109,0),(1.,.143,1.741))
        for s in [-1,1]:
            z=s*.811
            box("iron",(1.936,1.59,z),(.077,1.171,.077))
            tube("hazard",(1.928,2.165,z),(3.126,2.165,z),.04,n=10)
            tube("iron",(1.936,1.627,z),(3.043,1.627,z),.027,n=10)
            tube("frame",(.513,.154,z),(2.873,.825,z),.068,n=9)
            tube("frame",(2.202,-.486,z),(2.894,.884,z),.063,n=8)
    for x in [5.307,7.04]:
        tube("zinc",(x,6.472,-27.928),(x,6.476,-27.704),.075,n=10)
    # Cable tray under the flight carries the searchlight supply.
    for s in [-1,1]:
        z=-27.973+s*.041
        pipe([(16.057,.167,z),(15.74,.403,z),(7.146,6.126,z),(5.779,6.137,z)],.021,"rubber")


def bridge_entry():
    for s in [-1,1]:
        box("iron",(s*.777,4.249,2.163),(.218,2.162,.203))
        for h in [3.354,4.247,5.196]:
            tube("zinc",(s*.764,h,2.226),(s*.764,h,2.282),.037,n=6)
    box("frame",(0,5.318,2.134),(1.723,.154,.244))
    box("hazard",(0,3.257,2.138),(1.482,.043,.162))
    # A pair of narrow blast doors latched back against the outside wall.
    for s in [-1,1]:
        with assembly((s*.701,3.264,2.207),yaw=s*1.648):
            x=-s*.347
            box("jade",(x,.994,0),(.687,1.979,.079),.022)
            box("ink",(x,1.441,.05),(.506,.216,.041))
            for h in [.144,.313,.485,.661]:
                box("iron",(x,h,.069),(.578,.055,.076))
            for h in [.14,1.79]:
                tube("brass",(0,h,.01),(0,h+.173,.01),.046,n=10)
            for face in [-1,1]:
                tube("zinc",(-s*.533,.853,face*.1),(-s*.533,1.108,face*.1),.022,n=8)


def knob(x,y,z,r=.033):
    tube("ink",(x,y,z),(x,y,z+.036),r*1.2,r,n=16,bevel=.003)
    tube("rubber",(x,y,z+.031),(x,y,z+.064),r*1.01,n=15)
    a=x*48.+y*19.
    box("bone",(x+.476*r*sin(a),y+.476*r*cos(a),z+.067),(r*.142,r*.721,.007),.0,roll=-a)


def headset():
    left=None
    for j in range(19):
        a=pi*j/18.
        p=(.112*cos(a),.116*sin(a),0.)
        if left:
            tube("rubber" if 4<j<15 else "iron",left,p,.015 if 4<j<15 else .009,n=9)
        left=p
    for s in [-1,1]:
        tube("jade",(.084*s,-.046,0),(.132*s,-.046,0),.071,.051,n=24,bevel=.007)
        tube("rubber",(.057*s,-.046,0),(.086*s,-.046,0),.074,n=22,bevel=.007)
        tube("brass",(.125*s,-.046,0),(.139*s,-.046,0),.032,n=12)
        tube("iron",(.11*s,.03,0),(.126*s,-.058,0),.008,n=10)
    cable((-.13,-.066,0),(-.116,-.459,.082),.044,.005,"rubber")


def console():
    # Local +Z points out through the door, the operator sits facing -Z.
    # A plan position indicator salvaged from the freight port.
    box("jade",(0,.449,-1.644),(1.883,.851,.79),.079)
    box("timber",(0,.851,-1.448),(1.956,.106,1.084),.036)
    box("brass",(0,.841,-.899),(1.841,.021,.017),.004)
    for x in [-.722,.722]:
        for i in range(3):
            y=.185+i*.249
            box("marine",(x,y,-1.234),(.347,.233,.064))
            box("zinc",(x,y+.034,-1.192),(.219,.036,.061))
    for j in range(20):
        box("ink",(-.417+j*.044,.433,-1.236),(.022,.422,.039),.003)
    with assembly((0,1.301,-1.368),tilt=-.316):
        box("iron",(0,0,-.303),(.796,.804,.674),.069)
        box("marine",(0,0,.02),(.776,.781,.081),.035)
        turned("ink",[(.049,.371),(.085,.37),(.128,.354),(.139,.329),(.079,.301),(.037,.298)],64)
        turned("brass",[(.121,.351),(.132,.353),(.144,.334),(.142,.326),(.131,.325)],64)
        tube("rubber",(0,0,.035),(0,0,.061),.326,n=60)
        for i in range(72):
            a=tau*i/72.
            box("paper" if i%3 else "hazard",(.346*sin(a),.346*cos(a),.142),
                (.004,.022 if i%3==0 else .011,.009),.0,roll=-a)
        for x in [-.338,.338]:
            for y in [-.34,.34]:
                tube("zinc",(x,y,.057),(x,y,.078),.017,n=6)
        for s in [-1,1]:
            x=s*.593
            box("teal",(x,-.046,-.217),(.371,.701,.524),.029)
            box("iron",(x,-.046,.059),(.334,.659,.037),.012)
            with assembly((x,.152,.082)):
                gauge(0,0,.096,s*1.075)
            for i in range(2):
                for j in range(3):knob(x+(i-.5)*.154,-.072-j*.121,.078,.044 if j==1 else .032)
            for y in [-.281,-.153,-.036]:
                tube("redlight" if y<-.234 else "brass",(x,y,.09),(x,y,.104),.014,n=14)
    with assembly((0,.939,-1.111),tilt=-1.31):
        box("iron",(0,0,0),(.854,.214,.053))
        for i in range(7):
            x=(i-3)*.073
            box("ink",(x,.0,.037),(.06,.091,.027))
            tube("stripe" if i==5 else "bone",(x,0,.044),(x,.021*(-1)**i,.087),.013,.019,n=8)
        for s in [-1,1]:knob(.347*s,0,.03,.043)
    # Handwritten contact sheets, headphones and a brass flex lamp.
    with assembly((-.682,.915,-1.142),yaw=.113,tilt=-pi*.5):
        box("paper",(0,0,0),(.254,.336,.023))
        with assembly((0,0,.013)):
            page(13,.245,.32,.003)
        tube("hazard",(-.092,-.108,.024),(-.009,.068,.024),.008,n=7)
    with assembly((.676,.997,-1.055),yaw=.147,tilt=-1.143):headset()
    pipe([(-.881,.878,-1.513),(-.881,1.634,-1.513),(-.805,1.785,-1.492),
          (-.593,1.821,-1.415),(-.58,1.786,-1.358)],.015,"brass")
    tube("jade",(-.578,1.799,-1.356),(-.578,1.723,-1.356),.053,.108,n=21)
    tube("light",(-.578,1.726,-1.356),(-.578,1.711,-1.356),.086,n=18)
    # The watch change is recorded at the side radio, not on the facade.
    with assembly((0,0,0),yaw=-pi*.5):
        box("timber",(0,.751,-1.717),(1.596,.073,.715),.017)
        for x in [-.62,.62]:
            for z in [-1.457,-1.922]:
                box("iron",(x,.369,z),(.054,.758,.054))
        box("jade",(-.461,1.124,-1.769),(.632,.714,.446),.042)
        box("ink",(-.463,1.228,-1.54),(.501,.169,.026))
        for i in range(26):
            x=-.695+i*.018
            box("bone",(x,1.235,-1.524),(.006,.052 if i%4 else .107,.005),0)
        box("redlight",(-.356,1.235,-1.519),(.012,.146,.008))
        for i in range(4):knob(-.672+i*.141,.946,-1.551,.041)
        for i in range(5):
            box("ink",(-.46,1.35+i*.019,-1.54),(.365,.009,.023),0)
        with assembly((.397,.789,-1.656),tilt=-pi*.5):
            page(12,.316,.416)
        tube("brass",(.069,.789,-1.828),(.069,.946,-1.828),.066,n=19)
    with assembly((0,0,0),yaw=pi*.5):
        box("jade",(-.397,.726,-1.843),(.69,1.432,.418),.037)
        for i in range(4):
            y=.22+i*.339
            box("bottle",(-.401,y,-1.619),(.613,.329,.051))
            box("zinc",(-.416,y,-1.572),(.236,.041,.046))
            box("paper",(-.403,y+.088,-1.589),(.189,.054,.007),.0)
        notice(4,-.273,1.239,-1.534,.263,-.106)
        notice(14,-.496,1.115,-1.517,.107,.133)
        box("iron",(.481,.506,-1.924),(.861,.963,.213))
        for i in range(2):
            with assembly((.338+i*.246,.566,-1.735),roll=.023*(-1)**i):
                tube("stripe",(0,-.49,0),(0,.149,0),.102,n=20,bevel=.018)
                tube("stripe",(0,.143,0),(0,.215,0),.087,.042,n=18)
                tube("zinc",(0,.204,0),(0,.252,0),.03,n=9)
                pipe([(0,.225,0),(-.131,.133,.047),(-.109,-.264,.066)],.013,"rubber")


def yard_lamp():
    # Hinged carbon arc with slatted rear casing and mesh guard.
    tube("iron",(0,0,0),(0,.312,0),.214,.158,n=24,bevel=.012)
    tube("jade",(0,.316,0),(0,.433,0),.245,n=24)
    for s in [-1,1]:
        x=s*.336
        beam("frame",(0,.387),(x,.61),.087,.098,.0)
        box("jade",(x,.7,.0),(.081,.306,.126))
        tube("brass",(x*.84,.824,.0),(x*1.18,.824,.0),.089,n=16)
    with assembly((0,.824,.0),tilt=.296):
        tube("ink",(0,0,-.473),(0,0,.19),.173,.329,n=32)
        tube("jade",(0,0,.063),(0,0,.236),.348,n=32,bevel=.014)
        for z in [-.38,-.31,-.24,-.17,-.1]:
            tube("iron",(0,0,z),(0,0,z+.029),.243+.197*z,.247+.197*z,n=30)
        tube("filament",(0,0,.23),(0,0,.262),.317,n=40)
        turned("brass",[(.227,.344),(.271,.346),(.28,.314),(.243,.313)],40)
        for i in range(-4,5):
            x=i*.068
            half=(.316**2-x*x)**.5
            tube("iron",(x,-half,.284),(x,half,.284),.009,n=8)
    save("yard_lamp")


def scanner():
    tube("iron",(0,-.042,0),(0,.381,0),.188,.137,n=23)
    tube("jade",(0,.319,0),(0,.746,0),.293,n=21)
    box("frame",(0,.79,0),(1.614,.108,.233))
    # Curved, open lattice. The upper mast stays visible through the grid.
    for i in range(23):
        x=(i-11)*.171
        z=.132*x*x
        tube("bone",(x,.738,z),(x,1.622,z+.074),.017 if i%2 else .027,n=8)
    for h in [.731,.973,1.286,1.62]:
        for i in range(11):
            x=(i-5.5)*.342
            nx=x+.342
            dz=(h-.732)*.084
            tube("bone",(x,h,.132*x*x+dz),(nx,h,.132*nx*nx+dz),.032,n=8)
    for s in [-1,1]:
        tube("rust",(s*.626,.78,-.036),(.0,1.174,1.166),.032,n=8)
        tube("iron",(s*1.824,.795,.443),(.0,.559,-.221),.034,n=8)
        tube("rust",(s*1.832,.793,.429),(.0,1.621,.019),.022,n=7)
    tube("jade",(.0,1.166,1.039),(.0,1.166,1.338),.078,.112,n=17)
    save("watch_array")
