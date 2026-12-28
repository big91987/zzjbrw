"""A repurposed grain elevator. Dimensions in metres, south is the incoming road."""

from math import cos, pi, sin, tau
from random import Random

from architecture import (
    aerial, cable, drain, facade, gooseneck, ladder, pipe,
    razor_wire, sandbags, searchlight, steps, transom, veranda,
)
from mesh_parts import assembly, beam, box, fabric, panel, plate, tube


def handrail(x0,x1,y,z,mat="hazard",height=1.08):
    count=max(1,round((x1-x0)/1.95))
    for i in range(count+1):
        box(mat,(x0+(x1-x0)*i/count,y+.5*height,z),(.058,height,.058),0)
    for h in [.5*height,height]:
        tube(mat,(x0,y+h,z),(x1,y+h,z),.036,n=7)
    box("frame",((x0+x1)/2,y+.074,z),(x1-x0,.145,.039),0)


def lamp(x,y,z):
    with assembly((x,y,z)):
        box("iron",(0,0,0),(.238,.44,.189),.024)
        box("redlight",(0,.022,.105),(.15,.305,.063),.024)
        for k in range(4):
            box("zinc",(0,.136-.08*k,.153),(.212,.021,.023),0)
        box("frame",(0,.234,.076),(.282,.061,.26),tilt=-.085)


def claw(s):
    # A split disk from the mill's original threshing-wheel sign. The gang
    # painted over the stamp, leaving the bare edges of three sheared cuts.
    points=[(s*.029,-1.181),(s*.029,1.181)]
    for i in range(1,19):
        a=pi*i/19
        points.append((s*1.181*sin(a),1.181*cos(a)))
    panel("ink",points,.513,.082)
    for j in range(10):
        a=pi*(j+.5)/10
        x,y=s*1.083*sin(a),1.083*cos(a)
        tube("zinc",(x,y,.546),(x,y,.598),.034,n=6)
    with assembly((0,0,.57)):
        d=0.043
        for i in range(14):
            a,b=(i+.18)*pi/14,(i+.91)*pi/14
            panel("stripe",[(s*(d+r*sin(t)),r*cos(t)) for r,t in
                [(.943,a),(.943,b),(.835,b),(.835,a)]],0,.033)
        for j in range(3):
            m=.102+j*.222
            panel("bone",[(s*m,.633-j*.102),(s*(m+.15),.461-.122*j),
                (s*(m+.136),.198-.136*j),(s*(m-.021),-.67+j*.128),
                (s*(m+.033),.111-.114*j)],.017,.043)


def leaf(s):
    # Origin is a real pivot on the lower hinge. Both halves swing into the yard.
    box("ink",(s*2.792,2.691,0),(5.558,5.267,.296),.031)
    for k in range(6):
        x=s*(.491+.925*k)
        box("frame" if k in (0,5) else "iron",(x,2.72,.162),(.904,5.187,.105),.018)
        for y in (.481,1.771,3.392,4.954):
            for dx in (-.341,.341):
                tube("brass",(x+dx,y,.201),(x+dx,y,.268),.041,n=6)
        box("frame",(x-.321*s,2.673,-.204),(.137,5.28,.187),.015)
    for z in (.261,-.338):
        for y in (.27,1.49,3.737,5.114):
            box("iron",(s*2.819,y,z),(5.628,.27,.17),.014)
            box("rebar",(s*2.819,y+.112,z+(.12 if z>0 else -.114)),(5.628,.065,.153),.008)
    for dx in (.31,2.487,5.348):
        box("frame",(s*dx,2.69,.323),(.295,5.363,.188),.016)
        for y in (.32,1.461,3.695,5.159):
            tube("zinc",(s*dx,y,.414),(s*dx,y,.472),.075,n=6)
    for y in (.809,4.427):
        tube("iron",(0,y-.571,0),(0,y+.57,0),.193,n=16,bevel=.012)
        for dy in (-.475,.381):
            tube("brass",(0,y+dy,0),(0,y+dy+.11,0),.227,n=16)
        beam("iron",(.091*s,y),(2.38*s,2.657),.257,.162,.291)
        beam("rebar",(2.4*s,2.658),(5.44*s,y),.247,.157,-.383)
    for i in range(7):
        box("hazard",(s*(.81+.666*i),.835,.235),(.327,.761,.049),.002,roll=-s*.518)
    box("stripe",(3.742*s,2.641,.223),(3.55,1.748,.023),0)
    box("frame",(3.983*s,2.654,.27),(3.01,1.345,.092),.012)
    for y in (2.241,2.691,3.143):
        box("ink",(s*4.024,y,.354),(3.118,.164,.155),.015)
        box("zinc",(s*4.452,y,.372),(2.238,.124,.147),.015)
    if s>0:
        # The astragal closes the seam, including at the reticle's dead centre.
        box("iron",(5.592,2.679,.111),(.185,5.194,.091))
    rng=Random(81726+s)
    for i in range(21):
        x=s*(.814 if i<11 else 1.827)+rng.uniform(-.267,.353)
        y=rng.uniform(1.869,3.444) if i<11 else rng.uniform(3.932,4.955)
        r=rng.uniform(.021,.069)
        tube("rebar",(x,y,.211),(x,y,.234),r,r*.81,n=9)
        tube("ink",(x,y,.229),(x,y,.237),r*.644,r*.571,n=9)
    with assembly((s*5.6,2.69,0)):
        claw(-s)


