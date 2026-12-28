"""Grey Harbour rooftop funfair. All rotating parts have explicit bearing origins.

The apparatus, including both support frames, fits the 14 x 12 m eastern
half of the roof. Positive Z faces the boarding platform and the highway.
"""

from math import cos, sin, pi, tau, hypot, sqrt
from random import Random

from town_materials import save
from architecture import cable, pipe, veranda
from fittings import bolts, ring
from letterpress import notice, page
from mesh_parts import assembly, box, tube, beam, fabric, loft, panel
from ruins import concrete, fall

RADIUS = 5.0
CARS = 9
FLOOR = .43
PIN = 2.486
AXLE = RADIUS + PIN + FLOOR


def flange(pos, size, trim="frame"):
    x,y,z=pos
    box(trim,(x,y,z),(.29*size,.43*size,.057),.013)
    for d in [-.109,.109]:
        for h in [-.149,.149]:
            tube("zinc",(x+d*size,y+h*size,z-.052),(x+d*size,y+h*size,z+.052),.024*size,n=6)


def platform():
    concrete("paving",[(-2.952,.997),(2.956,.997),(2.956,3.567),(2.194,4.142),(-1.986,4.142),(-2.952,3.593)],FLOOR,.465)
    for i in range(3):
        h=(i+1)*FLOOR/3
        z=4.927-.317*i
        box("slate",(0,h*.5-.02,z),(3.723,h+.04,.321))
        box("oxide",(0,h-.037,z+.108),(3.746,.082,.122))
        for j in range(3):
            box("brass",(0,h+.004,z+.016-.034*j),(3.582,.009,.012),0)
    for d in [-1,1]:
        x=d*1.736
        pipe([(x,.03,5.026),(x,.98,5.026),(x,1.399,4.098),(x,1.399,3.026),(x,.43,3.026)],.034,"teal")
        veranda(d*1.537,d*.747,FLOOR,1.026,"jade",.994)
    for i in range(16):
        box("ink" if i%2 else "hazard",((i-7.5)*.172,.436,1.125),(.165,.014,.189),.001,yaw=-.286)
    for k in [-1,1]:
        box("iron",(k*.986,.658,1.159),(.269,.433,.18))
        tube("rubber",(k*.987,.786,1.101),(k*.987,.786,.951),.092,n=12)
    # The two rear supports have a common base behind the cars.
    box("slab",(0,.145,-2.687),(7.884,.367,1.043),.035)
    with assembly((0,.0,-3.094)):veranda(-4.838,5.211,.05,0,"teal",.967)


