"""Circular pump house adapted for the Bobu infirmary and the quiet upper ward."""

from math import cos, pi, sin, tau

from architecture import aerial, air_conditioner, drain, facade, pipe, transom, veranda
from fittings import anglepoise, books, pressure_gauge, ring
from letterpress import frame, page
from lodging import curtain
from mesh_parts import assembly, beam, box, fabric, panel, plate, tube, turned
from town_materials import save

WELL=(-7.079,0,1.512)
WARD=4.303
RECEPTION=.048
STEPS=24
OPEN=.501


def admission():
    box("slab",(0,-.377,0),(10.482,.699,8.346),.025)
    box("tile",(0,.008,0),(10.197,.08,8.24))
    box("plaster",(0,1.921,-3.973),(10.063,3.887,.265))
    for s in [-1,1]:
        with assembly((s*5.,0,.0),yaw=s*pi*.5):
            slots=[(-1.842,2.224,1.078,2.617)]
            if s<0:slots.append((WELL[2],1.992,0.,2.701))
            else:slots.append((1.901,2.247,1.078,2.617))
            facade(8.005,3.877,"milk",slots,.27)
            for x,w,a,b in slots:
                if a<.1:
                    for dx in [-1.003,1.003]:
                        box("jade",(x+dx,1.337,-.166),(.102,2.677,.369))
                        box("zinc",(x+dx,.211,-.166),(.131,.417,.386))
                    box("jade",(x,2.706,-.153),(2.134,.147,.394))
                    box("light",(x,2.924,-.321),(1.059,.071,.069))
                else:transom(x,(a+b)/2,-.037,w,b-a,4,"teal","pane")
            for j in [-1,1]:
                box("cement",(j*3.923,1.914,0),(.334,3.912,.411))
    # Low coved tile dado, broken only by the stair and receiving door.
    for x,z,w,yaw in [(4.718,.0,7.67,pi/2),(-4.709,-1.707,4.267,pi/2),
                      (-4.709,3.247,1.423,pi/2),(.0,-3.824,9.416,.0)]:
        with assembly((x,0,z),yaw=yaw):
            for mat,y,h in [("jade",.167,.191),("tile",.583,.682),("teal",.962,.141)]:
                box(mat,(0,y,0),(w,h,.065),.003)


def arc_point(r,a,y):
    return r*cos(a),y,-r*sin(a)


def arc_step(mat,a,b,inner,outer,y,depth):
    with assembly((0,0,0),tilt=-pi/2):
        outline=[(r*cos(t),r*sin(t)) for t,r in [(a,inner),(a,outer),(b,outer),(b,inner)]]
        panel(mat,outline,y-depth*.5,depth)