def loading_gate():
    for s in (-1,1):
        with assembly((s*12.25,0,0)):
            box("cement",(0,1.02,0),(13.019,2.71,1.262),.038)
            box("spall",(0,.331,0),(13.044,1.025,1.794),.046)
            box("chipped",(0,4.948,0),(13.006,1.68,1.342),.024)
            for i in range(3):
                x=(i-1)*4.239
                box("ink",(x,3.217,-.499),(4.211,1.854,.144))
                box("frame",(x,2.776,.21),(4.228,.869,.658),.018)
                box("cement",(x,3.932,.188),(4.306,.451,1.021),.035,tilt=.164)
                for j in (-1,1):
                    box("iron",(x+j*1.145,3.428,.157),(.17,.76,1.02),.017)
                with assembly((x,2.428,.975)):
                    sandbags(5,2)
                if (s,i) in [(-1,0),(1,1)]:
                    with assembly((x+.381,3.244,.111),yaw=.144*s):
                        tube("ink",(0,.139,-.121),(0,.139,1.69),.078,n=12)
                        tube("frame",(0,.139,1.545),(0,.139,1.873),.13,n=12)
                        tube("ink",(0,.139,1.86),(0,.139,1.893),.072,n=12)
            for x in (-6.172,-2.132,2.132,6.172):
                box("cement",(x,2.892,0),(.627,6.102,2.114),.076)
                box("chipped",(x,1.61,1.071),(.733,3.379,.881),.034,tilt=-.132)
                box("frame",(x,4.98,1.097),(.49,1.722,.154),.017)
            box("slab",(0,5.923,-.177),(13.143,.321,3.633),.037)
            if s<0:
                handrail(-6.36,6.36,6.083,-1.921,"iron")
            else:
                handrail(-6.36,-4.907,6.083,-1.921,"iron")
                handrail(-2.937,6.36,6.083,-1.921,"iron")
            with assembly((s*2.227,6.095,1.146)):
                razor_wire(8.11,r=.379)
            drain(s*4.238,5.585,1.611,"frame")
        x=s*6.01
        box("iron",(x,2.831,.378),(.489,5.569,1.457),.035)
        for y in (.855,4.308):
            for k in (-1,1):
                box("frame",(x,y+k*.551,.09),(.851,.206,.919),.027)
        for y in (1.72,3.738):
            lamp(x,y,1.143)
        box("hazard",(s*5.885,2.643,1.15),(.192,1.296,.081))
        for dx in (.215,.729):
            tube("iron",(s*(6+dx),-.05,2.016),(s*(6+dx),1.062,2.016),.129,n=12)
            for y in (.551,.866):
                tube("hazard",(s*(6+dx),y,2.016),(s*(6+dx),y+.115,2.016),.132,n=12)
        with assembly((-9.69 if s<0 else 11.544,6.09,.01)):
            sandbags(5,3)
    box("iron",(0,5.774,-.138),(13.427,.64,2.812),.027)
    for z in (1.239,-1.62):
        for y in (5.528,6.045):
            box("frame",(0,y,z),(13.492,.109,.327))
        handrail(-6.28,6.28,6.101,z,"iron",1.259)
        for k in range(14):
            box("hazard",((k-6.5)*.904,5.812,z+(.161 if z>0 else -.161)),(.445,.438,.034),0,roll=-.512)
        for x in (-4.81,4.81):
            with assembly((x,6.191,z),0 if z>0 else pi):
                gooseneck(0,0,0)
    with assembly((-.59,6.121,.918)):
        sandbags(8,3)
    # An improvised lookout perched on only one end of the bridge.
    with assembly((-6.794,6.083,-.335)):
        for x in (-1.84,1.84):
            for z in (-1.444,1.444):
                box("iron",(x,1.578,z),(.199,3.20,.199))
                beam("frame",(x,1.985),(.423*x,3.021),.124,.114,z)
            box("iron",(x,.596,0),(.113,1.248,2.892))
            for k in range(3):
                box("frame",(x+.062,k*.338+.251,0),(.069,.257,2.948))
        for z in (-1.44,1.44):
            box("chipped",(0,.731,z),(3.833,1.491,.29))
            box("rebar",(0,1.463,z),(3.917,.233,.45))
            for x in (-.634,.634):
                box("ink",(x,2.274,z),(.091,1.403,.129))
        box("iron",(0,3.127,0),(4.737,.174,3.832),.028,tilt=.064)
        for i in range(17):
            box("frame",((i-8)*.274,3.222,0),(.043,.088,3.862),0,tilt=.064)
        with assembly((-1.751,2.724,-1.429)):
            aerial(4.82)
        box("ink",(1.367,3.513,.741),(.414,.714,.398))
        tube("redlight",(1.367,3.861,.741),(1.367,4.132,.741),.133,n=14)
    cable((-8.64,10.08,-1.402),(10.823,13.24,-10.874),2.14,.028)
    cable((-8.64,10.51,-1.402),(10.823,13.66,-10.874),2.26,.024)
    with assembly((13.961,.091,-1.816),yaw=pi):
        ladder(5.997)
    with assembly((8.33,0,-11.514),yaw=-pi/2):
        steps(9.519,6.083,1.94,35,"iron")
        for z in (-.913,.913):
            for i in range(1,5):
                x=i*1.873
                h=6.082*x/9.519
                box("frame",(x,h*.49,z),(.115,h+.041,.173))
                box("slab",(x,.143,z),(.493,.391,.412),.034)
                if i>1:
                    beam("rebar",(x-1.864,h-1.312),(x,.311),.076,.072,z)
                beam("hazard",(x-1.876,h-.241),(x,h+.931),.041,.091,z)
        for i in range(7):
            box("hazard",(i*1.36+.025,i*.868+.18,0),(.062,.027,1.873),.002)