def supports():
    for side in [-1,1]:
        for d in [-1,1]:
            x=d*3.265
            z=side*2.667
            with assembly((x,0,z)):
                box("slate",(0,.212,0),(1.126,.527,1.173),.024)
                box("ink",(0,.507,0),(.937,.083,.922))
                for u in [-1,1]:
                    for v in [-1,1]:
                        tube("zinc",(u*.349,.527,v*.337),(u*.349,.629,v*.337),.052,n=6)
            # Twin angles and zig-zag lacing follow the inward rake.
            def point(t,edge,across=.0):
                return (x*(1-t)+edge*d*(.283-.114*t),.569+t*(AXLE-.569),z*(1.-t)+side*1.684*t+across)
            for edge in [-1,1]:
                for offset in [-.114,.114]:
                    tube("jade",point(.0,edge,offset),point(1.,edge,offset),.072,.061,n=6)
                for j in range(11):
                    tube("frame",point(j/11,edge,-.114),point(j/11,edge,.114),.027,n=6)
            for j in range(16):
                a=1 if j%2 else -1
                for offset in [-.114,.114]:
                    tube("marine",point(j/16,a,offset),point((j+1)/16,-a,offset),.032,n=6)
                if j%4==0:
                    u,v,w=point(j/16,0)
                    box("frame",(u,v,w),(.739-j*.017,.213,.346),.008,roll=d*.409)
                    bolts(u,v,w+.184,.084,4)
        z=side*1.699
        tube("frame",(0,AXLE,z-.24),(0,AXLE,z+.24),.538,.513,n=30)
        tube("brass",(0,AXLE,z-.27),(0,AXLE,z+.27),.39,.417,n=24)
        bolts(0,AXLE,z+.281*side,.35,12,.036,.041*side)
        tube("jade",(0,AXLE,z-.287),(0,AXLE,z+.287),.293,n=20)
    tube("ink",(0,AXLE,-2.037),(0,AXLE,2.037),.218,n=22)
    # A compact reduction drive on a concrete plinth with its own cage.
    with assembly((-4.541,.02,-2.611)):
        box("slab",(0,.283,0),(1.826,.612,1.196))
        for x in [-.474,.186]:
            box("iron",(x,.728,0),(.199,.31,.814))
        tube("marine",(-.779,.969,0),(.321,.969,0),.302,n=24)
        for i in range(12):
            x=-.682+i*.081
            tube("jade",(x-.024,.969,0),(x+.024,.969,0),.342,n=21)
        tube("frame",(.328,.967,0),(.657,.967,0),.259,.173,n=20)
        tube("iron",(.664,.965,.0),(.664,.965,.874),.279,n=18)
        box("stripe",(.623,1.268,.187),(.628,.543,.649),.053)
        for s in [-.718,.72]:
            box("jade",(s,1.562,-.405),(.089,2.114,.073))
        box("teal",(.0,2.592,-.118),(1.932,.089,1.664),.011,tilt=.148)
        cable((.629,1.377,.351),(1.312,2.365,-.037),.521,.021)
        for i in range(3):
            pipe([(.6+i*.058,1.334,.339),(.839,.78,.642),(.922,.195,.642),(1.723,.159,.633)],.017,"rubber")
    drive()
    platform()
    switchgear()


def drive():
    # Straight runs of a belt are common tangents to the two sheaves.
    # The return is outside the boarding fence and clear of the back truss.
    x,y=-3.877,.985
    tube("iron",(x,y,-2.611),(x,y,-3.756),.118,n=16)
    tube("zinc",(x,y,-3.351),(x,y,-3.514),.19,n=20)
    tube("ink",(0,AXLE,-1.871),(0,AXLE,-3.763),.169,n=20)
    small,big=.244,.821
    length=hypot(-x,AXLE-y)
    ux,uy=-x/length,(AXLE-y)/length
    p=(small-big)/length
    for d in [-1,1]:
        h=sqrt(1.-p*p)*d
        a,b=p*ux-h*uy,p*uy+h*ux
        beam("rubber",(x+small*a,y+small*b),(big*a,AXLE+big*b),.045,.144,-3.596)
    for x0,z in [(-3.024,-3.6),(-5.025,-3.6)]:
        box("rust",(x0,.887,z),(.074,1.816,.083))
    for j in range(12):
        box("jade",(-4.022,.139+.147*j,-3.786),(2.014,.039,.061),0)


def pulley(radius):
    tube("iron",(0,0,-.09),(0,0,.09),radius*.271,n=18)
    for z in [-.086,.086]:
        ring(0,0,z,radius,.032,"frame")
    for j in range(7):
        with assembly((0,0,0),roll=j*tau/7):
            beam("teal",(.0,.0),(radius,.0),.094,.125,0.)
            tube("zinc",(radius,.0,-.096),(radius,.0,.096),.029,n=8)
    bolts(.0,.0,-.098,radius*.228,7,.012,-.032)


def switchgear():
    with assembly((1.195,.431,1.484)):
        box("iron",(0,.514,0),(.132,1.046,.114))
        box("jade",(0,1.062,0),(.457,.619,.292),.022)
        box("frame",(0,1.071,.154),(.386,.502,.022))
        for x in [-.085,.085]:
            tube("brass",(x,1.193,.184),(x,1.193,.226),.058,n=12)
        tube("filament",(.085,1.193,.217),(.085,1.193,.269),.041,.033,n=11)
        tube("stripe",(-.085,1.193,.217),(-.085,1.193,.269),.041,.033,n=11)
        box("jade",(0,1.411,.052),(.533,.046,.541),.006,tilt=.187)
        pipe([(.128,.794,.044),(.129,.264,.03),(.376,.056,-.13),(1.552,.053,-1.141)],.024,"rubber")
        for u in [-.126,-.081,-.036,.009,.054,.099]:
            box("ink",(u,.912,.186),(.019,.081,.014),0)
    # The last departure's ticket is held in the spring clip.
    with assembly((1.196,1.495,1.675),roll=.029):
        page(14,.189,.102,.006)


