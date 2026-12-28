"""The post and telegraph hall. Public entrance faces local +Z."""
from math import sin, cos, pi, tau, atan2
from random import Random

from architecture import arch, steps, facade, cable, pipe, veranda, aerial, drain
from fittings import anglepoise, books, ring, bolts
from letterpress import label, frame, box_label, page, mat
from mesh_parts import assembly, box, loft, panel, beam, tube
from residence import table, trunk
from ruins import pane, concrete, fall, broken_floor

GROUND=1.15
UPPER=6.55
ROOF=11.93

def hoop(y,r,width,thickness,m,segments=48):
    # Built in short arcs rather than punching a hole in a filled disc.
    for j in range(segments):
        a=(j+.5)*tau/segments
        v=tau/(segments*2.)
        box(m,(r*cos(a),y,r*sin(a)),(width,thickness,2*(r+width*.5)*sin(v)),0,yaw=-a)

def copper():
    # Cracked glazed lantern on an open masonry drum. Missing roof sections
    # project a recognisable pattern of light across the mail floor.
    rng=Random(839)
    y0=14.608
    hoop(ROOF+.054,5.98,.797,.457,"slate")
    hoop(12.371,6.021,.792,.199,"milk")
    hoop(y0-.101,6.017,.952,.346,"jade")
    for j in range(20):
        a=(j+.5)*tau/20
        with assembly((6.*cos(a),12.406,6.*sin(a)),yaw=pi*.5-a):
            box("slate",(-.944,1.027,0),(.271,2.043,.417),.004)
            if j not in [12,13,17]:
                with assembly((.0,1.033,.03)):pane(rng,1.607,1.958,"brass",.681)
    def point(a,t,extra=.0):
        theta=t*1.36
        r=6.201*cos(theta)+extra
        return (r*cos(a),y0+6.944*sin(theta),r*sin(a))
    sides=26
    for j in range(sides):
        a,b=tau*j/sides,tau*(j+1)/sides
        for i in range(7):
            t=i/7
            u=t+.142857
            damaged=j in [4,5,6,7,8,9] and i<5 and (j not in [4,9] or i in [1,2,3])
            if not damaged:
                loft("marine" if (j+i)%7 else "jade",
                     [[point(a,t,dr),point(b,t,dr),point(b,u,dr),point(a,u,dr)] for dr in [-.118,0.]])
                tube("teal",point(a,t,.013),point(b,t,.013),.026,n=7)
            elif i==2:
                cable(point(a,t),point(b,u),1.422,.024)
            if not (j==7 and i<3):
                tube("brass" if j%3==0 else "teal",point(a,t,.071),point(a,u,.071),.094,n=10)
                if i<6:tube("ink",point(a,t,-.142),point(a,u,-.142),.067,n=7)
    hoop(21.372,1.386,.234,.336,"brass",24)
    for j in range(8):
        x,z=1.173*cos(j*pi/4),1.173*sin(j*pi/4)
        tube("jade",(x,21.307,z),(x,23.287,z),.092,n=10)
    tube("teal",(0,23.113,0),(0,23.392,0),1.683,1.416,n=24)
    tube("jade",(0,23.392,0),(0,24.556,0),1.412,.284,n=24)
    tube("brass",(0,24.556,0),(0,26.318,0),.124,.037,n=18)
    for a in [0,.5*pi]:
        with assembly((0.,25.064,0.),yaw=a):ring(0.,0.,0.,.411,.046,"brass")

def letter_wings():
    # A cast brass envelope and three swept feathers each side, set into
    # the masonry keystone. There are no words, numbers or quest symbols.
    tube("jade",(0,0,-.142),(0,0,.119),1.046,n=36,bevel=.036)
    ring(0,0,.121,.932,.052,"brass")
    box("brass",(0,0,.142),(1.329,.826,.092),.026)
    for d in [-1,1]:
        beam("frame",(0,-.086),(d*.62,.381),.053,.025,.201)
        beam("frame",(d*.174,.051),(d*.638,-.38),.034,.021,.201)
        for j in range(3):
            h=.37-j*.263
            x=3.259-.443*j
            panel("brass",[(d*.877,h),(x*d,h+.467),(d*(x-.449),h+.127),(d*.827,h-.289)],.061,.103)
    tube("wine",(0,-.057,.175),(0,-.057,.226),.115,n=18)