def wall(section):
    rng=Random(64363+section)
    box("chipped",(0,.933,0),(12.51,2.66,.862),.029)
    box("slab",(0,.193,0),(12.526,1.128,1.135),.038)
    for j in range(4):
        x=(j-1.5)*3.125
        h=rng.uniform(4.19,5.07)
        box("cement" if section==1 else "frame",(x,(2+h)/2,0),(3.116,h-2,.306),.023)
        if section!=1:
            for k in range(9):
                box("iron" if j in [0,3] else "rebar",(x+(k-4)*.351,(h+2.171)*.5,.158),
                    (.085,h-2.025,.127),0)
        else:
            box("chipped",(x,2.372,0),(3.122,.217,.731),.021)
            if j==2:
                box("spall",(x,3.546,-.143),(1.431,1.792,.226),.028,roll=-.137)
                for s in (-1,1):
                    box("ink",(x+s*.59,3.545,-.26),(.12,2.188,.093),.004,roll=-.137)
        box("frame",(x,h,0),(3.184,.172,.471),.023)
        if section==2 or (section==0 and j==1):
            beam("iron",(x-1.631,2.073),(x+1.682,h-.23),.25,.157,-.243)
        x-=1.5625
        box("chipped",(x,1.412,0),(.475,3.26,1.225),.061)
        box("iron",(x,3.959,0),(.221,2.102,.524))
        box("rebar",(x,4.911,.258),(.086,1.374,.099),.005,tilt=.482)
    if section==2:
        for k in range(11):
            x=(k-5)*1.129
            y=rng.uniform(3.837,4.751)
            tube("rebar",(x,y-1.46,.211),(x,y+.892,.614),.103,.071,n=8)
            tube("iron",(x,y+.892,.614),(x+.107,y+1.4,.693),.136,.01,n=7)
    else:
        with assembly((0,5.109,.171)):
            razor_wire(12.49,r=.362)
    for z in (-.351,.399):
        box("iron",(0,2.167,z),(12.522,.16,.219),.009)


def flood():
    searchlight(0,0,0)


def hoop(y,r,mat,h=.12,n=56):
    tube(mat,(0,y,0),(0,y+h,0),r,n=n)