def rim():
    rng=Random(62133)
    def radial(angle,r,z):
        return (sin(angle)*r,-cos(angle)*r,z)
    # Two trussed hoops joined at each hanger. The spacing between the two
    # rings must clear the floating car as it passes through the wheel.
    for side in [-1,1]:
        z=side*1.258
        for r,m,g in [(RADIUS,"oxide",.091),(4.372,"teal",.058),(1.354,"brass",.091)]:
            for j in range(54):
                a=j*tau/54
                b=(j+1)*tau/54
                tube(m,radial(a,r,z),radial(b,r,z),g,n=8)
                if r==RADIUS:
                    tube("brass",radial(a,r,z),radial(a,r,z+side*.103),.088,.061,n=8)
                    if rng.random()>.126:
                        tube("filament",radial(a,r,z+side*.102),radial(a,r,z+side*.193),.062,.051,n=9)
        for i in range(54):
            a=i*tau/54
            b=(i+1)*tau/54
            u,v=(RADIUS,4.372) if i%2 else (4.372,RADIUS)
            tube("teal",radial(a,u,z),radial(b,v,z),.032,n=6)
        for i in range(CARS):
            with assembly((0,0,z),roll=tau*i/CARS):
                for d in [-1.,1.]:
                    beam("oxide",(d*.172,-.22),(d*.077,-4.991),.104,.134,0.)
                    beam("zinc",(d*.553,-1.221),(d*.061,-4.349),.039,.05,.0)
                flange((0,-4.817,.032*side),1.073,"frame")
                for j in range(4):
                    y=-1.329-j*.683
                    box("teal",(0,y,.0),(.872-.179*j,.078,.134),0)
                for j in range(3):
                    y=-1.649-j*.913
                    tube("brass",(0,y,.0),(0,y,.136*side),.082,n=10)
                    if rng.random()>.09:tube("filament",(0,y,.133*side),(0,y,.207*side),.061,.042,n=10)
        tube("jade",(0,0,z-.141),(0,0,z+.141),.963,n=27)
        tube("oxide",(0,0,z-.169),(0,0,z+.169),.726,n=27)
        bolts(0,0,z+.18*side,.614,18,.043,.038*side)
    for i in range(CARS):
        with assembly((0,0,0),roll=tau*i/CARS):
            tube("ink",(0,-RADIUS,-1.419),(0,-RADIUS,1.419),.086,n=14)
            for d in [-1,1]:
                tube("brass",(0,-RADIUS,1.166*d),(0,-RADIUS,1.352*d),.137,n=12)
            for d in [-1,1]:
                tube("zinc",(.967*d,-.812,-1.254),(.967*d,-.812,1.254),.045,n=8)
                tube("iron",(.964*d,-.812,-1.244),(-.967*d,-.811,1.254),.033,n=7)