def stairwell():
    # The stair follows the former tank shell. A gap in both stringers
    # gives a full-width landing in line with the openings at each end.
    delta=(tau-2*OPEN)/STEPS
    rise=(WARD-RECEPTION)/STEPS
    with assembly(WELL):
        tube("chipped",(0,-.546,0),(0,.012,0),2.37,n=48,bevel=.019)
        tube("tile",(0,-.152,0),(0,RECEPTION,0),2.226,n=48)
        for y,h,r,colour in [(.0,.44,.445,"jade"),(.409,6.39,.267,"plaster"),
                             (6.726,.477,.373,"teal"),(7.122,.108,.624,"zinc")]:
            tube(colour,(0,y,0),(0,y+h,0),r,n=24)
        for j in range(11):
            y=.451+j*.607
            tube("zinc",(0,y,0),(0,y+.042,0),.289,n=20)
        for j in range(STEPS):
            a=OPEN+delta*j
            b=a+delta
            y=RECEPTION+rise*(j+1)
            arc_step("tile",a,b+.001,.411,2.136,y,.181)
            arc_step("jade",a+.001,a+.025,.517,2.12,y+.003,.016)
            for r in [.473,2.096]:
                tube("zinc",arc_point(r,a,y-.073),arc_point(r,a,y+.911),.026,n=7)
                tube("jade",arc_point(r,a,y+.911),arc_point(r,b,y+rise+.911),.042,n=10)
                tube("zinc",arc_point(r,a,y+.495),arc_point(r,b,y+rise+.495),.019,n=7)
                tube("iron",arc_point(r,a,y-rise-.138),arc_point(r,b,y-.138),.069,n=8)
            if j%4==0:
                tube("iron",arc_point(.26,a,y-.374),arc_point(2.211,a,y-.251),.067,n=10)
        for i in range(6):
            arc_step("tile",-OPEN+i*OPEN/3,-OPEN+(i+1)*OPEN/3,.231,2.341,WARD,.223)
        # The wall has real openings between the horizontal bands. A
        # continuous pane strip lights the treads as the player circles.
        for j in range(STEPS):
            a=OPEN+(j+.5)*delta
            w=2*2.294*sin(.5*delta)
            with assembly(arc_point(2.269,a,0),yaw=a+pi/2):
                for y,h,mat,d in [(.287,.705,"plaster",.226),(.79,.31,"jade",.267),
                                  (1.201,.521,"milk",.227),(3.498,.789,"plaster",.237),
                                  (4.139,.508,"teal",.293),(4.642,.496,"milk",.228),
                                  (6.921,.632,"plaster",.234)]:
                    box(mat,(0,y,.0),(w+.031,h,d),.003)
                for y,h in [(2.28,1.648),(5.75,1.747)]:
                    for dy in [-h*.5,h*.5]:
                        box("jade",(0,y+dy,.019),(w+.069,.119,.264))
                    if j%6==5:
                        box("milk",(0,y,0),(w+.017,h,.223))
                    else:
                        box("pane",(0,y,.0),(w-.012,h,.022),0)
                        box("teal",(-w*.473,y,0),(.047,h,.114))
                        box("jade",(0,y+.266*h,0),(w+.03,.056,.138))
                if j%3==1:
                    box("zinc",(0,4.111,.087),(.081,4.851,.119))
                    for y in [1.697,6.521]:
                        box("teal",(0,y,.12),(.194,.125,.162))
        for y in [3.883,4.181,7.104]:
            with assembly((0,y,0),tilt=-pi*.5):
                turned("jade" if y==3.883 else "slab",
                    [(-.064,2.099),(-.064,2.541),(.084,2.558),(.104,2.157)],48)
        for s in [-1,1]:
            tube("teal",arc_point(2.251,OPEN*s,.0),arc_point(2.251,OPEN*s,7.168),.123,n=10)
        tube("slab",(0,7.212,0),(0,7.481,0),2.512,n=48)
        tube("jade",(0,7.456,0),(0,7.601,0),2.378,n=42)
        # Roof cowl and external air ducts replace the former roof sign.
        tube("iron",(0,7.587,0),(0,7.818,0),1.201,n=32)
        for k in range(4):
            y=7.807+k*.166
            tube("jade",(0,y,0),(0,y+.108,0),1.102,.897,n=32)
            tube("ink",(0,y+.104,0),(0,y+.174,0),.806,n=26)
        tube("zinc",(0,8.414,0),(0,8.826,0),1.121,.268,n=32)
        for a in [.82,2.55,4.728]:
            x,y,z=arc_point(.297,a,0)
            tube("iron",(x,0,z),(x,7.293,z),.037,n=10)
            for yy in [2.744,5.821]:
                tube("light",(x,yy-.367,z),(x,yy+.367,z),.051,n=16)
        for x in [1.222,2.163]:
            box("jade",(x,3.317,0),(.176,.188,2.38))
        box("plaster",(1.619,3.471,.0),(1.137,1.358,2.223))
        box("ink",(1.656,2.797,.0),(.882,.094,2.198))
    # Short covered passage. Its side lights look out over the ambulance.
    for z in [.343,2.714]:
        with assembly((-3.438,WARD,z),yaw=pi if z<1 else 0):
            box("milk",(0,.336,0),(3.403,.678,.178))
            transom(0,1.571,0,3.273,1.823,5,"jade","pane")
            box("jade",(0,.586,.029),(3.497,.131,.251))
            box("plaster",(0,2.581,0),(3.467,.254,.178))
            for x in [-1.583,1.583]:
                box("teal",(x,1.594,.0),(.151,2.058,.241))
    box("slab",(-3.421,4.203,1.526),(3.537,.197,2.601))
    box("tile",(-3.421,4.297,1.526),(3.539,.013,2.611),.002)
    box("teal",(-3.427,6.986,1.522),(3.73,.183,2.863))
    box("slab",(-3.427,7.111,1.522),(4.103,.15,3.129))
    with assembly((-3.317,WARD,2.634),yaw=pi):
        box("jade",(0,.751,0),(2.663,.196,.353))
        for j in range(4):
            with assembly((-.959+j*.654,.831,.037),yaw=.236*cos(j)):
                tube("clay",(0,.0,0),(0,.196,0),.091,.139,n=14)
                tube("ink",(0,.191,0),(0,.206,0),.124,n=12)
                for i in range(11):
                    with assembly((0,.196,0),yaw=2.4*i,roll=.299+.091*i):
                        tube("bottle" if i%2 else "jade",(0,0,0),(0,.391-.011*i,.0),.037,.004,n=8)