def bin_tower(old):
    # The older western bin was cast in lifts, the newer pair are steel lined.
    r=4.746 if old else 4.147
    body="chipped" if old else "bone"
    top=20.647 if old else 18.295
    color="oxide" if old else "teal"
    tube("chipped",(0,-.361,0),(0,.741,0),r+.401,r+.273,n=56)
    hoop(.701,r+.226,"cement",2.145)
    hoop(2.782,r+.269,"slab",.34)
    hoop(3.067,r,body,top-3.071)
    for j in range(1,11):
        hoop(3.068+(top-3.068)*j/11,r+.036,"cement" if old else "zinc",.063)
    for j in range(28):
        with assembly((0,0,0),yaw=tau*(j+.5)/28):
            box("cement" if old else "iron",(0,(3.051+top)/2,r-.046),
                (.197 if old else .106,top-3.05,.145),0)
            if j%2:
                box("chipped",(0,1.13,r+.235),(.436,3.543,.583),.034,tilt=-.122)
    hoop(top-5.085,r+.111,color,2.182)
    hoop(top-5.73,r+.107,color,.272)
    hoop(top-.31,r+.143,"frame",.46)
    tube("iron",(0,top,0),(0,top+1.483,0),r+.312,.891,n=56)
    for j in range(28):
        a=tau*j/28
        tube("zinc",((r+.362)*sin(a),top,(r+.362)*cos(a)),(.814*sin(a),top+1.51,.814*cos(a)),.042,n=6)
    hoop(top+1.463,.889,"frame",.447,n=28)
    hoop(top+1.909,.96,"zinc",.121,n=28)
    for j in range(5):
        with assembly((0,0,0),yaw=.354+j*tau/5):
            tube("zinc",(0,top+.268,r-1.123),(0,top+1.563,r-1.123),.343,n=16)
            for k in range(3):
                tube("iron",(0,top+1.091+.181*k,r-1.123),(0,top+1.198+.181*k,r-1.123),.427,.321,n=16)
    # Manway, bolted flange, grain chute and sampling ladder.
    with assembly((0,0,r+.266)):
        tube("iron",(0,1.462,-.11),(0,1.462,.204),.83,n=24)
        tube("zinc",(0,1.462,.194),(0,1.462,.263),.713,n=24)
        tube("frame",(0,1.462,.256),(0,1.462,.359),.593,n=24)
        for j in range(12):
            x,y=.652*sin(tau*j/12),1.462+.652*cos(tau*j/12)
            tube("brass",(x,y,.26),(x,y,.348),.047,n=6)
        for x in (-.343,.343):
            pipe([(x,1.31,.332),(x,1.31,.533),(x,1.56,.533),(x,1.56,.332)],.034,"zinc")
    with assembly((0,0,0),yaw=.829):
        for s in (-1,1):
            tube("frame",(s*.378,3.564,r-.541),(s*.378,1.104,r+1.432),.201,n=14)
            tube("iron",(s*.378,1.354,r+1.233),(s*.378,1.156,r+1.41),.257,n=14)
        box("hazard",(0,1.751,r+.736),(1.372,.342,.715),.033,tilt=.038)
        box("ink",(0,1.832,r+1.111),(.893,.093,.052))
    with assembly((0,0,0),yaw=-1.236):
        with assembly((0,.04,r+.306)):
            ladder(top,.642,"frame")
        for i in range(8):
            y=3.565+2.055*i
            for j in range(8):
                a,b=pi*j/8,pi*(j+1)/8
                tube("hazard",(.541*cos(a),y,r+.522+.777*sin(a)),
                    (.541*cos(b),y,r+.522+.777*sin(b)),.026,n=6)
        for j in range(1,8,2):
            a=pi*j/8
            tube("frame",(.541*cos(a),3.546,r+.522+.777*sin(a)),
                (.541*cos(a),17.963,r+.522+.777*sin(a)),.027,n=7)