def column(h,rad):
    previous=0.
    for m,y,r,u in [("slate",.241,1.419,1.286),("slate",.684,1.199,1.104),
                      ("brass",.744,1.173,1.183),("milk",.917,1.137,1.013),
                      ("chipped",h-.777,1.,.809),("brass",h-.714,.944,1.066),
                      ("slate",h-.327,.986,1.432),("chalk",h,1.419,1.613)]:
        tube(m,(0,previous,0),(0,y,0),r*rad,u*rad,n=20,bevel=.013)
        previous=y
    for j in range(12):
        a=tau*j/12
        tube("slate",(rad*cos(a),.896,rad*sin(a)),(rad*.822*cos(a),h-.807,rad*.822*sin(a)),.074,.045,n=8)

def posting_box():
    tube("iron",(0,0,0),(0,.23,0),.406,.367,n=24,bevel=.014)
    tube("oxide",(0,.201,0),(0,1.644,0),.323,n=26)
    for h in [.353,1.091,1.183,1.548]:
        tube("frame",(0,h,0),(0,h+.064,0),.341,n=24)
    tube("oxide",(0,1.647,0),(0,1.732,0),.401,.36,n=26,bevel=.012)
    tube("iron",(0,1.73,0),(0,1.829,0),.36,.128,n=24)
    box("brass",(0,1.347,.312),(.483,.212,.101),.009)
    box("ink",(0,1.322,.364),(.382,.084,.031))
    box("frame",(0,1.441,.421),(.492,.086,.267),.008,tilt=.381)
    box("wine",(0,.741,.297),(.416,.559,.063),.034)
    box("brass",(.126,.781,.36),(.099,.089,.067))
    with assembly((.0,.811,.347)):
        box("brass",(-.046,0,0),(.167,.113,.021),.007)
        for d in [-1,1]:beam("frame",(-.046,0),(-.046+d*.083,.052),.009,.007,.018)

def face(rng):
    # A deep stepped portico in three actual bays with recessed doors.
    for i in range(7):
        h=GROUND*(i+1)/7
        z=15.283-i*.386
        box("slate" if i%3 else "slab",(0,h*.5,z),(13.689,h,.408),.015)
        box("milk",(0,h-.034,z+.179),(13.713,.068,.081),.01)
    box("mosaic",(0,GROUND-.231,11.162),(14.768,.462,3.636),.008)
    box("slate",(0,.433,11.156),(14.768,.864,3.636),.013)
    for d in [-1,1]:
        box("slate",(d*6.884,.453,14.004),(.768,.991,3.116),.044)
        beam("slate",(d*6.896,.867),(d*6.896,1.224),.776,2.463,13.686)
        with assembly((d*5.515,GROUND,11.956),yaw=d*.158):posting_box()
        for zz in [9.79,12.232]:
            with assembly((d*6.368,GROUND,zz)):column(7.567,.518)
        box("chalk",(d*6.554,10.733,10.877),(1.32,4.437,3.936))
        for x in [5.946,7.156]:
            box("slate",(d*x,10.169,12.749),(.167,3.455,.213),.003)
        tube("jade",(d*6.558,12.988,10.931),(d*6.558,14.333,10.931),.952,.128,n=10)
        with assembly((d*2.409,GROUND,12.162)):column(5.08,.352)
    for x,w in [(-4.344,3.752),(.0,4.843),(4.344,3.752)]:
        arch(x-w*.5,x+w*.5,6.156,w*.456,8.644,12.227,.751,"chipped","milk",13)
        arch(x-w*.5,x+w*.5,5.363,w*.413,7.543,9.141,.381,"slate","milk",11)
        for dx in [-w*.5,w*.5]:
            box("slate",(x+dx,3.292,9.069),(.541,4.447,.872),.009)
        if x:
            with assembly((x,3.152,9.11)):pane(rng,w-.592,3.751,"brass",.134)
        else:
            for side in [-1,1]:
                with assembly((side*2.104,GROUND,9.071),yaw=-side*1.082):
                    box("jade",(-side*.963,1.978,0),(1.887,3.948,.15),.018)
                    for j in range(3):
                        box("timber",(-side*.945,.623+j*1.232,.106),(1.564,.917,.067))
                        box("marine",(-side*.948,.619+j*1.232,.163),(1.307,.711,.043))
                    tube("brass",(-1.483*side,.847,.247),(-1.483*side,1.726,.247),.043,n=12)
        for j in range(9):
            a=(j+.5)*pi/9
            tube("brass",(x,5.23,9.243),(x+cos(a)*w*.479,5.362+sin(a)*w*.428,9.23),.026,n=7)
        box("timber",(x,5.24,9.158),(w,.171,.207))
    box("slab",(0,8.656,10.858),(15.764,.451,4.468))
    box("jade",(0,9.128,12.511),(13.522,.612,.529),.012)
    box("chipped",(0,10.656,10.882),(12.799,3.271,3.579))
    for y in [8.847,9.413,12.334]:
        box("brass",(0,y,12.804),(14.443,.111,.177))
    panel("milk",[(-7.717,12.391),(7.717,12.391),(.0,15.114)],11.329,3.514)
    for d in [-1,1]:
        beam("jade",(d*7.823,12.451),(0,15.164),.325,3.777,11.351)
        beam("brass",(d*7.823,12.534),(0,15.236),.132,3.959,11.351)
        for j in range(10):
            box("slate",(d*(.387+j*.734),12.153,12.814),(.282,.387,.596),.003)
    with assembly((0,10.878,12.819)):letter_wings()