def carriage():
    # The lower steel pan curves inward. The glass line is kept below
    # the seated eye, while the vent shades clear a standing passenger.
    rim=[(-.691,.878),(.691,.878),(1.044,.596),(1.044,-.596),(.691,-.878),(-.691,-.878),(-1.044,-.596),(-1.044,.596)]
    def course(material,profile):
        loft(material,[[(x*k,y,z*k) for x,z in rim] for y,k in profile])
    course("iron",[(-.171,.749),(-.121,.944),(-.048,1.),(-.006,1.001)])
    course("plank",[(-.017,.974),(.006,.974)])
    course("stripe",[(2.058,1.082),(2.169,1.058),(2.361,.536),(2.396,.226)])
    course("milk",[(2.031,1.087),(2.092,1.093)])
    course("bone",[(2.012,.986),(2.031,.986)])
    for x,z in rim:
        tube("ink",(x,-.012,z),(x,2.133,z),.045,n=8)
        tube("zinc",(x,.794,z),(x,1.094,z),.054,n=8)
        tube("brass",(x,1.914,z),(x,2.046,z),.052,n=8)
    for i,(x,z) in enumerate(rim):
        if i==0:continue
        x2,z2=rim[(i+1)%8]
        for y,m,r in [(.056,"iron",.041),(.681,"milk",.048),(.849,"brass",.037),(1.088,"zinc",.027),(1.926,"milk",.03)]:
            tube(m,(x,y,z),(x2,y,z2),r,n=8)
        # Recessed red steel sides and the cream flash across the middle.
        for bottom,top,m,k in [(.081,.628,"stripe",.993),(.485,.587,"milk",1.01)]:
            loft(m,[[(x*u,bottom,z*u),(x2*u,bottom,z2*u),(x2*u,top,z2*u),(x*u,top,z*u)] for u in [k-.023,k]])
        if i in [2,4,6]:
            for t in [.144,.286,.427,.569,.71,.852]:
                u=x+t*(x2-x)
                v=z+t*(z2-z)
                tube("frame",(u,.668,v),(u,.852,v),.013,n=6)
                for h in [.118,.609]:
                    tube("zinc",(u*.982,h,v*.982),(u*1.015,h,v*1.015),.014,n=6)
    for s in [-1,1]:
        # A hollow bearing and two diagonal hangers on each end of the pin.
        tube("ink",(0,PIN,s*.887),(0,PIN,s*1.078),.13,n=16)
        tube("brass",(0,PIN,s*1.047),(0,PIN,s*1.104),.097,n=16)
        for d in [-1.,1.]:
            tube("zinc",(.729*d,2.131,.701*s),(.028*d,PIN,.944*s),.044,n=10)
            tube("frame",(.714*d,1.937,.812*s),(.01*d,2.442,.942*s),.034,n=8)
            tube("frame",(.792*s,.0,d*.443),(.792*s,.406,d*.443),.027,n=8)
        box("timber",(.812*s,.401,.0),(.376,.083,1.289),.017)
        for j in range(3):
            box("plank",(s*(.693+.116*j),.471,.0),(.107,.063,1.317),.011)
        for h in [.671,.844]:
            box("timber",(.957*s,h,.0),(.053,.161,1.224),.013,roll=-s*.183)
        # A pivoting handle with a gusset on the central stanchion.
        box("brass",(.681*s,.873,.874),(.084,.152,.173),.011)
    tube("brass",(0,2.019,0),(0,1.956,0),.101,.16,n=14)
    tube("filament",(.0,1.957,.0),(.0,1.916,.0),.135,.082,n=14)
    tube("brass",(-.638,1.892,.864),(-.409,1.892,.864),.016,n=7)


def door():
    for x in [0.,1.254]:
        tube("jade",(x,.186,.0),(x,1.082,.0),.037,n=8)
    for h in [.201,.719,1.067]:
        tube("ink",(.0,h,0),(1.263,h,0),.033,n=10)
    for i in range(8):
        box("milk" if i%2 else "stripe",(.132+i*.142,.437,0),(.089,.473,.054),.009,roll=-.126)
    box("brass",(1.233,.931,-.048),(.233,.088,.081),.014)
    tube("ink",(1.143,.931,-.087),(1.143,.931,-.186),.016,.027,n=8)