def headhouse():
    box("slab",(0,-.162,0),(8.19,.477,8.593),.021)
    box("cement",(0,15.882,0),(7.56,22.505,7.929),.042)
    box("brick",(0,2.296,3.714),(7.36,4.721,.538))
    with assembly((0,0,-3.963),yaw=pi):
        facade(7.477,4.773,"brick",[(0,3.389,0,3.347)],.387)
    for s in (-1,1):
        with assembly((3.771*s,0,0),yaw=pi*s/2):
            facade(7.934,4.743,"cement",[(-1.884,2.844,2.308,3.35),(1.884,2.844,2.308,3.35)],.416)
    for s in (-1,1):
        for j in (-1,0,1):
            box("chipped",(s*3.684,13.984,j*3.802),(.725,27.339,.623),.014)
            if j:
                box("chipped",(j*3.561,13.741,s*3.915),(.618,27.921,.527),.014)
            else:
                box("chipped",(0,16.016,s*3.915),(.618,23.33,.527),.014)
        for i in range(4):
            y=i*4.761+2.823
            if i:
                box("frame",(s*3.815,y,.0),(.411,1.287,7.487),.027)
            for z in (-1.884,1.884):
                with assembly((s*4.17,y,z),yaw=pi*s/2):
                    transom(0,0,0,2.918,1.127,4,"iron", "pane" if not i else ("glasslit" if i==2 else "glass"))
        with assembly((0,0,0),yaw=(0 if s>0 else pi)):
            for x in (-1.82,1.82):
                box("oxide",(x,14.924,3.988),(3.065,23.415,.23),.034)
                for i in range(5):
                    box("rebar",(x+.598*(i-2),14.924,4.137),(.061,23.412,.086),0)
                for i in (5.225,9.446,15.981,19.643,24.767):
                    transom(x,i,4.352,2.533,1.517,4,"iron","glass")
                    box("frame",(x,i+.912,4.592),(2.712,.113,1.159),.012,tilt=.154)
            if s>0:
                box("iron",(0,1.753,4.234),(3.725,3.61,.277))
            for i in range(19):
                if i>15 or s>0:
                    box("teal",(0,.146+i*.178,4.436),(3.368,.162,.091),.006,tilt=.083)
            box("hazard",(.0,.224 if s>0 else 2.953,4.518),(3.447,.156,.108))
            for x in (-1.711,1.711):
                box("iron",(x,1.726,4.3),(.178,3.526,.406),.016)
            gooseneck(-2.412,3.25,4.092)
            drain(3.621,27.179,4.232,"rebar")
        box("ink",(s*3.862,23.907,.0),(.677,3.379,2.347))
    for y in (4.59,13.291,22.156,27.11):
        box("slab",(.0,y,0),(8.293,.316,8.679),.017)
    box("slab",(0,27.384,0),(9.153,.379,9.553),.042)
    for s in (-1,1):
        handrail(-4.511,4.511,27.577,s*4.627,"frame")
        with assembly((s*4.523,27.577,0),yaw=pi/2):
            handrail(-4.609,4.609,0,0,"frame")
    for x in (-1.852,0,1.852):
        box("teal",(x,28.819,-.833),(1.738,2.735,4.191),.036)
        for k in range(8):
            box("ink",(x,28.739+.133*k,1.272),(1.445,.112,.125),0,tilt=.317)
        tube("frame",(x,30.141,-.87),(x,30.672,-.87),.776,n=20)
        tube("iron",(x,30.658,-.87),(x,30.924,-.87),.886,.291,n=20)
    with assembly((3.054,27.578,-3.247)):
        aerial(6.633)
        for x in (-2.625,.726):
            tube("zinc",(0,4.869,0),(x,0,3.796),.026,n=6)
        tube("redlight",(0,6.643,0),(0,6.962,0),.139,n=12)


def elevator():
    # Motor, tensioners and an enclosed screw conveyor across the drive.
    box("iron",(0,-.174,0),(51.274,.339,2.037),.016)
    for s in (-1,1):
        z=s*.899
        handrail(-25.508,25.508,0,z)
        for y in (-1.329,-.151):
            box("frame",(0,y,z),(51.327,.18,.201),.012)
        for k in range(26):
            x=(k-12.5)*1.947
            beam("rebar",(x-.979,-1.32),(x,.0),.106,.108,z)
            beam("rebar",(x,-.0),(x+.979,-1.32),.106,.108,z)
    box("teal",(0,.36,-.257),(50.343,.709,.861))
    for i in range(28):
        box("iron",((i-13.5)*1.783,.366,-.257),(.085,.772,.936))
    for x in (-25.,-15.141,24.894):
        box("frame",(x,.238,-.257),(1.827,1.624,1.711),.033)
        for i in range(4):
            box("iron",(x+.317*i-.475,.431,.64),(.188,1.332,.121))
        tube("frame",(x,-.384,-.258),(x,-2.054,-.258),.695,.424,n=16)
    for x in (-25.,24.894):
        for s in (-1,1):
            box("iron",(x+1.224*s,-2.626,0),(.141,5.03,.166))
            beam("frame",(x-1.189*s,-1.594),(x+1.189*s,-4.831),.146,.17,.018)
        tube("zinc",(x,-1.31,-.26),(x,-4.429,-.26),.375,n=18)
        tube("rebar",(x,-3.686,-.26),(x,-3.392,-.26),.445,n=18)
        for z in (-1.041,1.042):
            cable((x,-.841,z),(14.119,-.841,z),abs(14.119-x)*.125,.049)
    for x in (-23.,-17.12,-10.83,-4.681,1.411,7.067,20.278):
        gooseneck(x,1.124,.879)


