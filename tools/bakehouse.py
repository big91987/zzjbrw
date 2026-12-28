"""An old kiln house, now a cooperative bakery and an upstairs family dwelling."""
from math import cos,pi,sin,tau
from random import Random

from architecture import (arch, cable, drain, facade, pipe, shutter, steps, transom, veranda)
from caravan import turned, pitcher
from fittings import anglepoise, books, ring
from letterpress import frame, notice, page, label, box_label
from lodging import curtain
from mesh_parts import assembly, beam, box, fabric, loft, panel, plate, tube
from residence import camp_bed,table,trunk
from roadhouse import porcelain
from streets import pavement

rng=Random(93)
DECK=4.133


def oven(active):
    # Segmental firebox with a real recess and individual radial firebricks.
    box("brick",(0,.566,-1.206),(2.872,1.055,.881),.026)
    for side in [-1,1]:
        box("hearth",(side*1.232,.555,-.414),(.426,.971,.967),.019)
    box("ink",(0,.542,-.792),(2.193,.855,.163))
    box("hearth",(0,1.096,-.786),(3.045,.269,2.233),.031)
    for side in [-1,1]:
        box("hearth",(side*1.061,1.994,-.791),(.794,1.625,1.801))
        box("iron",(side*1.297,1.418,.153),(.11,2.726,.115))
        for y in [.288,.901,1.376,2.071,2.594]:
            tube("zinc",(side*1.293,y,.197),(side*1.293,y,.238),.028,n=6)
    arch(-.668,.668,1.339,.539,2.823,-.791,1.772,"hearth","brick")
    for i in range(13):
        a,b=pi*i/13,pi*(i+.962)/13
        panel("brick" if i%3 else "oxide",[(r*cos(t),1.338+.822*r*sin(t)) for r,t in [(.671,a),(.671,b),(.925,b),(.925,a)]],.163,.161)
    box("ink",(0,1.593,-1.231),(1.781,1.044,.142))
    box("iron",(0,2.738,.129),(2.846,.138,.12))
    for y in [.117,.969]:
        box("iron",(0,y,.194),(2.737,.086,.101))
    plate("iron",[(2.826,1.489,-1.873,.211,.078),(3.624,.487,-1.246,-.381,.121)],.014)
    tube("iron",(0,3.588,-.852),(0,4.023,-.852),.321,n=18)
    for row in range(3):
        for i in range(8-row):
            x=-.867+.251*i+.124*row
            h=.246+.203*row
            z=.115+.034*sin(i*2.159+row*5.72)
            tube("timber",(x,h,-.639),(x,h,z),.135,.113,n=8)
            tube("plank",(x,h,z),(x,h,z+.012),.094,.091,n=8)
    if active:
        for i in range(20):
            x=rng.uniform(-.566,.566)
            z=rng.uniform(-1.121,-.407)
            box("redlight" if i%4 else "light",(x,1.245+rng.uniform(0,.036),z),(.164,.083,.177),.029,yaw=i,tilt=.26)
        for i in range(4):
            tube("ink",(-.443,1.363,-.551-.136*i),(.412,1.342+i*.027,-.833+.07*i),.056,n=9)
    else:
        with assembly((-.648,0,.239),yaw=-.787):
            panel("iron",[(0,1.249),(1.301,1.249)]+[(.654+.655*cos(i*pi/18),1.354+.556*sin(i*pi/18)) for i in range(19)],0,.081)
            tube("ink",(1.106,1.446,.0),(1.106,1.446,.158),.04,n=12)
            box("timber",(1.106,1.48,.169),(.068,.251,.083),.016)
    for s in [-1,1]:
        box("ink",(s*.732,1.547,.25),(.046,.425,.043))
        for h in [1.398,1.711]:
            tube("brass",(s*.732,h-.057,.246),(s*.732,h+.058,.246),.048,n=12)


def loaf(length,seed):
    sections=[]
    for i in range(16):
        k=(i/15-.5)*2
        r=.078*max(.008,(1-.999*k**4))**.39
        def crust(t):
            return (k*length*.5,
                    .051+max(-.049,sin(t)*r*.721)+.004*cos(i*.738+seed),
                    .005*sin(4*k+seed)+r*cos(t)*(.967+.045*sin(i*3.11+seed+t)))
        sections.append([crust(a*tau/14) for a in range(14)])
    loft("crust",sections,True)
    for i in range(4):
        x=length*(i-1.5)*.198
        y=.1095+.004*cos((x/length+.5)*15*.738+seed)
        loft("crumb",[[(x+.016*k+.014*cos(t*tau/6)*(.974-.768*k*k),
                        y-.012*k*k+.003*sin(t*tau/6),.046*k) for t in range(6)]
                      for k in [-1,-.573,.0,.573,1]],True)