def booth():
    outline=[(-.879,-.732),(.878,-.732),(.878,.57),(.614,.832),(-.614,.832),(-.879,.57)]
    concrete("teal",outline,.083,.131)
    concrete("milk",[(x*1.186,z*1.193) for x,z in outline],2.731,.189)
    concrete("stripe",[(x*1.091,z*1.148) for x,z in outline],2.88,.177)
    for i,(x,z) in enumerate(outline):
        p=outline[(i+1)%6]
        box("jade",(x,1.333,z),(.093,2.585,.087),.013)
        if i!=0:
            loft("teal",[[(x*t,.027,z*t),(p[0]*t,.027,p[1]*t),(p[0]*t,1.021,p[1]*t),(x*t,1.021,z*t)] for t in [.929,1.032]])
        for h in [1.052,2.239,2.451]:
            tube("brass",(x,h,z),(p[0],h,p[1]),.027,n=8)
    box("timber",(0,1.041,.709),(1.416,.083,.782),.013)
    for k in range(11):
        x=(k-5)*.102
        h=1.398 if abs(k-5)<3 else 1.068
        tube("frame",(x,h,.82),(x,2.441,.82),.017,n=9)
    box("frame",(0,1.398,.817),(.642,.044,.062))
    for d in [-1,1]:
        box("pane",(.854*d,1.638,-.087),(.03,1.149,1.149),0)
        for h in [.26,.382,.501]:
            box("bone",(d*.887,h,-.069),(.057,.052,1.273))
    for i in range(5):
        with assembly((.097+.119*sin(i*7.12),1.092+i*.004,.924+.016*i),yaw=.169*i,tilt=-pi*.5):
            page(14,.128,.073)
    notice(9,.061,.605,.878,.412,.13)
    tube("iron",(.0,.131,-.277),(.0,.594,-.277),.054,n=10)
    tube("stripe",(.0,.591,-.277),(.0,.704,-.277),.239,.247,n=18)
    box("timber",(0,1.546,-.712),(1.454,.12,.226))
    # A strip of stubbed-out punch cards and the empty drawer on its runners.
    for i in range(8):
        box("paper" if i%3 else "oxide",(-.597+i*.17,1.707,-.684),(.139,.218,.174))
    box("ink",(.011,.851,.288),(.767,.216,.612))
    box("plank",(.0,.815,-.168),(.714,.113,.478))
    tube("brass",(.0,.829,-.397),(.0,.835,-.463),.035,.059,n=9)


def terrace():
    # A clipped edge and a separate short dead end leave space for the stairs.
    veranda(-6.973,3.744,.0,6.441,"marine",1.034)
    for x,dist in [(-6.975,11.549),(6.94,10.559)]:
        with assembly((x,.0,6.412),yaw=pi*.5):
            veranda(0.,dist,.0,.0,"marine",1.034)
    with assembly((-5.482,0,4.201),yaw=1.687):booth()
    with assembly((3.317,.0,5.932),yaw=-pi*.5):
        # Leafless stiles and the guard's counter. The open aisle is on the right.
        for z in [-.246,1.962]:
            tube("jade",(.0,.0,z),(.0,1.05,z),.08,n=12)
            tube("brass",(.0,1.05,z),(.0,1.161,z),.116,.072,n=14)
            tube("ink",(.0,.0,z),(.0,.116,z),.194,.137,n=12)
    for x in [-6.36,-2.886,3.679]:
        tube("rust",(x,.0,6.234),(x,3.386,6.234),.042,.028,n=8)
        tube("milk",(x,3.237,6.234),(x,3.463,6.234),.081,.029,n=9)
    # The banner has torn away. Hooks, empty sockets and a few bulbs remain.
    for low,high in [(-6.36,-2.886),(-2.886,3.679)]:
        cable((low,3.254,6.234),(high,3.254,6.234),.628,.019,"rubber")
        count=round((high-low)*2.126)
        for j in range(1,count):
            t=j/count
            x=low+(high-low)*t
            y=3.254-2.512*t*(1.-t)
            tube("iron",(x,y,6.234),(x,y-.168,6.234),.022,.046,n=8)
            if j not in [1,5,6,8]:
                tube("filament",(x,y-.158,6.234),(x,y-.264,6.234),.049,.074,n=10)
    fall(Random(171),-5.783,.0,-4.162,.962,.818,.374,12)


def build():
    supports()
    save("sky_footings")
    rim()
    with assembly((0,0,-3.596)):pulley(.821)
    save("sky_ring")
    pulley(.244)
    save("sky_pulley")
    carriage()
    save("sky_car")
    door()
    save("sky_gate")
    terrace()
    save("ticket_terrace")


if __name__=="__main__":
    build()