def shell():
    rng=Random(3247)
    face(rng)
    box("chipped",(0,.377,-.478),(29.327,1.037,19.863),.022)
    box("tile",(0,GROUND-.159,-.452),(29.244,.318,19.645))
    for d in [-1,1]:
        with assembly((10.421*d,GROUND,9.332)):
            facade(8.211,10.734,"brick",[(-1.733,2.327,.912,4.664),(1.724,2.423,.862,4.717)],.487)
            for x in [-1.72,1.74]:
                with assembly((x,2.818,-.172)):pane(rng,2.364,3.707,"jade",.557)
                with assembly((x,7.476,.106)):
                    # Portholes are recessed into a patinated cruciform trim.
                    tube("slate",(0,0,-.119),(0,0,.045),1.257,n=24)
                    tube("glass",(0,0,.045),(0,0,.078),.919,n=32)
                    ring(.0,.0,.078,.944,.09,"teal")
                    for t in range(4):
                        a=t*pi*.25
                        x0,y0=.964*cos(a),.964*sin(a)
                        beam("brass",(-x0,-y0),(x0,y0),.043,.058,.101)
            for x in [-3.811,.0,3.696]:
                box("chalk",(x,5.091,.019),(.592,10.182,.816),.01)
                box("slate",(x,1.,.037),(.741,2.,1.077),.014)
            for y in [5.154,9.678,10.56]:
                box("slate",(0,y,.084),(8.456,.321,1.189),.008)
        with assembly((d*14.417,GROUND,-.316),yaw=d*pi*.5):
            for n in range(4):
                x=-7.374+n*4.876
                with assembly((x,0,0)):
                    facade(4.894,10.833,"brick",[(0,3.414,1.243,7.938)],.569)
                    arch(-1.724,1.724,7.662,1.471,9.111,.075,.651,"brick","milk")
                    for j in [-1,1]:
                        box("chalk",(1.84*j,4.811,.071),(.366,9.687,.959),0)
                        box("slate",(1.84*j,.546,.061),(.553,1.142,1.112))
                    for yy in [3.141,6.473]:
                        with assembly((0.,yy,-.232)):
                            pane(rng,3.337,3.231,"frame",.72)
                    box("slate",(0,1.265,.038),(4.342,.296,.999))
                    box("chipped",(0,9.817,.019),(4.918,.617,1.231))
                    if n==1:drain(-2.427,10.723,.798,"teal")
        # Stone balconies stop short of the high central sorting room.
        box("mosaic",(10.867*d,UPPER-.169,.071),(7.204,.338,11.31))
        with assembly((d*7.402,UPPER,.0),yaw=pi*.5):veranda(-5.441,4.347,0,.0,"brass",1.187)
        for z in [-4.193,.211,5.127]:
            with assembly((7.813*d,GROUND,z)):column(UPPER-GROUND,.367)
            with assembly((7.813*d,UPPER,z)):column(ROOF-UPPER,.292)
        box("slab",(10.063*d,ROOF-.136,-.31),(8.918,.272,19.741))
        box("slate",(d*14.402,ROOF+.39,.0),(.328,.817,19.692))
        box("jade",(d*14.402,ROOF+.823,.0),(.486,.157,19.806))
        for j in range(8):
            x=d*(1.217+.372*j)
            box("zinc",(x,ROOF+.1,-8.069),(.137,.183,2.624))
    box("brick",(0.,9.177,9.072),(12.393,4.057,.472))
    with assembly((0.,GROUND,-10.119),yaw=pi):
        facade(28.901,10.872,"brick",[(x,2.244,1.162 if x>0 else 6.435,9.417) for x in [-11.61,-7.653,-3.734,0,3.734,7.653,11.61]],.426)
        for x in [-9.62,-5.67,-1.91,1.917,5.657,9.649]:
            box("slate",(x,5.437,.01),(.699,10.874,.891))
    # A clear, 30-step main flight and a railed upper sorting gallery.
    with assembly((-6.491,GROUND,-7.721)):
        steps(9.978,UPPER-GROUND,2.624,30,"slate")
    box("mosaic",(-10.47,UPPER-.172,-7.745),(7.992,.344,4.718))
    box("mosaic",(8.974,UPPER-.172,-7.745),(11.008,.344,4.718))
    box("mosaic",(-1.48,UPPER-.173,-5.287),(10.096,.346,2.123))
    box("slate",(-1.514,UPPER-.173,-9.615),(10.117,.342,1.057))
    veranda(-7.256,3.614,UPPER,-4.372,"brass",1.041)
    veranda(5.847,7.369,UPPER,-4.376,"brass",1.041)
    veranda(-6.419,3.46,UPPER,-6.276,"iron",1.072)
    box("mosaic",(0.,UPPER-.152,7.286),(29.119,.304,3.485))
    veranda(-7.299,7.26,UPPER,5.65,"brass",1.155)
    for z in [-7.328,7.318]:
        for d in [-1,1]:
            with assembly((d*8.918,GROUND,z)):column(5.4,.427)
    # Octagonal transition to the round copper roof, open through three
    # storeys to the paving. No hidden slab underneath the skylight.
    box("cement",(0.,ROOF-.159,-7.637),(11.492,.318,5.112))
    box("cement",(0.,ROOF-.159,8.033),(11.492,.318,3.349))
    for d in [-1,1]:
        for s in [-1,1]:
            concrete("chalk",[(6.445*d,6.771*s+.5),(1.486*d,6.143*s+.5),(6.215*d,1.473*s+.5)],ROOF,.431)
    with assembly((0,0,.5)):copper()
    with assembly((11.115,ROOF,-5.911)):aerial(4.29)
    fall(rng,11.329,ROOF+.031,-1.314,2.591,3.221,.873,36)
    fall(rng,-11.663,GROUND,1.841,2.374,2.572,1.317,44)
    fall(rng,10.034,.014,10.218,3.153,1.793,.683,27)