def hospital_bed(index):
    for x in [-1.062,1.062]:
        height=1.124 if x<0 else 1.263
        for s in [-1,1]:
            z=.467*s
            tube("zinc",(x,.103,z),(x,height,z),.028,n=12)
            tube("rubber",(x,.079,z-.034),(x,.079,z+.034),.076,n=14)
            tube("zinc",(x,.079,z-.041),(x,.079,z+.041),.043,n=13)
            tube("ink",(x,.214,z),(x,.302,z),.038,n=9)
        tube("jade",(x,height,-.467),(x,height,.467),.036,n=14)
        tube("teal",(x,.831,-.467),(x,.831,.467),.022,n=10)
        for j in range(7):
            z=.116*(j-3)
            tube("teal",(x,.551,z),(x,height,z),.013,n=8)
    box("jade",(0,.531,0),(2.17,.137,1.029),.028)
    box("milk",(0,.684,0),(2.032,.207,1.014),.083)
    box("paper",(.764,.879,.036),( .43,.207,.837),.096,roll=.157,yaw=.066)
    box("milk",(.713,.958,-.032),(.436,.151,.704),.071,roll=.157,yaw=-.061)
    for s in [-1,1]:
        tube("zinc",(-1,.528,.536*s),(.856,.528,.536*s),.021,n=9)
        for x in [-.641,.506]:
            tube("zinc",(x,.529,s*.517),(x,.335,-s*.473),.017,n=8)
    def cover(u,v):
        t=2*u-1
        x=-1.017+v*(1.483+index*.131)+.021*sin(t*9.21)
        side=max(abs(t)-.61,.0)
        z=.567*sin(max(-1.,min(1.,t/.833))*pi*.5)+side*.093*sin(x*27+t*3)
        fold=.019*sin(x*14.25+z*6.33)+.011*cos(31*z+7.633*x)+.006*sin(44*x-23*z)
        return x,.828+fold-.797*side+.043*cos(v*3.33)*(1-abs(t)),z
    fabric("quilt" if index else "cloth",36,28,cover,.017)
    for t in [.043,.821,.886]:
        def trim(u,v):
            x,y,z=cover(u,t+v*.031)
            return x,y+.013,z*1.012
        fabric("canvas" if index else "marine",36,3,trim,.006)
    with assembly((-1.098,.941,.0),yaw=-pi/2):
        box("timber",(0,0,0),(.296,.388,.022),.005)
        with assembly((0,0,.014)):page(13,.277,.337,.002)
        box("zinc",(0,.192,.011),(.162,.061,.062))
    if index:
        tube("zinc",(.755,.0,-.686),(.755,2.116,-.686),.022,n=11)
        tube("ink",(.755,2.114,-.864),(.755,2.114,-.307),.016,n=7)
        box("cloth",(.755,1.908,-.37),(.053,.339,.191),.023)
        box("bone",(.755,1.829,-.37),(.066,.156,.192),.036)
        box("teal",(.721,1.877,-.37),(.012,.082,.171),.002)
        pipe([(.755,1.766,-.39),(.718,1.501,-.401),(.509,1.29,-.598),(.331,.474,-.547)],.007,"teal")