def grist_lorry():
    """Short-wheelbase mill truck, stove-in roof, sideboards split off the flatbed."""
    from convoy import heavy_wheel, undercarriage
    from motor_wrecks import steering
    from ruins import pane, fall

    rng=Random(113329)
    with assembly((0,-.073,0),tilt=.073,roll=-.042):
        undercarriage([-2.177,2.194],-3.814,3.528,(2.194,1))
        box("iron",(2.468,1.04,0),(1.771,.247,2.315),.087)
        box("hazard",(2.474,1.474,0),(1.803,.671,2.397),.114)
        box("bone",(3.294,1.741,0),(.242,.263,2.226),.061)
        box("ink",(3.421,1.3,0),(.147,.574,1.541),.035)
        for i in range(7):
            box("zinc",(3.506,1.089+i*.072,0),(.036,.027,1.466),.006)
        box("iron",(3.533,.759,0),(.33,.282,2.573),.043,tilt=.094)
        box("frame",(1.679,1.983,0),(.17,1.826,2.249),.042)
        box("rebar",(2.375,2.826,.013),(1.671,.167,2.482),.061,tilt=.112,roll=-.115)
        box("hazard",(2.891,2.79,-.563),(1.067,.202,1.192),.042,roll=-.212)
        for s in (-1,1):
            z=1.109*s
            box("iron",(1.686,2.27,z),(.109,1.034,.11))
            box("frame",(3.166,2.316,z),(.106,1.215,.127),.021,roll=.219)
            with assembly((3.212,2.238,z*.501),yaw=pi/2,tilt=-.233):
                pane(rng,1.097,.853,"ink",1.0)
                pipe([(-.52,-.437,.113),(.019,.114,.105),(.149,.133,.146)],.019,"ink")
                box("ink",(.172,.121,.162),(.673,.024,.028),.004,roll=-.15)
            with assembly((3.324,1.804,1.219*s),yaw=.822 if s>0 else -.066):
                box("oxide",(-.776,-.324,0),(1.638,.754,.136),.039)
                box("bone",(-.764,-.159,.072*s),(1.536,.145,.026))
                box("iron",(-1.397,-.282,.131*s),(.268,.067,.088))
                with assembly((-.868,.478,0)):
                    pane(rng,1.395,.904,"frame",.53)
                pipe([(-.207,-.031,.027*s),(-.113,.234,.365*s),(-.263,.577,.313*s),(-.283,.727,.012*s)],.023)
                box("ink",(-.109,.31,.42*s),(.152,.347,.226),.041,roll=-.039)
                box("zinc",(-.194,.302,.421*s),(.023,.286,.184),.005)
            box("ink",(2.042,1.859,s*.595),(.496,.217,.706),.034)
            box("rubber",(1.861,2.084,s*.595),(.16,.592,.727),.064,roll=.19)
            for k in range(3):
                tube("iron",(1.881,2.166+k*.04,z*.502),(2.058,1.979+k*.04,z*.535),.025,n=8)
            for i in range(2):
                x=1.064+i*.112
                box("zinc",(x,.418+.287*i,z),(.54,.054,.349),.009,roll=.089)
            for x in (-2.177,2.194):
                box("iron",(x,1.189,z),(.892,.099,.565),.013)
                for d in (-1,1):
                    box("frame",(x+d*.58,.994,z),(.542,.095,.573),.012,roll=-.827*d)
            with assembly((3.373,1.372,z*.878),yaw=pi/2):
                for mat,a,b,r in [("ink",0,.117,.171),("zinc",.112,.131,.159),("glass" if s<0 else "iron",.124,.138,.141)]:
                    tube(mat,(0,0,a),(0,0,b),r,n=18)
        with assembly((2.781,2.018,.671),yaw=-pi*.5,tilt=-.841):
            steering()
        tube("frame",(-1.072,.686,.688),(.637,.686,.688),.327,n=16,bevel=.016)
        box("timber",(-1.21,1.269,0),(5.319,.173,2.276))
        for k in range(11):
            box("plank",(-3.612+.483*k,1.379,0),(.471,.082,2.294),.004)
        for x in (-3.709,1.346):
            for k in range(4):
                box("timber",(x,1.526+k*.26,0),(.1,.238,2.446))
        for s in (-1,1):
            for x in (-3.732,-2.01,-.352,1.427):
                if s>0 and x<0 and x> -2.1:continue
                box("frame",(x,1.832,s*1.214),(.107,1.356,.104),.011)
            if s<0:
                for k in range(4):
                    box("plank",(-1.103,1.524+k*.26,-1.159),(5.197,.234,.101))
            else:
                for j in range(4):
                    x=rng.uniform(.218,.738)
                    y=1.427+j*.266
                    panel("timber",[(x,y),(1.417,y),(1.417,y+.234),(x-.62,y+.234),
                        (x,y+.125),(x-.193,y+.101)],s*1.177,.127)
        for k in range(3):
            with assembly((-1.747,1.433,k*.583-.682),yaw=.023*k):
                sandbags(4,3-k)
        with assembly((.634,1.414,-.616),yaw=-.34):
            sandbags(2,3)
    with assembly((1.441,.273,1.482),yaw=-.332,roll=.714):
        heavy_wheel(0,0,0,1,True)
    with assembly((-1.727,.069,1.684),yaw=.19):
        sandbags(4,2)
    with assembly((-.207,.043,2.628),yaw=-.463):
        sandbags(1,1)
    for i in range(5):
        box("plank",(-2.26,.048+.061*i,1.555+.19*i),(2.274+.29*i,.121,.229),
            .011,yaw=.183*i-.461,roll=-.061*i)
    fall(rng,1.79,-.154,.914,2.021,1.411,.48,20)