def teller(rng):
    box("timber",(0,.444,0),(3.557,.896,.978),.021)
    for i in range(8):
        x=(i-3.5)*.428
        box("boards",(x,.446,.497),(.367,.669,.066),.012)
    box("slate",(0,1.001,0),(3.682,.198,1.082),.021)
    for sign in [-1,1]:
        for z in [-.313,.324]:
            box("jade",(1.691*sign,1.848,z),(.139,3.719,.157),.008)
        for i in range(8):
            x=sign*(.571+i*.145)
            tube("brass",(x,1.091,.211),(x,3.418,.211),.027,n=8)
    for y in [1.424,2.733,3.347]:
        for d in [-1,1]:
            box("brass",(1.093*d,y,.211),(1.169,.063,.071),.003)
    for j in range(7):
        box("jade",((j-3)*.143,2.656,.217),(.024,1.241,.033),0)
    box("teal",(0,3.523,0),(3.677,.321,.867))
    box("ink",(0,1.117,.104),(.639,.026,.392),.004)
    for j in range(3):
        with assembly((rng.uniform(-.147,.184),1.138+j*.004,.213),tilt=-pi/2,yaw=rng.uniform(-.281,.31)):
            page(rng.choice([13,14]),.203,.254,.003)
    for x in [-1.137,1.363]:
        tube("jade",(x,1.117,.38),(x,1.243,.38),.074,.046)
        tube("brass",(x,1.243,.38),(x,1.272,.38),.039)