def limb():
    # Salvaged steel knee with a copper damper and a fitted wooden socket.
    plate("rubber",[(.0,.089,-.089,.232,.045),(.039,.105,-.09,.249,.059)],.006)
    plate("timber",[(.044,.098,-.079,.231,.045),(.106,.088,-.066,.173,.061),
                     (.141,.069,-.059,.086,.031)],.012)
    box("frame",(.0,.102,.133),(.201,.061,.071),.016)
    tube("zinc",(0,.104,.0),(0,.462,.0),.043,n=16)
    tube("jade",(0,.217,.0),(0,.536,.0),.071,.086,n=18)
    for y in [.239,.385,.479]:
        tube("brass",(0,y,.0),(0,y+.017,.0),.092,n=19)
    tube("ink",(-.129,.619,.0),(.129,.619,.0),.08,n=20)
    for sign in [-1,1]:
        x=sign*.093
        beam("iron",(x,.443),(x,.617),.037,.114,0)
        beam("brass",(x,.609),(x*.938,.876),.048,.088,-.028)
        tube("zinc",(x,.62,0),(x*1.466,.62,0),.063,n=14)
        tube("ink",(x*1.4,.62,0),(x*1.574,.62,0),.039,n=6)
        tube("oxide",(x,.43,-.042),(x,.581,-.113),.024,n=10)
        tube("zinc",(x,.568,-.111),(x,.712,-.057),.017,n=10)
    with assembly((0,.776,0),tilt=-pi/2):
        turned("plank",[(-.073,.083),(.017,.117),(.287,.159),(.311,.152),(.307,.131),(.011,.083)],24)
        for y,r in [(.252,.162),(.171,.151),(-.008,.117)]:
            turned("frame",[(y,r-.017),(y,r),(y+.049,r+.006),(y+.049,r-.016)],24)
            box("brass",(.033,-r,.023+y),(.066,.017,.067),.004)


def workshop():
    # Sockets and articulated legs on the fitting table, with a full-length
    # crutch leaning on the wall. Do not block the medical passage.
    with assembly((-.941,WARD,-1.379),yaw=pi/2):
        box("jade",(0,.428,-.117),(2.445,.786,.488),.029)
        box("boards",(0,.853,-.036),(2.632,.112,.757),.027)
        for i in [-1,0,1]:
            x=i*.792
            box("teal",(x,.425,.142),(.762,.699,.057))
            box("ink",(x+.273,.661,.193),(.048,.162,.071))
            for y in [.173,.239,.301]:
                box("jade",(x,y,.172),(.584,.016,.032))
        box("teal",(0,.923,.0),(2.202,.027,.475))
        with assembly((.443,.941,-.061),yaw=-.56):limb()
        with assembly((-.182,.944,.031),yaw=.813):limb()
        for p,q in [((.821,.951,.082),(1.167,.951,-.034)),((.913,.953,.179),(1.247,.953,.165))]:
            tube("iron",p,q,.017,n=10)
            tube("oxide",p,tuple(.64*a+.36*b for a,b in zip(p,q)),.027,n=10)
        anglepoise(-.962,.941,-.103,"jade")
        books(-.631,.942,-.018,["ink","book"])
        for i in range(2):
            with assembly((1.389,.0,.0+i*.131),roll=.168+i*.062):
                tube("rubber",(0,0,0),(0,.113,0),.032,n=10)
                tube("iron",(0,.039,0),(0,.502,0),.022,n=10)
                for side in [-1,1]:
                    tube("zinc",(0,.422,0),(side*.126,1.296,0),.018,n=8)
                tube("frame",(-.163,1.298,0),(.163,1.298,0),.038,n=12,bevel=.008)
                tube("ink",(-.073,.877,0),(.073,.877,0),.019,n=9)
    with assembly((-.432,WARD,-2.862)):
        for j in range(3):
            x=.346*j
            tube("teal",(x,.0,0),(x,1.161,0),.144,n=17)
            tube("teal",(x,1.161,0),(x,1.248,0),.144,.078,n=14)
            tube("brass",(x,1.239,0),(x,1.402,0),.033,n=9)
            pressure_gauge(x,1.409,.076,.062,-.711+j*.195)
            tube("paper",(x,.697,0),(x,.823,0),.147,n=16)
        pipe([(-.192,1.311,-.042),(.946,1.311,-.042),(.946,1.797,-.042),(.946,1.797,-.346)],.022,"brass")
        box("ink",(.363,.468,.139),(1.372,.063,.061))


