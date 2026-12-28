"""Grey Harbour's daily paper, a fireproof print hall with a narrow editorial wing."""

from itertools import pairwise
from math import atan2, cos, pi, sin, tau
from random import Random

from architecture import aerial, arch, cable, drain, facade, pipe, steps, transom, veranda
from fittings import anglepoise, bolts, books, pressure_gauge, ring
from letterpress import frame, notice, page, sheet
from mesh_parts import assembly, beam, box, loft, panel, tube
from residence import table
from ruins import broken_floor, concrete, fall, pane


def glazing(rng,width,sill,head,cap,trim="frame",broken=.41):
    # Segmental arch in a double wythe of brick with a projecting stone sill.
    half=width*.5
    arch(-half,half,head,.271*width,cap,-.21,.42,"brick","chipped",11)
    for d in [-1,1]:
        box("slate",(d*(half+.077),.5*(head+sill),-.139),(.135,head-sill,.424),.004)
    box("slate",(0,sill,-.092),(width+.423,.169,.672))
    for j in range(3):
        with assembly(((j-1)*width/3.,(head+sill)*.5,-.112)):
            pane(rng,width/3.,head-sill,trim,broken)
    for j in range(7):
        a=(j+.5)*pi/7
        tube(trim,(0,head,-.112),(half*cos(a),head+width*.271*sin(a),-.112),.022,n=7)
    if rng.random()>broken:
        panel("pane",[(half*cos(j*pi/12),head+width*.271*sin(j*pi/12)) for j in range(13)],-.16,.026)