def pigeonholes(rng,rows,cols):
    w=cols*.419
    box("plank",(0,1.303,-.397),(w+.178,2.62,.113))
    for j in range(cols+1):
        x=(j-cols*.5)*.419
        box("timber",(x,1.337,-.079),(.046,2.693,.583),.004)
    for i in range(rows):
        y=.451+.298*i
        box("boards",(0,y,-.101),(w+.124,.034,.612),.004)
        for j in range(cols):
            x=(j+.5-cols*.5)*.419
            box("brass",(x,y,.214),(.154,.047,.025),.003)
            if rng.random()<.409:
                h=rng.uniform(.05,.197)
                box("paper" if rng.random()>.275 else "canvas",(x,y+.5*h+.02,-.013),(.289,h,.446),.011,yaw=rng.uniform(-.169,.115))
                box("wine",(x+.03,y+.5*h+.02,-.011),(.026,h+.012,.451),.002)
    box("plank",(0,2.667,-.084),(w+.212,.121,.677),.019)
    box("timber",(0,.215,-.098),(w+.102,.436,.612))

def instruments():
    rng=Random(1784)
    # Secure bays face inwards, leaving a direct public path to the
    # switchboard on the rear wall. Paper and brass trim catch side light.
    for d in [-1,1]:
        for x in [8.565,12.251]:
            with assembly((d*x,GROUND,3.097)):teller(rng)
        with assembly((d*13.476,GROUND,-1.233),yaw=-d*pi*.5):
            pigeonholes(rng,8,12)
        with assembly((8.827*d,UPPER,-8.533),yaw=d*.051):
            pigeonholes(rng,8,9)
        with assembly((11.6*d,UPPER,.459),yaw=-d*pi*.5):
            table(.0,.0,5.23,1.363,.939,"plank")
            books(-1.904,.94,.236,["book","wine","ink"])
            anglepoise(1.823,.941,-.229)
            for j in range(12):
                with assembly((rng.uniform(-1.36,1.36),.944+j*.003,rng.uniform(-.41,.419)),tilt=-pi/2,yaw=rng.uniform(-.346,.317)):
                    page(13 if j%2 else 14,.236,.309)
        with assembly((d*12.873,GROUND,7.119),yaw=d*.125):
            trunk(.0,0,.0,"oxide")
            trunk(.376,.313,.0,"timber")
        with assembly((d*10.263,GROUND,6.926)):
            for j in range(3):
                tube("brass",((j-1)*1.429,.0,0),((j-1)*1.429,1.234,0),.043,n=10)
                tube("iron",((j-1)*1.429,.0,0),((j-1)*1.429,.085,0),.228,n=12)
                if j>0:cable(((j-2)*1.429,1.12,0),((j-1)*1.429,1.12,0),.289,.036,"wine")
        with assembly((4.835*d,GROUND,3.209)):
            box("slate",(0,.518,0),(3.33,1.066,1.108))
            box("timber",(0,.82,.56),(3.397,.249,.075))
            box("plank",(0,1.073,0),(3.391,.089,1.179))
            if d<0:
                books(-.88,1.119,.224,["ink","ink","wine","book"])
                anglepoise(1.15,1.124,.027)
                box("iron",(-.117,1.158,.025),(.249,.088,.208))
                tube("jade",(-.117,1.197,.025),(-.117,1.346,.025),.037,.054)
    # Wall of cables, ceramic sockets and patch leads behind the hand gear.
    with assembly((11.013,UPPER,6.69),yaw=pi):
        for i in range(4):
            x=(i-1.5)*1.483
            box("timber",(x,1.776,-.536),(1.482,3.566,.719))
            box("jade",(x,2.046,-.135),(1.318,2.565,.152))
            for j in range(3):
                with assembly((x+(j-1)*.398,2.921,.0)):
                    tube("brass",(0,0,-.068),(0,0,.021),.132,n=12)
                    tube("paper",(0,0,.013),(0,0,.042),.112,n=14)
                    tube("ink",(0,-.062,.053),(rng.uniform(-.062,.062),.086,.053),.008,n=6)
            for j in range(6):
                y=1.444+.202*j
                box("ink",(x,y,-.052),(1.226,.117,.107),.005)
                for k in range(10):
                    u=x+(k-4.5)*.113
                    tube("brass" if k%3 else "oxide",(u,y,-.018),(u,y,.027),.029,n=7)
            table(x,.234,1.491,.81,1.106,"plank")
            for j in range(5):
                u=x+rng.uniform(-.544,.544)
                v=x+rng.uniform(-.561,.561)
                cable((u,1.642+.21*(j%4),.038),(v,1.125,.466),.327,.012,"wine" if j%2 else "ink")
            for z in [-.547,-.283]:
                pipe([(x,3.28,z),(x,4.281,z),(x+.212,4.681,z),(x+.632,4.723,z),(x+.734,5.216,z)],.047,"frame")
    # The collector rail and its matching return line have a continuous
    # profile. Their operating ends also define the motion in old_city.gd.
    for d in [-1,1]:
        x=4.71+d*.458
        tube("zinc",(x,8.854,-4.23),(x,3.439,3.286),.067,n=12)
        for y,z in [(8.854,-4.23),(3.439,3.286)]:
            tube("jade",(x,y-.077,z),(x,11.707 if z<0 else 12.299,z),.074,n=9)
            tube("brass",(x,y-.123,z),(x,y+.157,z),.138,n=10)
        box("iron",(x,7.587,-4.552),(.172,2.071,.679))
        box("brass",(x,6.714,-4.546),(.213,.374,.794))
        tube("ink",(x,2.264,3.223),(x,3.437,3.273),.061)
        for z in [-3.712,2.817]:
            t=(z+4.23)/7.516
            tube("frame",(x,8.859-t*5.415,z),(x,12.939,z),.032,n=6)
    box("teal",(4.71,7.162,-4.53),(1.239,1.211,.644))
    box("brass",(4.71,7.548,-4.867),(.873,.573,.041))
    tube("ink",(4.71,7.452,-4.883),(4.71,7.452,-5.073),.126,n=18)
    box("brass",(4.71,2.285,3.256),(1.13,.044,.805))
    for zz in [-4.23,3.286]:
        box("iron",(4.71,12.152 if zz>0 else 11.518,zz),(1.277,.142,.284))