def breakwater():
    """Welded road obstacles and an empty checkpoint stove."""
    from ruins import fall
    rng=Random(877281)
    for x in [-3.528,-.051,3.11]:
        with assembly((x,.843,rng.uniform(-.62,.62)),yaw=rng.random()*.673,roll=rng.uniform(-.268,.071)):
            for yaw,roll in [(0,.796),(0,-.796),(pi/2,0)]:
                with assembly((0,0,0),yaw=yaw,roll=roll):
                    box("frame",(0,0,0),(2.702,.212,.063))
                    for y in (-.109,.109):
                        box("iron",(0,y,0),(2.717,.048,.204))
                    for dx in (-1.199,1.199):
                        box("bone",(dx,0,.036),(.172,.176,.027))
            for s in (-1,1):
                box("rebar",(0,0,.152*s),(.522,.545,.059),.021)
                for t in (-1,1):
                    for u in (-1,1):
                        tube("zinc",(.173*t,.173*u,.172*s),(.173*t,.173*u,.222*s),.045,n=6)
    with assembly((-.65,.33,-.041)):
        razor_wire(8.735,r=.382)
    fall(rng,1.331,-.172,-.474,3.221,1.146,.59,21)
    with assembly((1.726,.001,.871),tilt=.063):
        hoop(.0,.367,"frame",.866,24)
        hoop(.864,.348,"ink",.009,24)
        for y in (.05,.343,.606,.843):
            hoop(y,.382,"iron",.046,24)
        for j in range(11):
            a=j*tau/11
            box("ink",(.373*sin(a),.699,.373*cos(a)),(.071,.081,.032),0,yaw=a)