def stack():
    # Staged taper, hoop bands and one missing piece of the crown. A low flue
    # passes through the machine room and joins the surviving brick boiler.
    box("slate",(0,1.042,0),(3.48,2.521,3.48),.038)
    for y,h,r,t in [(2.21,1.17,1.667,1.564),(3.38,10.1,1.417,.979),(13.48,4.91,.979,.826)]:
        tube("brick",(0,y,0),(0,y+h,0),r,t,n=28,bevel=.016)
        for k in range(int(h//1.43)+1):
            d=k*1.43
            tube("iron",(0,y+d,0),(0,y+d+.109,0),r+(t-r)*d/h+.047,n=28)
    tube("chipped",(0,3.141,0),(0,3.537,0),1.768,1.675,n=28)
    tube("ink",(0,18.376,0),(0,18.396,0),.762,n=26)
    for j in range(19):
        a=j*tau/26
        with assembly((.74*cos(a),18.385,.74*sin(a)),yaw=pi*.5-a):
            h=.414+.432*min(1.,min(j,18-j)*.33)+.149*cos(1.63*j)
            box("hearth",(0,.5*h,0),(.234,h,.189),0)
            if j in range(3,16):box("slab",(0,.903,0),(.247,.174,.328),0)
    for j in range(38):
        y=3.742+j*.372
        r=1.417-(y-3.38)*.041
        for s in [-1,1]:
            tube("rebar",(s*.216,y,r-.073),(s*.216,y,r+.201),.027,n=6)
        tube("rebar",(-.231,y,r+.184),(.231,y,r+.184),.025,n=6)


def editorial(rng):
    base=.126
    floor=4.12
    # The press room and the editors' desks share a thick masonry fire wall.
    with assembly((-5.38,0,.588),yaw=pi*.5):
        facade(18.63,9.12,"chalk",[(-4.886,2.637,0,2.97),(.692,3.442,4.973,7.638)],.356)
        transom(.692,6.3055,-.144,3.442,2.665,5,"ink","pane")
        for x in [-6.346,-3.426]:
            box("slate",(x,1.478,-.182),(.294,3.177,.471))
        box("slate",(-4.886,3.137,-.179),(3.646,.337,.534))
    with assembly((-13.62,0,.554),yaw=-pi*.5):
        facade(18.647,4.05,"brick",[(x,2.632,.989,3.569) for x in [-5.94,-.828,5.123]],.423)
        with assembly((0,4.05,0)):
            facade(18.647,6.14,"brick",[(x,2.527,.971,2.857) for x in [-6.786,-2.13,4.947]],.423)
        for x in [-5.94,-.828,5.123]:
            transom(x,2.279,-.133,2.632,2.58,4,"timber","pane")
        for x in [-6.786,-2.13,4.947]:
            transom(x,5.964,-.13,2.527,1.886,3,"timber","pane")
        drain(-8.826,9.11,.149)
    with assembly((-9.502,0,-8.822),yaw=pi):
        facade(8.25,9.303,"brick",[(.0,4.796,5.027,7.934)],.413)
        transom(0,6.481,-.091,4.796,2.907,6,"teal","pane")
    with assembly((-9.502,0,9.942)):
        for y,h in [(0,3.988),(3.988,4.242),(8.23,2.095)]:
            with assembly((0,y,0)):
                holes=[]
                for j in [-1,0,1]:
                    x=2.413*j
                    lower=.863 if j else .042
                    if y>8:
                        holes.append((x,1.601,.467,1.648))
                        transom(x,1.0575,-.113,1.601,1.181,3,"ink","pane")
                    else:
                        holes.append((x,1.641,lower,h))
                        if j:
                            with assembly((x,0,0)):glazing(rng,1.641,lower,3.139,h,"jade",.24)
                        else:
                            arch(-.82,.82,3.124,.451,h,-.21,.42,"brick","chipped")
                            transom(0,2.863,-.13,1.641,.529,3,"jade","pane")
                            for d in [-1,1]:
                                with assembly((d*.801,0,-.356),yaw=-d*1.738):
                                    transom(-d*.396,1.326,0,.791,2.463,2,"jade","pane")
                                    box("teal",(-d*.394,.569,0),(.791,.952,.134))
                                    tube("brass",(-d*.671,1.216,-.092),(-d*.671,1.216,.096),.056)
                facade(8.244,h,"brick",holes,.42)
        # An open pair of doors is recessed into the lower arch. Upstairs
        # the middle opening has French doors behind a curved fire balcony.
        for d in [-1,1]:
            box("chipped",(d*3.792,4.843,.14),(.474,9.71,.528))
            box("slab",(d*3.792,.754,.169),(.729,1.628,.711))
            box("milk",(d*3.792,9.934,.173),(.778,.527,.711))
        for y in [3.896,8.122,10.29]:
            box("slate",(0,y,.027),(8.619,.232,.838))
            box("zinc",(0,y+.119,.179),(8.912,.072,.783))
        box("slab",(0,4.027,.728),(6.764,.191,1.866))
        veranda(-3.279,3.279,4.12,1.601,"jade",1.091)
        for s in [-1,1]:
            with assembly((3.283*s,4.12,.751),yaw=pi*.5):veranda(-.817,.817,0,0,"jade",1.091)
            for x in [1.296,3.133]:
                tube("iron",(s*x,2.945,.042),(s*x,3.964,1.547),.076)
                with assembly((x*s,3.52,.534),yaw=pi*.5):
                    ring(0,0,0,.303,.033,"iron")
        pipe([(3.492,.176,.304),(3.492,8.429,.304),(3.656,8.651,.22),(3.659,10.219,.22)],.071,"teal")
    # Lower and upper stockroom have a real stair well at the back.
    concrete("plank",[(-13.43,-8.574),(-5.622,-8.574),(-5.622,9.742),
          (-13.43,9.742),(-13.43,.698),(-10.439,.698),(-10.439,-6.706),(-13.43,-6.706)],floor,.293)
    with assembly((-11.846,base,.673),yaw=pi*.5):steps(7.379,floor-base,1.896,22,"timber")
    with assembly((-10.466,floor,-3.),yaw=pi*.5):veranda(-3.613,3.613,0,0)
    veranda(-13.315,-10.391,floor,.737)
    # Joists above the desks extend to the dormers. Missing plaster lets
    # the top row of windows cast light all the way to the stair.
    for j in range(9):
        box("timber",(-9.5,8.364,-8.171+2.146*j),(8.12,.287,.177))
    box("roof",(-9.5,10.193,.48),(8.638,.269,19.633),.019,tilt=-.031)
    with assembly((-12.598,10.416,5.351),roll=-.171):aerial(3.847)
    # A cluster of dentil corbels carries the projecting cornice.
    for n in range(23):
        box("milk",(-13.382+n*.351,10.081,10.164),(.154,.252,.416),0)


def clerestory(rng):
    # A north-light sawtooth roof, exposed trusses and a bay stripped down
    # to its rafters. One corner has caved in over the loading platform.
    for i in range(3):
        x=-5.417+i*6.333
        for z in [-8.591,-4.392,.028,4.395,8.226]:
            with assembly((x,0,z)):
                for y in [7.529,7.654]:
                    box("frame",(3.166,y,0),(6.49,.103,.213),.006)
                beam("iron",(0.,7.824),(4.987,10.438),.188,.192,.0)
                beam("iron",(4.987,10.442),(6.335,7.798),.182,.192,.0)
                for j in range(5):
                    u=1.244*j
                    h=7.739+.514*u
                    beam("frame",(u,h),(u+1.237,7.69),.109,.129,.0)
                    if j:box("frame",(u,.5*(7.671+h),0),(.118,h-7.671,.121))
                if z in [-8.591,8.226]:
                    panel("brick",[(0,7.591),(4.99,10.404),(6.334,7.591)],0,.351)
                    tube("slate",(3.886,8.744,-.21),(3.886,8.744,.23),.613,n=24)
                    for k in range(-3,4):
                        bar=2*(.545**2-(k*.134)**2)**.5
                        box("ink",(3.886,8.744+k*.134,.248),(bar,.097,.063),0,tilt=.302)
        for k in range(5):
            u=k*1.219
            box("frame",(x+u,7.858+.52*u,-.172),(.116,.148,17.9))
        for j in range(12):
            z=-8.202+j*1.485
            if (i==0 and j<4) or (i==1 and j==7):continue
            box("roof",(x+2.461,9.243,z),(5.818,.113,1.493),.005,roll=.482)
            box("zinc",(x+2.463,9.311,z-.743),(5.859,.083,.077),0,roll=.482)
            with assembly((x+5.734,9.158,z),yaw=pi*.5,tilt=-.472):
                pane(rng,1.483,2.934,"iron",.393)
        box("iron",(x+6.363,7.814,-.115),(.544,.219,18.334))
        for z in [-4.37,.066,4.378]:
            if i==1:continue
            box("iron",(x+6.342,3.784,z),(.125,7.549,.324))
            for s in [-1,1]:
                box("ink",(x+6.342,3.784,z+s*.174),(.357,7.559,.066))
                tube("frame",(x+6.342,6.346,z),(x+6.342,7.582,z+1.173*s),.083,n=8)
            box("cement",(x+6.342,.337,z),(.591,.673,.72))


def shell():
    rng=Random(6581)
    box("hearth",(-9.507,-.119,.574),(8.225,.49,18.82))
    box("slab",(4.11,-.119,-.193),(19.139,.49,17.587))
    editorial(rng)
    with assembly((4.095,0,8.484)):
        bays=[(-7.094,3.399),(-2.659,3.399),(1.918,4.452),(6.862,3.879)]
        facade(19.029,7.854,"brick",[(x,w,.0 if j==2 else .99,7.854)
             for j,(x,w) in enumerate(bays)],.42)
        for j,(x,w) in enumerate(bays):
            with assembly((x,0,0)):
                if j!=2:
                    glazing(rng,w,.99,5.692,7.854,"iron",.492)
                    for y in [2.429,4.334]:box("iron",(0,y,-.094),(w,.077,.184))
                else:
                    arch(-w*.5,w*.5,5.193,1.23,7.854,-.213,.427,"brick","chipped")
                    transom(0,4.706,-.151,w,.967,7,"ink","pane")
                    for d in [-1,1]:
                        with assembly((d*3.31,0,.247)):
                            box("teal",(0,2.178,0),(2.354,4.213,.128))
                            for i in range(11):
                                box("marine",((i-5)*.206,2.214,.079),(.051,4.146,.065),0)
                            for y in [.249,2.134,4.138]:
                                box("frame",(0,y,.166),(2.457,.107,.126),0)
                            for y in [.0,2.08]:
                                beam("zinc",(-d*1.096,y+.222),(d*1.083,y+1.988),.153,.072,.224)
                            for t in [-.78,.78]:
                                box("iron",(t,4.341,0),(.081,.611,.089))
                                tube("rust",(t,4.544,-.088),(t,4.544,.146),.137,n=16)
                            tube("brass",(-d*.882,1.047,.149),(-d*.882,1.467,.149),.043)
                    box("ink",(0,4.527,.137),(9.437,.131,.203))
                    box("marine",(0,4.893,1.306),(9.518,.149,2.883),.013,tilt=.102)
                    for t in [-4.498,-2.188,2.188,4.498]:
                        tube("iron",(t,6.44,.117),(t,4.855,2.649),.047)
                        box("slate",(t,6.427,.189),(.413,.41,.36))
        for x in [-9.022,-4.865,-.731,4.586,9.189]:
            box("brick",(x,3.92,.049),(.61,7.973,.647))
            for y in [.661,6.98,7.722]:
                box("chipped",(x,y,.053),(.821,.197,.837))
        drain(-5.396,7.923,.185)
        drain(8.599,7.893,.157)
    with assembly((13.642,0,-.159),yaw=pi*.5):
        xs=[-6.266,-2.108,2.147,6.335]
        facade(17.39,7.811,"brick",[(x,3.142,.788,7.811) for x in xs],.42)
        for i,x in enumerate(xs):
            with assembly((x,0,0)):
                glazing(rng,3.142,.788,5.91,7.811)
                for j in [2.43,4.378]:box("iron",(0,j,-.068),(3.132,.068,.167))
                box("brick",(-2.089,3.861,.066),(.601,7.921,.514))
                for y in [.891,6.34,7.668]:box("slate",(-2.089,y,.067),(.764,.18,.762))
        drain(-3.834,7.81,.239)
        for y in [7.216,7.489,7.791]:box("frame",(0,y,.026),(17.918,.066,.481))
    with assembly((4.092,0,-8.837),yaw=pi):
        facade(19.03,7.816,"brick",[(-5.893,4.747,1.37,6.594),(.236,4.272,1.37,6.594),(6.374,4.98,.0,7.816)],.419)
        transom(-5.893,3.982,-.067,4.747,5.224,6,"ink","pane")
        transom(.236,3.982,-.067,4.272,5.224,6,"ink","pane")
    clerestory(rng)
    with assembly((11.264,0,-6.351)):stack()
    fall(rng,-2.76,.129,-7.812,3.09,3.412,1.63,84)
    for u in range(5):
        with assembly((-4.271+u*.856,.86,-7.291),yaw=.478*u,tilt=.179+.413*u,roll=.231*u):
            box("frame",(0,0,0),(.12,.217,5.127))
            box("roof",(0,.087,0),(.767,.063,4.184))


def handwheel(radius,n,style="marine"):
    tube("ink",(0,0,-.134),(0,0,.141),radius*.179,n=24,bevel=.009)
    tube("brass",(0,0,.134),(0,0,.168),radius*.12,n=16,bevel=.012)
    for i in range(n):
        a=i*tau/n
        with assembly((.0,.0,.0),roll=a):
            beam(style,(0,.04),(radius*.142,radius*.947),.089*radius,.111,0)
        for k in range(5):
            b,c=a+k*tau/(n*5),a+(k+1)*tau/(n*5)
            p,q=(radius*cos(b),radius*sin(b)),(radius*cos(c),radius*sin(c))
            beam("frame",p,q,.103*radius,.183,.0)
            box(style,(radius*cos(b),radius*sin(b),.004),(.147*radius,.079*radius,.154),0,roll=b)
    ring(0,0,.096,radius-.031,.028,"zinc")
    bolts(0,0,.142,.149*radius,8,.022)


def rotary():
    # 1.21 m of web from the right-hand reel over the dancers, through two
    # opposed impression rolls, under the cutter and into the delivery tray.
    box("slate",(4.85,.179,.574),(9.673,.134,3.213))
    with assembly((4.624,.237,.514)):
        box("ink",(0,.084,0),(8.818,.199,1.94),.046)
        for d in [-1,1]:
            z=d*.789
            for u in [-3.824,-2.622,-1.333,-.13,1.138,2.476,3.833]:
                box("teal",(u,.537,z),(.328,.933,.283),.046)
                box("marine",(u,.235,z),(.422,.162,.458),.037)
            box("jade",(0,1.018,z),(8.848,.239,.324),.03)
            for u in [-1.278,1.278]:
                plate=[(-.979,.877),(-.918,1.492),(-.663,1.78),(-.638,3.386),
                       (-.469,3.804),(.467,3.804),(.64,3.427),(.668,1.781),(.914,1.493),(.99,.877)]
                panel("marine",[(u+x,y) for x,y in plate],z,.251)
                box("teal",(u,3.79,z),(1.517,.151,.294),.034)
                box("jade",(u,2.811,z+d*.14),(.426,1.84,.11),.024)
                for x in [-.442,.442]:
                    tube("zinc",(u+x,1.264,z+d*.14),(u+x,4.041,z+d*.14),.048,n=10)
                    tube("brass",(u+x,3.791,z+d*.14),(u+x,3.888,z+d*.14),.122,n=8)
            for u in [-2.478,.0,2.478]:
                box("ink",(u,1.58,z),(.124,1.031,.206))
            beam("marine",(3.042,1.123),(3.884,2.281),.171,.19,z)
            beam("marine",(-3.943,1.036),(-3.412,2.091),.181,.19,z)
        for x,y,r,material in [(-3.412,2.101,.319,"ink"),(-2.487,2.011,.128,"ink"),
                               (-1.278,1.653,.469,"zinc"),(-1.278,2.547,.418,"rubber"),
                               (-1.278,3.195,.204,"ink"),(0,2.176,.13,"brass"),
                               (1.278,1.653,.469,"ink"),(1.278,2.54,.421,"zinc"),
                               (1.278,3.27,.27,"rubber"),(2.487,2.182,.128,"zinc"),
                               (3.877,2.231,.956,"paper")]:
            tube(material,(x,y,-.649),(x,y,.649),r,n=32,bevel=.013)
            tube("zinc",(x,y,-1.086),(x,y,1.136),.094,n=18,bevel=.009)
            for side in [-1.,1.]:
                tube("brass",(x,y,side*.889),(x,y,side*1.043),.181,n=18,bevel=.009)
                bolts(x,y,side*1.014,.134,6,.027,.046*side)
        for i in range(9):
            ring(3.877,2.231,.651,.216+.083*i,.006,"cloth")
        path=[(3.86,3.19),(3.51,3.128),(2.53,2.329),(1.277,2.124),
              (0.,2.052),(-1.274,2.124),(-2.47,2.145),(-3.461,2.454),
              (-3.727,2.236),(-3.897,1.479),(-4.692,1.312)]
        for a,b in pairwise(path):
            beam("paper",a,b,.018,1.214,0)
        for x,y,r,material in [(-1.278,1.653,1.186,"oxide"),(-1.278,3.269,.346,"jade"),
                               (1.278,1.653,.433,"jade"),(1.278,2.54,.421,"jade")]:
            with assembly((x,y,1.219)):handwheel(r,8 if r>.6 else 6,material)
        for d in [-1,1]:
            pipe([(-3.491,2.171,-.94*d),(-3.491,4.579,-.94*d),(-.885,4.579,-.94*d),
                  (1.411,4.579,-.94*d),(1.411,3.791,-.94*d)],.052,"frame")
            for x in [-2.619,2.084,3.723]:
                tube("brass",(x,1.139,d*.744),(x,1.291,d*.744),.069)
                tube("bottle",(x,1.291,d*.744),(x,1.492,d*.744),.088)
                tube("brass",(x,1.483,d*.744),(x,1.519,d*.744),.111)
        pressure_gauge(1.819,3.734,1.081,.286,1.072)
        box("ink",(-.557,4.487,0),(5.887,.243,1.844),.034)
        for x in [-1.388,1.377]:
            for d in [-1,1]:
                tube("rust",(x+d*.31,4.486,0),(x+d*.31,3.337,0),.113,n=14)
        table(-4.891,.0,1.342,1.896,1.063)
        box("cloth",(-4.846,1.187,0),(.991,.246,1.312))
        for k in range(7):
            box("paper",(-4.884,1.111+.029*k,.006),(.989,.016,1.354),.002,yaw=.034*sin(k*2.12))
    # Dynamo and its transmission in the boiler aisle.
    with assembly((7.528,.132,-3.752)):
        for d in [-1,1]:
            box("cement",(d*1.759,.387,0),(.683,.787,1.539))
            tube("brass",(d*1.771,.9,-.632),(d*1.771,.9,.632),.307,n=24)
        tube("teal",(-1.356,1.116,0),(1.356,1.116,0),.881,n=32,bevel=.043)
        for j in range(18):
            a=j*tau/18
            box("jade",(0,1.116+.866*cos(a),.866*sin(a)),(2.183,.158,.083),.013,tilt=a)
        tube("iron",(-2.52,1.114,0),(2.021,1.114,0),.178,n=18)
        with assembly((-2.121,1.114,0),yaw=-pi*.5):handwheel(1.061,7)
        pipe([(0,1.392,-.273),(0,2.359,-.273),(0,2.359,-2.618),(3.539,2.359,-2.618)],.211,"rust")
        for i in range(5):
            u=.309+.571*i
            tube("iron",(u,2.359,-2.618),(u+.089,2.359,-2.618),.293,n=21)
        for d in [0,1]:
            h=.163*d
            cable((-2.12,1.273,-.29),(-3.876,6.174,1.383+h),.062,.052,"ink")


def edition(x,y,z,turn=.0,width=.442):
    with assembly((x,y,z),yaw=turn,tilt=-pi*.5):
        sheet("edition",0,13,16,lambda u,v:((u-.5)*width,(v-.5)*width*1.382,
              .01*(.14*sin(15*u+.6*v)+1.67*u**4*(1-v)**3)+.003),inset=.0)


def newsstack(x,y,z,turn=0.,height=.49):
    with assembly((x,y,z),yaw=turn):
        box("paper",(0,height*.5,0),(.452,height,.641),.018)
        for j in range(7):
            box("cloth",(0,(j+.172)*height/7,0),(.467,.013,.657),.004,yaw=.061*sin(j*.87))
        edition(0,height+.003,0)
        for d in [-1,1]:
            box("timber",(d*.142,height*.5,0),(.011,height+.046,.667),.002)


def typewriter():
    box("ink",(0,.057,0),(.493,.107,.373),.023)
    box("jade",(0,.129,-.09),(.464,.118,.206),.037)
    tube("ink",(-.278,.22,-.116),(.259,.22,-.116),.049,n=22,bevel=.004)
    for d in [-1,1]:
        tube("brass",(.238*d,.214,-.116),(.288*d,.214,-.116),.035,n=12)
        tube("iron",(d*.195,.083,-.163),(d*.199,.222,-.113),.031)
        tube("zinc",(d*.153,.181,-.033),(d*.153,.217,-.033),.049,n=15)
    for j in range(4):
        for i in range(10):
            x=(i-4.5)*.041+(j%2-.5)*.023
            z=.161-.036*j
            y=.112+j*.013
            tube("iron",(x,.076,z),(x,y,z),.011,n=6)
            tube("paper",(x,y,z),(x,y+.009,z),.016,n=10)
    box("ink",(0,.112,.191),(.289,.027,.039))
    box("paper",(.073,.329,-.157),(.222,.253,.011),0,tilt=-.17)
    tube("zinc",(-.261,.231,-.103),(-.361,.318,.083),.009,n=8)


def lead_case(rng):
    for j in range(7):
        box("timber",(0,.084+j*.102,0),(1.714,.124,.621),.01)
        for d in [-1,1]:
            z=.351+rng.uniform(0,.07)
            box("boards",(d*.412,.093+j*.102,z-.061),(.79,.083,.199))
            box("ink",(d*.412,.093+j*.102,z+.061),(.113,.035,.051))
            box("brass",(d*.412,.093+j*.102,z+.094),(.077,.033,.012))
    with assembly((0,.87,0),tilt=.356):
        box("timber",(0,0,0),(1.849,.104,.799))
        for j in range(13):
            box("boards",((j-6)*.148,.079,0),(.013,.074,.782),0)
        for j in range(6):
            box("boards",(0,.078,(j-2.5)*.148),(1.781,.076,.013),0)
        for j in range(5):
            for i in range(12):
                x=(i-5.5)*.148
                z=(j-2)*.148
                for k in range(rng.randint(2,6)):
                    box(rng.choice(["zinc","ink","iron"]),
                        (x+rng.uniform(-.04,.04),.087,z+rng.uniform(-.04,.04)),
                        (.026,.076,.048),0,roll=rng.uniform(-.53,.54),yaw=rng.random()*pi)


def composing_room():
    rng=Random(36227)
    with assembly((-9.388,.127,0)):
        for i in range(3):
            with assembly((-3.145,0,4.964+i*1.727),yaw=pi*.5):
                lead_case(rng)
        for j in range(4):
            for k in range(2):
                newsstack(1.746+j*.471,0,7.282+.689*k,.046*sin(j*k),rng.uniform(.365,.889))
        table(2.907,-.097,1.12,4.037,.878)
        anglepoise(2.954,.879,.881)
        newsstack(2.826,.881,-1.39,-.133)
        books(2.884,.882,.224,["quilt","wine","ink","ink","paper"])
        edition(2.704,.882,1.448,pi*.463)
        for j in range(5):
            edition(.083+.616*j,.0,8.51+sin(j*1.913)*.482,j*1.264,.39)
    for j in range(2):
        with assembly((11.661,.129,3.226+j*1.849)):
            for k in range(2+j):
                x=k*1.472-1.616
                tube("paper",(x,.714,-.726),(x,.714,.726),.711,n=24,bevel=.022)
                tube("timber",(x,.714,-.734),(x,.714,.734),.177,n=16)
                tube("ink",(x,.714,.732),(x,.714,.74),.124,n=16)
                for z in [-.53,.54]:
                    tube("cloth",(x,.714,z),(x,.714,z+.061),.723,n=28)
    edition(-.278,1.567,.511,.042,.832)
    for j in range(5):
        edition(2.214+.733*j,.133,2.973+.417*sin(j),rng.uniform(-2.32,2.22))
    for j in range(3):
        with assembly((-3.078,.126,-3.712+j*2.208),yaw=pi*.5):
            lead_case(rng)
    cable((-4.871,5.464,7.288),(.993,6.721,4.397),1.139,.031)
    for x in [-.456,3.715,7.868]:
        tube("ink",(x,7.781,4.362),(x,4.842,4.362),.027,n=8)
        tube("jade",(x,4.811,4.362),(x,5.11,4.362),.418,.118,n=26)
        tube("filament",(x,4.768,4.362),(x,4.864,4.362),.204,.21,n=24)
    with assembly((-8.751,4.12,3.406),yaw=pi):
        table(0,0,3.796,1.208,.84,"boards","timber")
        anglepoise(1.417,.851,.094)
        books(-1.416,.847,-.189,["wine","book","jade"])
        newsstack(-1.349,.85,.229,-.264,.17)
        with assembly((.881,.848,.148)):typewriter()
        edition(.062,.849,.173,-.147,.543)
        with assembly((.837,.861,-.297),tilt=-pi*.5):page(10,.267,.373)
        with assembly((-.723,.849,-.12),tilt=-pi*.5,roll=.316):page(8,.372,.521)
        table(-.554,-2.881,3.328,1.244)
        with assembly((-.29,.819,-2.651),yaw=-pi):typewriter()
        anglepoise(-1.768,.831,-2.636,"ink")
        newsstack(.671,.824,-2.977,.258)
    with assembly((-12.26,4.12,5.821),yaw=pi*.5):
        table(0,0,2.833,1.245,.868)
        for j in range(5):
            newsstack((j-2)*.491,.874,.134,rng.uniform(-.082,.082),rng.uniform(.28,.58))
    with assembly((-6.008,4.124,-4.921),yaw=-pi*.5):
        box("timber",(0,1.728,0),(3.471,1.913,.139),.025)
        for j in range(5):notice([7,8,4,14,5][j],(j-2)*.636,1.725+sin(j)*.203,.107,.556,.079*cos(j))
        cable((-1.701,2.766,.0),(1.62,2.766,.093),.341)
    for i in range(4):edition(-7.286-i*.297,4.132,-1.393+i*.383,1.974*i)