def wheelchair():
    # Two hand rims, independent foot rests and small swivel casters.
    for s in [-1,1]:
        x=.357*s
        with assembly((x,.346,-.132),yaw=pi/2):
            ring(0,0,0,.317,.027,"rubber")
            ring(0,0,0,.291,.013,"zinc")
            ring(0,0,.051*s,.256,.013,"iron")
            tube("iron",(0,0,-.084),(0,0,.078),.042,n=14)
            for j in range(22):
                a=j*tau/22
                tone="zinc" if j%2 else "iron"
                tube(tone,(0,.0,.028*(j%2)),(.291*cos(a),.291*sin(a),0),.003,n=5)
                if j%4==1:
                    tube("iron",(.256*cos(a),.256*sin(a),0),(.256*cos(a),.256*sin(a),s*.054),.006,n=6)
        pipe([(.286*s,.316,-.138),(.286*s,1.003,-.342),(.286*s,1.003,-.534)],.022,"zinc")
        tube("rubber",(.286*s,1.003,-.421),(.286*s,1.003,-.57),.029,n=8)
        pipe([(.286*s,.365,-.129),(.284*s,.451,.193),(.284*s,.114,.506),(.134*s,.113,.517)],.021,"iron")
        tube("zinc",(.284*s,.447,.078),(.284*s,.703,.078),.021,n=10)
        box("timber",(.27*s,.698,.031),(.077,.049,.418),.016)
        box("zinc",(.157*s,.139,.523),(.227,.031,.167),.008)
        tube("ink",(.181*s,.089,.237),(.238*s,.089,.237),.083,n=14)
        tube("iron",(.236*s,.479,.208),(.242*s,.087,.242),.017,n=10)
        tube("zinc",(.273*s,.348,-.122),(-.271*s,.449,.137),.016,n=9)
    box("book",(0,.479,.012),(.597,.093,.478),.023)
    def back(u,v):
        return ((u-.5)*.593,.449+v*.49,-.193-.107*v-.054*sin(u*pi)+.016*sin(u*24.57+.17*v))
    fabric("curtain",26,14,back,.016)


def contents():
    for i,z in enumerate([-1.578,1.451]):
        with assembly((3.084,WARD,z)):
            hospital_bed(i)
            pipe([(1.175,.745,-.604),(1.175,1.471,-.604),(1.175,1.471,.604),(1.175,.745,.604)],.025,"brass")
            for k in [-1,1]:
                tube("ink",(1.189,1.461,k*.403),(1.207,1.461,k*.403+.147),.037,n=9)
    with assembly((3.788,WARD,-.175),yaw=-pi/2):
        box("teal",(0,.424,.0),(.552,.786,.578),.029)
        for i in range(3):
            box("milk",(0,.194+.241*i,.302),(.498,.213,.074))
            box("iron",(0,.222+.241*i,.354),(.198,.036,.043))
        box("tile",(0,.829,0),(.643,.086,.647),.018)
        with assembly((-.143,1.043,-.202),yaw=.317,tilt=-.148):
            frame(9,.174,"frame")
        books(.126,.872,.068,["book","stripe"])
        tube("bottle",(-.153,.872,.094),(-.153,1.111,.094),.062,.051,n=14)
        tube("zinc",(-.153,1.092,.094),(-.153,1.116,.094),.054,n=12)
    # A loop of curtain rail. The privacy screen gathers behind the bed.
    pipe([(1.819,6.694,2.011),(1.819,6.694,.233),(4.366,6.694,.233)],.026,"zinc")
    curtain(3.309,6.642,.231,1.733,"cloth",.232,1.836)
    for p in [(1.819,6.694,2.011),(1.819,6.694,.233),(3.807,6.694,.233)]:
        tube("iron",p,(p[0],7.161,p[2]),.017,n=7)
    with assembly((1.522,WARD,-2.404),yaw=-.376):wheelchair()
    workshop()
    for x in [1.339,3.162]:
        box("teal",(x,6.942,-1.486),(.279,.14,1.369),.018)
        for dx in [-.051,.051]:
            tube("light",(x+dx,6.877,-2.101),(x+dx,6.877,-.873),.037,n=8)
    # Oil cup and canopy for a wide, low-speed ward fan.
    tube("jade",(1.624,6.487,1.174),(1.624,6.977,1.174),.031,n=12)
    tube("teal",(1.624,6.936,1.174),(1.624,7.102,1.174),.071,.204,n=14)
    save("recovery_room")
    tube("jade",(0,-.071,0),(0,.112,0),.179,.126,n=19,bevel=.009)
    tube("brass",(0,-.123,0),(0,-.071,0),.086,.176,n=19)
    for i in range(4):
        with assembly((0,0,0),yaw=i*pi/2,tilt=.121):
            plate("boards",[(-.012,.112,-.971,-.258,.061),(.013,.112,-.971,-.258,.061)],.004)
            box("brass",(0,0,-.261),(.087,.033,.256))
            tube("zinc",(0,-.028,-.324),(0,.028,-.324),.018,n=8)
    save("ward_fan")