def hand_crank():
    ring(0,0,0,.331,.041,"jade")
    tube("iron",(0,0,-.079),(0,0,.053),.097,n=18)
    for i in range(5):
        a=tau*i/5
        beam("brass",(0,0),(.331*cos(a),.331*sin(a)),.037,.057,.0)
    tube("wine",(.331,0,.0),(.331,0,-.228),.044,n=12,bevel=.008)
    tube("brass",(.331,0,-.228),(.331,0,-.242),.052,n=12)

def basket():
    for s in [-1,1]:
        x=.457*s
        for d in [-1,1]:
            tube("brass",(x-.026,.143,.0),(x+.027,.143,.0),.097,n=14)
            tube("ink",(x-.076,.143,.0),(x+.077,.143,.0),.033,n=12)
            tube("jade",(x*.756,-1.052,d*.291),(x*.745,.146,.0),.023,n=9)
            tube("brass",(x*.745,.146,.0),(x,.144,.0),.023,n=10)
        box("frame",(x*.743,-.977,.0),(.062,.198,.752))
    box("timber",(0,-1.067,0),(.732,.1,.783))
    for d in [-1,1]:box("brass",(0,-.992,d*.365),(.753,.126,.046))

def packet():
    with assembly((0,-1.017,0),yaw=-.063):
        box("canvas",(0,.129,.0),(.532,.256,.427),.032)
        for x in [-.157,.158]:
            box("wine",(x,.13,0),(.025,.267,.441),.009)
        box("timber",(0,.133,-.049),(.549,.268,.018),.006)
        with assembly((.0,.268,.017),tilt=-pi/2):page(14,.223,.278,.004)
        box_label(15,-.004,.142,.218,.151,.142)
        tube("stripe",(.092,.271,.139),(.092,.289,.139),.037,n=12)