def scale():
    box("jade",(0,.044,0),(.324,.087,.284),.021)
    for s in [-1,1]:
        tube("jade",(0,.064,s*.084),(0,.343,s*.084),.131,.053,n=16)
    tube("jade",(0,.304,-.136),(0,.304,.16),.195,n=30)
    tube("paper",(0,.304,.137),(0,.304,.166),.174,n=30)
    ring(0,.304,.166,.184,.014,"brass")
    for i in range(21):
        a=(i-10)*.247
        tube("ink",(.121*sin(a),.304+.121*cos(a),.171),(.157*sin(a),.304+.157*cos(a),.171),.006,n=6)
    tube("stripe",(0,.304,.172),(.073,.411,.172),.009,n=6)
    tube("zinc",(0,.476,0),(0,.537,0),.036,n=9)
    with assembly((0,.536,0)):
        turned("zinc",[(0,.112),(.033,.182),(.115,.257),(.114,.249),(.044,.175),(.023,.106)])


def bag(x,z,open_top):
    with assembly((x,.052,z),yaw=rng.random()*tau):
        def cross(y,r,j):
            return [(r*cos(a*tau/23)+.022*sin(a*1.716+j*.33),y+.018*sin(7*a+.8*j),r*sin(a*tau/23)) for a in range(23)]
        loft("cloth",[cross(y,r,i) for i,(y,r) in enumerate([(0,.238),(.079,.29),(.377,.311),(.61,.238),(.693,.243 if open_top else .067),(.778,.301 if open_top else .124)])],True)
        if open_top:
            tube("paper",(0,.736,0),(0,.801,0),.271,.073,n=23)
        else:
            tube("timber",(0,.677,0),(0,.709,0),.097,n=18)
        label(7,0,.148,0,.318,.314)