def drive_room():
    # Built from the apron inwards. A single axle drives two cup belts. The
    # tensioner has dropped on the left; spilled wheat and jute plug the boot.
    from fittings import ring, bolts, anglepoise
    from letterpress import notice, page
    from residence import table
    from preserves import bottle
    for s in (-1,1):
        x=s*1.034
        box("cement",(x,.247,-2.346),(1.847,.487,1.646),.042)
        for u in (-.783,.783):
            box("iron",(x+u,2.406,-2.478),(.136,4.115,.393))
        for z in (-2.263,-2.826):
            box("ink",(x,3.033,z),(1.462,3.142,.083))
            for i in range(7):
                y=1.639+.437*i+.173*s
                box("zinc",(x,y,z+.106),(1.265,.295,.217),.032,tilt=.19)
                box("frame",(x,y+.076,z+.224),(1.203,.101,.043))
        tube("iron",(x-.761,1.132,-2.498),(x+.761,1.132,-2.498),.617,n=24)
        box("teal",(x,1.412,-1.843),(1.726,1.426,.254),.054)
        box("iron",(x,1.405,-1.685),(1.342,.951,.081),.034)
        for i in range(8):
            box("frame",(x,1.063+i*.099,-1.599),(.976,.069,.109),.003,tilt=.287)
        for side in (-1,1):
            box("rebar",(x+side*.683,1.473,-1.654),(.095,1.261,.117))
            for i in range(6):
                tube("brass",(x+side*.678,.918+.224*i,-1.61),(x+side*.678,.918+.224*i,-1.556),.039,n=6)
        box("hazard",(x,2.226,-2.244),(1.915,.122,1.241),.021)
        with assembly((2.196*s,1.262,-1.86),yaw=s*.624):
            tube("frame",(0,0,-.462),(0,0,.457),.458,n=26)
            box("ink",(0,-.51,-.063),(.768,.306,1.119),.013)
            for i in range(21):
                a=tau*i/21
                box("iron",(.473*cos(a),.473*sin(a),0),(.112,.041,.783),0,roll=a)
            tube("ink",(0,0,.414),(0,0,.491),.467,n=26)
            ring(0,0,.473,.428,.054,"rebar")
            for i in range(11):
                a=tau*i/11
                box("zinc",(.25*cos(a),.25*sin(a),.512),(.356,.061,.066),.013,roll=a+.36)
            ring(0,0,.584,.247,.021,"iron")
            for i in range(-4,5):
                box("iron",(.084*i,0,.592),(.025,.862-.026*i*i,.033),0)
            tube("brass",(0,0,.568),(0,0,.641),.073,n=8)
            bolts(0,0,.536,.417,10,.031,.042)
        for z in (-3.136,-.573,2.813):
            box("iron",(s*3.161,2.301,z),(.223,4.611,.211),.014)
            beam("frame",(3.166*s,3.557),(2.251*s,4.33),.132,.157,z)
        box("rebar",(0,4.19,2.123*s),(6.717,.262,.292))
        box("ink",(0,4.037,2.123*s),(1.589,.107,.318))
        for dz in (-.076,.076):
            tube("light",(-.741,3.951,2.123*s+dz),(.741,3.951,2.123*s+dz),.037,n=10)
    with assembly((-3.293,.027,1.248),yaw=pi/2):
        for j in range(3):
            x=(j-1)*.834
            box("jade",(x,1.198,.364),(.816,2.418,.723),.028)
            box("frame",(x,1.213,.761),(.764,2.264,.13),.023)
            for k in range(7):
                box("iron",(x,.258+k*.056,.832),(.481,.026,.027),0)
            for dx in (-.176,.176):
                box("milk",(x+dx,1.838,.847),(.312,.241,.075),.019)
                box("ink",(x+dx,1.818,.889),(.224,.012,.023))
                box("stripe",(x+dx+.021,1.842,.895),(.014,.112,.02),roll=.413*j-.67)
            box("ink",(x+.279,1.272,.903),(.058,.224,.122))
            for k in range(3):
                dx=(k-1)*.16
                tube("light" if j+k==3 else "stripe",(x+dx,1.448,.829),(x+dx,1.448,.886),.056,n=12)
            pipe([(x,2.334,.31),(x,3.756,.312),(x+.17,3.939,.331),(x+.827,3.94,.358)],.066,"frame")
    with assembly((3.249,0,1.323),yaw=-pi/2):
        table(.017,.512,2.616,.903,.916)
        box("timber",(0,1.652,.068),(2.281,1.195,.117))
        notice(12,.516,1.608,.135,.651,.08)
        notice(4,-.401,1.654,.134,.513,-.093)
        anglepoise(.935,.918,.398,"teal")
        with assembly((.42,.929,.566),tilt=-pi/2,roll=-.074):
            page(13,.29,.433)
        for x in (-.883,-.61,-.447):
            with assembly((x,.917,.454)):
                bottle("wine",10,True)
        box("chipped",(-.325,.259,.515),(.669,.528,.53),.022)
        with assembly((-.621,.044,1.491),yaw=.164):
            sandbags(2,2)
    pipe([(-2.911,3.258,-.816),(-2.716,3.652,-.731),(-1.643,3.717,-.644),
        (.987,3.703,-.634),(2.841,3.673,-.616),(3.026,.723,-.692)],.081,"rebar")
    cable((-3.038,3.655,1.341),(-1.781,3.191,-2.165),.779,.033)
    cable((1.73,3.683,-2.732),(3.211,2.613,-.299),.788,.027)