def ovens():
    for x in [-2.113,1.024]:
        with assembly((x,0,-2.837)):oven(x>0)
    # A stack of oak split ready for firing, paddles, cooling racks and weighing desk.
    for j in range(6):
        for i in range(8-j):
            x=-6.515+.253*i+.125*j
            y=.207+j*.194
            tube("timber",(x,y,-4.197),(x+.061*sin(j*4+i),y,-3.021+rng.uniform(-.1,.1)),.141,.119,n=8)
            tube("plank",(x,y,-3.095),(x+.058*sin(j*4+i),y,-2.887),.112,.108,n=8)
    for x in [-4.468,3.437]:
        with assembly((x,.062,-2.946),tilt=.234,roll=-.216):
            tube("plank",(0,0,0),(0,2.399,0),.031,n=11)
            box("timber",(0,2.464,0),(.367,.539,.037),.018)
    table(1.724,1.266,4.796,1.136,.979,"boards","timber")
    box("jade",(1.727,.472,1.777),(4.636,.835,.103),.031)
    for j in range(13):
        box("timber",(-.386+j*.347,.512,1.836),(.057,.714,.041))
    for j in range(3):
        x=2.02+j*.579
        box("iron",(x,1.013,1.241),(.513,.047,.811))
        for k in range(4):
            with assembly((x,1.047,1.008+.162*k),yaw=rng.uniform(-.106,.185)):
                loaf(.443,rng.random())
    with assembly((-.269,.979,1.215),yaw=-.228):scale()
    for side in [-1,1]:
        x=-5.713+side*.916
        for z in [-.961,.057]:
            box("jade",(x,1.377,z),(.061,2.679,.078))
    for j in range(5):
        y=.28+j*.536
        box("timber",(-5.713,y,-.452),(1.993,.062,1.161))
        if j in [1,2,3]:
            for i in range(6):
                with assembly((-6.346+(i%3)*.611,y+.034,-.751+.5*(i//3)),yaw=.147*sin(j+i)):
                    loaf(.511,i)
                    with assembly((0,.0,.161)):loaf(.48,i+17)
    for i in range(4):
        bag(-6.765+.711*i,1.374+.187*sin(i*3.672),i==1)
    # Next to the ovens the peeling wall carries the dispatch book and peel hooks.
    with assembly((4.314,0,-.739),yaw=-pi*.5):
        box("timber",(0,1.701,.026),(1.637,1.314,.089))
        notice(13,-.248,1.738,.081,.638,.023)
        notice(14,.404,1.916,.088,.385,-.212)
        notice(4,.388,1.403,.111,.381,.053)
        table(-.342,.329,2.862,.73,.926)
        books(.494,.93,.387,["blue","jade"])
        for i in range(4):
            tube("plank",(-.296,.981,.413+i*.036),(-.726,.981,.296+i*.068),.057,n=11)
        tube("zinc",(-1.146,.914,.366),(-1.146,1.143,.366),.093,.213)
    for k in range(3):
        x=-3.632+3.081*k
        pipe([(x,3.791,1.237),(x,3.249,1.237)],.017,"ink")
        tube("jade",(x,3.251,1.237),(x,2.936,1.237),.077,.339,n=18)
        tube("light",(x,2.936,1.237),(x,2.898,1.237),.281,n=17)


def shopfront():
    # The lower walls were bricked up over an older five-bay arcade.
    with assembly((0,0,5.05)):
        bays=[(-5.296,3.314),(-1.746,2.536),(1.817,3.286),(5.933,2.499)]
        facade(15.814,3.924,"brick",[(x,w,0 if j in [1,3] else .613,3.091) for j,(x,w) in enumerate(bays)],.439)
        for i,(x,w) in enumerate(bays):
            l,r=x-w*.5,x+w*.5
            arch(l,r,2.678,.486,3.376,-.193,.471,"brick","chalk")
            if i in [1,3]:
                with assembly((l+.051,0,0),yaw=1.816 if i==3 else 2.549):
                    box("jade",(.496,1.263,0),(.986,2.491,.095),.022)
                    transom(.497,1.731,.057,.834,1.06,2,"plaster","glass")
                    box("plank",(.495,.648,.051),(.768,.951,.048))
                    tube("brass",(.885,1.151,-.122),(.885,1.151,.124),.052,.064,n=12)
                for side in [-1,1]:
                    box("timber",(x+side*w*.5,1.338,.023),(.127,2.667,.364))
                transom(x,2.703,0,w,.341,4,"jade","pane")
            else:
                transom(x,1.684,0,w,2.137,6,"jade","pane")
                box("slate",(x,.613,.162),(w+.364,.111,.479))
                box("jade",(x,.374,.063),(w,.379,.172))
                for k in range(10):
                    box("brass",(l+.24+k*(w-.486)/9,.368,.178),(.105,.209,.034),.006)
        for x in [-7.457,-3.334,-.219,4.019,7.538]:
            box("brick",(x,1.89,.021),(.459,3.787,.42))
            for y in [.289,2.534,3.729]:
                box("chalk",(x,y,.077),(.591,.182,.469))
        for i in range(3):
            box("chalk",(0,3.749+i*.14,.114+.042*i),(15.965,.152,.289+.102*i))
        # Weathered copper bay canopy and cast-iron triangular brackets.
        for x in [-7.349,-3.319,-.158,3.968]:
            with assembly((x,0,.136),yaw=pi*.5):
                beam("iron",(-1.644,3.066),(.057,3.351),.093,.138,0)
                beam("iron",(-1.326,3.158),(-.053,2.365),.086,.086,0)
                ring(-.437,3.029,0,.203,.026,"iron")
        box("jade",(-1.627,3.252,1.014),(11.968,.078,1.962),.013,tilt=.161)
        for i in range(19):
            box("teal",(-7.581+i*.662,3.313,1.026),(.053,.115,1.945),.009,tilt=.161)
        box("brass",(-1.59,3.001,1.973),(12.015,.154,.131))
        pipe([(-7.412,3.114,2.02),(-7.771,3.112,2.019),(-7.825,2.993,.344),
              (-7.821,.191,.341),(-7.809,.123,.618)],.064,"zinc")
        # A raised relief of wheat on the two piers, with dry stems tied in a fan.
        for x in [-3.346,-.222]:
            with assembly((x,1.542,.251)):
                for j in [-1,0,1]:
                    with assembly((0,-.369,0),roll=.213*j):
                        tube("brass",(0,0,0),(0,.811,0),.011,n=7)
                        for k in range(8):
                            y=.488+.036*k
                            tube("brass",(0,y,.018),(.044*(-1)**k,y+.093,.017),.026,.004,n=8)
                box("jade",(0,-.101,0),(.243,.076,.087),.019)
    pavement(16.44,5.035,2.252,12,"paving")
    with assembly((-5.397,.048,5.911)):
        table(0,0,2.931,.917,.828,"plank")
        for k in range(4):
            box("timber",(-1.079+.723*k,.893,0),(.683,.126,.721),.018)
            for j in range(3):
                with assembly((-1.101+.728*k,.966,-.222+.219*j),yaw=.14*sin(k+j)):
                    loaf(.52,k+j*6)
    for i in range(3):
        with assembly((3.718+i*.39,.056,5.671+.151*sin(i*2.25))):
            pitcher(["clay","jade","sand"][i],.71-.116*i,.863)


def upper_storey():
    with assembly((0,DECK,5.048)):
        openings=[(-5.52,1.943,.783,2.788),(-2.861,1.53,.749,2.721),(.171,1.889,.861,2.867),(3.613,1.478,.219,2.827),(6.039,1.511,.219,2.827)]
        facade(15.811,3.47,"chalk",openings)
        for i,(x,w,b,t) in enumerate(openings):
            transom(x,(b+t)*.5,.005,w,t-b,3,"timber","pane")
            box("slate",(x,t+.128,.088),(w+.311,.178,.275))
            if i<3:
                curtain(x,t+.122,-.466,w,"cloth" if i==1 else "curtain",.146,t-b+.336)
                for side in [-1,1]:
                    shutter(x+side*(w*.5+.269),.5*(b+t),.186,.446,t-b,"jade" if i else "plank",-.117*side)
        for x in [-7.657,1.817,7.676]:
            box("brick",(x,1.711,.061),(.489,3.479,.412))
        box("cement",(4.882,-.067,.748),(5.586,.243,1.61),.031)
        veranda(2.197,7.521,.054,1.408,"iron")
        for x in [2.207,7.554]:
            with assembly((x,0,.035),yaw=-pi*.5):
                veranda(0,1.412,.056,0)
        for j in range(7):
            tube("timber",(2.284+.851*j,-.735,.066),(2.284+.851*j,-.147,1.113),.048,n=9)
        for j in range(3):
            with assembly((2.689+j*.431,.055,.851+.134*sin(j))):
                pitcher("clay" if j!=1 else "jade",.626-.101*j)
        cable((2.219,2.157,1.38),(7.499,2.36,1.366),.174,.013)
        for i in [0,1,2]:
            x=4.389+i*1.113
            def towel(u,v):
                return (x+u*.916,2.047+.061*i-v*(1.149+.23*i)+.028*sin(5*u),
                        1.392+.047*sin(28*u+1.256*v)+.133*v)
            fabric(["cloth","quilt","paper"][i],19,7,towel)
    # Jagged stepped gable on the original brick wing and an improvised
    # single pitch over a later addition. A chimney passes through each floor.
    with assembly((-2.921,7.528,0)):
        for z in [-4.866,4.883]:
            panel("brick",[(-5.007,0),(5.006,0),(0,3.251)],z,.396)
            for j in range(9):
                h=3.626-.683*abs(j-4)
                x=(j-4)*1.102
                box("brick",(x,h*.5,z), (1.103,h,.519))
                box("chalk",(x,h,z),(1.181,.146,.714))
        ring(0,1.642,5.217,.857,.093,"chalk")
        tube("glass",(0,1.642,5.109),(0,1.642,5.147),.837,n=36)
        for j in range(4):
            a=pi*j/4
            dx=.771*cos(a)
            dy=.771*sin(a)
            tube("brass",(-dx,1.642-dy,5.191),(dx,1.642+dy,5.191),.026,n=9)
        tube("brass",(0,1.642,5.172),(0,1.642,5.22),.222,n=24)
        for side in [-1,1]:
            box("roof",(side*2.536,1.477,0),(6.116,.134,9.848),.019,roll=-.56*side)
            for j in range(6):
                box("oxide",(side*2.534,1.542,-4.552+1.836*j),(6.129,.192,.104),.006,roll=-.56*side)
        box("zinc",(0,3.101,0),(.301,.201,9.936))
    box("roof",(4.994,7.922,0),(6.619,.138,10.86),.02,roll=-.134)
    for z in [-4.919,4.889]:
        panel("chalk",[(1.789,7.369),(7.881,7.369),(7.881,7.571),(1.789,8.271)],z,.306)
    for x,top in [(-2.113,11.938),(1.024,10.659)]:
        box("brick",(x,(top+3.747)/2,-3.689),(1.342,top-3.747,1.272))
        for y in [top-.532,top-.211,top]:
            box("chalk",(x,y,-3.689),(1.609,.182,1.449))
        tube("oxide",(x,top,-3.689),(x,top+.858,-3.689),.447,.334,n=21)
        tube("iron",(x,top+.862,-3.689),(x,top+1.01,-3.689),.371,n=21)
        tube("ink",(x,top+1.012,-3.689),(x,top+1.019,-3.689),.299,n=21)
        for y in [4.775,6.881,8.773]:
            box("iron",(x,y,-3.689),(1.414,.086,1.319))
    for x in [-7.97,7.992]:
        pipe([(x,7.389,5.168),(x,7.433,-5.172)],.097,"zinc")
        drain(x,7.611,-5.066)


def living_quarters():
    # Partition the sleeping bay from the kitchen. The west wall still has
    # the original coal chute and the old exposed brick flue.
    with assembly((-3.144,0,.0),yaw=-pi/2):
        facade(9.522,3.333,"plaster",[(-.121,1.945,0,2.519)],.184)
        with assembly((-2.479,1.775,.016)):frame(9,.719)
    with assembly((-5.664,.0,-3.164)):
        camp_bed("wine",True)
    trunk(-5.363,0,-1.421,"teal")
    with assembly((-6.023,0,2.931),yaw=pi):
        camp_bed("quilt")
    with assembly((-6.112,1.463,4.723),yaw=pi):
        notice(10,-2.316,.298,.052,.464,.043)
    table(-4.137,2.638,1.298,.843,.773)
    with assembly((-4.43,.773,2.796),yaw=-.361):anglepoise(0,0,0)
    books(-3.914,.773,2.592,["blue","ink","wine"])
    # An unfinished wooden rail set runs from the foot of the bed to the desk.
    box("curtain",(-5.46,.016,.636),(2.793,.029,1.578))
    for z in [-.058,1.33]:
        box("quilt",(-5.46,.036,z),(2.674,.013,.059),.003)
    for j in range(13):
        box("timber",(-6.552+j*.142,.056,.644),(.062,.037,.184),.006)
    for z in [.58,.71]:
        box("plank",(-5.698,.081,z),(1.843,.031,.022),.003)
    for j,tint in enumerate(["jade","oxide","blue"]):
        x=-5.321-.321*j
        box(tint,(x,.19,.642),(.284,.151,.126),.016)
        for z in [.579,.709]:
            for dx in [-.092,.092]:
                tube("ink",(x+dx,.144,z-.017),(x+dx,.144,z+.014),.056,n=11)
        if j==0:
            tube("ink",(x+.075,.21,.643),(x+.075,.37,.643),.032,.046,n=9)
            box("timber",(x-.084,.282,.641),(.139,.113,.154),.008)
    table(-4.144,-3.42,.81,.719,.672)
    with assembly((-4.087,.672,-3.422)):pitcher("milk",.323)
    with assembly((-5.549,1.611,-4.724)):frame(5,.967)
    # Kitchen at the base of the two flues.
    box("teal",(-1.46,.462,-2.523),(2.928,.902,.884),.034)
    box("boards",(-1.46,.956,-2.521),(3.008,.096,.939))
    for j in range(4):
        x=-2.526+.701*j
        box("jade",(x,.52,-2.077),(.661,.714,.048))
        box("brass",(x,.72,-2.014),(.247,.047,.096),.012)
    box("timber",(-1.571,2.068,-2.811),(2.631,.059,.401))
    for x in [-.636,-2.54]:
        box("iron",(x,1.832,-2.894),(.066,.478,.104))
        tube("ink",(x,1.72,-2.922),(x,2.017,-2.646),.022,n=9)
    for i in range(6):
        x=-2.519+i*.267
        h=.309-.016*(i%3)
        tube("frame",(x,2.102,-2.771),(x,2.102+h,-2.771),.106,n=20)
        label([3,6,7,8,9,10][i],x,2.116,-2.771,.11,h-.027)
        tube("zinc",(x,2.10+h,-2.771),(x,2.144+h,-2.771),.113,n=18)
    with assembly((1.044,1.831,-3.036)):frame(11,.519)
    table(.384,1.364,2.233,1.342,.794,"boards","jade")
    def cloth(u,v):
        x=(u-.5)*2.929
        edge=max(0,abs(x)-1.052)
        return (min(1.123,max(-1.123,x))+.025*sin(v*31)*edge*3,
                .818-edge*.968+.003*sin(19*u+v*41),1.316+(v-.5)*1.169)
    fabric("cloth",39,16,cloth)
    for i in range(3):
        x=-.312+.628*i
        tube("milk",(x,.821,.988),(x,.863,.988),.129,.162,n=20)
        tube("brass",(x,.863,.988),(x,.865,.988),.144,n=18)
        porcelain(x+.183,.822,1.283)
        with assembly((x,.873,.981),yaw=.123+sin(.83*i)):loaf(.252,.582+i)
    with assembly((1.121,.815,1.688)):pitcher("jade",.412)
    with assembly((-1.168,.508,4.462)):
        box("boards",(0,.071,0),(2.723,1.096,.488),.037)
        for j in range(8):
            x=-.937+(j%4)*.626
            y=.333-(j//4)*.492
            box("timber",(x,y,-.242),(.581,.412,.047))
            tube("brass",(x,y,-.303),(x,y,-.251),.044)
    with assembly((-1.71,1.378,4.364),yaw=pi+.174):
        frame(9,.36)
        books(.72,-.243,.072,["wine","jade"])
    for x,z in [(.694,1.26),(-5.166,.0)]:
        tube("iron",(x,2.493,z),(x,3.292,z),.017,n=8)
        tube("jade",(x,2.486,z),(x,2.192,z),.057,.251,n=21)
        tube("light",(x,2.193,z),(x,2.126,z),.221,.184,n=20)


def house():
    box("paving",(0,-.139,0),(15.764,.386,10.078))
    with assembly((0,0,-5.051),yaw=pi):
        facade(15.828,7.561,"brick",[(5.568,2.171,1.381,2.968),(-4.211,1.737,4.969,6.885)],.366)
        transom(5.568,2.172,0,2.171,1.584,4,"jade","pane")
        transom(-4.211,5.933,0,1.737,1.913,3,"jade","pane")
        for j in range(6):
            box("slate",(-7.624+j*3.053,3.736,.112),(.427,7.582,.249))
        drain(-5.911,7.411,.099)
    for side in [-1,1]:
        with assembly((7.901*side,0,0),yaw=side*pi/2):
            facade(9.944,7.584,"brick",[(-2.733,1.813,4.965,6.771),(1.653,1.623,4.865,6.812)],.341)
            transom(-2.733,5.864,.023,1.813,1.816,3,"timber","pane")
            transom(1.653,5.846,.022,1.626,1.959,3,"timber","pane")
            box("slate",(0,.211,.08),(9.849,.615,.217))
            box("chalk",(0,3.966,.05),(9.941,.251,.183))
            for z in [-4.3,-.718,4.271]:
                with assembly((z,0,.16)):
                    box("brick",(0,3.817,.021),(.446,7.571,.276))
                    box("chalk",(0,1.1,.049),(.511,.172,.331))
    box("boards",(-1.364,DECK-.144,0),(13.03,.288,9.977))
    for z,d in [(-3.849,2.289),(4.001,1.926)]:
        box("boards",(6.473,DECK-.144,z),(2.672,.288,d))
    box("plaster",(0,7.478,0),(15.756,.173,9.949))
    box("chalk",(4.471,1.944,0),(.273,4.085,9.888))
    with assembly((6.327,.055,3.221),yaw=pi/2):
        steps(5.918,DECK-.055,2.241,22,"timber")
    with assembly((5.131,DECK,0),yaw=pi*.5):
        veranda(-3.062,2.694,0,0)
    veranda(5.117,7.616,DECK,3.089)
    for x in [-6.711,-3.236,1.023,4.019]:
        box("timber",(x,3.801,0),(.181,.226,9.913))
    shopfront()
    upper_storey()
    with assembly((0,DECK,0)):
        living_quarters()
    ovens()
