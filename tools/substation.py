"""Generator switch house, outdoor transformer banks and the last bus stop."""

from math import cos, pi, sin

from architecture import cable, facade, ladder, pipe, transom
from fittings import pressure_gauge
from mesh_parts import assembly, beam, box, panel, tube
from residence import rubble


def bushing(x,y,z,count=7):
    tube("milk",(x,y,z),(x,y+.125*count+.042,z),.077,n=10)
    for k in range(count):
        v=y+.125*k
        tube("ink" if k==0 else "wine",(x,v,z),(x,v+.085,z),.161,.083,n=10)
    tube("brass",(x,y+.125*count,z),(x,y+.125*count+.152,z),.061,n=8)


def transformer(x,z,side):
    with assembly((x,0,z)):
        box("cement",(0,.166,0),(5.283,.637,5.885))
        for s in [-1,1]:
            box("iron",(s*1.135,.594,0),(.246,.236,5.84))
            for u in [-1,1]:
                tube("ink",(s*1.062,.83,1.237*u),(s*1.203,.83,1.237*u),.341,n=13)
            for y in [1.067,3.817]:
                tube("marine",(s*1.66,y,-1.438),(s*1.66,y,1.441),.119,n=10)
            for j in range(18):
                box("teal",(s*1.782,2.447,-1.398+j*.163),(.767,2.811,.072),.023)
        box("jade",(0,2.49,0),(3.286,3.319,3.582),.083)
        for y in [.911,3.962,4.169]:
            box("marine",(0,y,0),(3.489,.137,3.811))
            for j in range(11):
                tube("iron",(j*.315-1.581,y-.103,1.852),(j*.315-1.581,y+.097,1.852),.033,n=6)
        tube("marine",(-1.352,4.941,-1.188),(1.351,4.941,-1.188),.496,n=19,bevel=.039)
        for s in [-1,1]:
            box("iron",(s*.983,4.489,-1.186),(.109,.748,.334))
            tube("frame",(s*.833,4.941,-1.188),(s*.882,4.941,-1.188),.512,n=18)
        pipe([(1.31,4.904,-1.16),(1.731,4.904,-1.16),(1.732,4.409,-1.151),(1.306,4.162,-1.147)],.079,"brass")
        for j in range(3):
            a=(j-1)*1.174
            bushing(a,4.233,.749)
            bushing(a,4.228,-.162,4)
            if side==1 or j!=0:
                cable((a,5.237,.749),(a,9.876,-2.563),.643,.036,"rubber")
            else:
                cable((a,5.237,.749),(-2.369,.013,2.193),1.328,.032)
            cable((a,4.835,-.162),(a-side*3.681,5.122,.083),1.181,.031)
        box("milk",(0,2.029,1.926),(1.166,1.733,.463))
        for j in range(7):box("frame",(0,1.413+j*.08,2.151),(.749,.034,.063))
        pressure_gauge(.033,2.338,2.161,.182,-.547)
        pipe([(.614,1.671,2.024),(1.451,1.666,2.025),(1.461,.439,2.024)],.053,"zinc")


def gantry():
    for x in [-10.483,-5.217,5.217,10.483]:
        for s in [-1,1]:
            a=x+s*.388
            box("chipped",(a,.468,-4.588),(.511,1.12,.762))
            box("iron",(a,5.046,-4.587),(.164,9.683,.227))
        for j in range(7):
            y=.807+1.278*j
            beam("rust",(x-.38,y),(x+.38,y+1.27),.079,.085,-4.46)
            beam("iron",(x+.38,y),(x-.38,y+1.27),.084,.085,-4.71)
            box("iron",(x,y,-4.583),(.946,.085,.37))
    for y in [8.834,9.794]:
        box("frame",(0,y,-4.566),(23.34,.113,.668))
    for j in range(24):
        x=(j-12)*.963
        beam("frame",(x,8.856 if j%2 else 9.79),(x+.963,9.79 if j%2 else 8.856),.107,.091,-4.31)
    for s in [-1,1]:
        for j in range(3):
            x=s*7.852+(j-1)*1.174
            bushing(x,9.842,-4.566,5)
            cable((x,10.559,-4.566),(x-1.62,13.284,-10.13),.669,.025)
        transformer(s*7.852,-2.01,s)


def blade():
    # One shared local pivot for all three moving blades and the grip.
    tube("iron",(-.501,0,0),(.501,0,0),.052,n=13)
    for j in [-1,0,1]:
        box("brass",(j*.396,.251,0),(.093,.524,.049),.006)
        box("hazard",(j*.396,.471,.021),(.114,.114,.122))
        tube("zinc",(j*.396,.471,0),(j*.396,.471,.235),.038,n=11)
    tube("stripe",(-.509,.471,.227),(.509,.471,.227),.063,n=16,bevel=.013)
    for s in [-1,1]:
        tube("ink",(.217*s,.471,.227),(.482*s,.471,.227),.072,n=13)


def switchboard():
    for i in range(3):
        with assembly((.002+(i-1)*1.967,0,-.447)):
            box("frame",(0,1.354,0),(1.926,2.706,.851))
            box("teal" if i==1 else "jade",(0,1.332,.438),(1.867,2.491,.093))
            box("ink",(0,2.164,.494),(1.632,.535,.043))
            for j in range(3):
                x=(j-1)*.516
                pressure_gauge(x,2.167,.506,.169,sin(2*(i+1)-.841*j)*1.531)
                box("filament",(x,1.794,.492),(.167,.073,.027))
                if i==1:continue
                tube("ink",(x,1.428,.489),(x,1.428,.583),.113,n=8)
                box("rubber",(x,1.421,.613),(.248,.065,.148),roll=.372*(j-i))
                for k in range(3):
                    box("iron",(x,.823-k*.166,.524),(.427,.095,.066))
                    for b in [-1,1]:
                        tube("stripe" if (j+k)%3==0 else "milk",(x+b*.133,.823-k*.166,.552),(x+b*.133,.823-k*.166,.583),.036,n=10)
            for j in range(4):box("ink",(0,.171+.059*j,.491),(1.144,.029,.037))
            box("marine",(0,2.637,.472),(2.023,.091,.179))
            for u in [-.63,.63]:
                pipe([(u,2.589,0),(u,2.927,0),(u*1.31,3.221,-.013),(u*1.318,3.886,-.017)],.074,"rubber")
                pipe([(u,.881,-.419),(u,1.094,-.874),(u,1.162,-1.116),(u,.084,-1.152)],.047,"teal")
    box("milk",(0,1.135,.067),(1.341,1.181,.076),.016)
    for x in [-.396,0,.396]:
        for y in [1.143,1.542]:
            tube("iron",(x,y,.074),(x,y,.209),.09,n=12)
            for s in [-1,1]:box("brass",(x+s*.067,y,.235),(.035,.157,.147))
        tube("frame",(x,1.598,.124),(x,1.662,.124),.041,n=9)
    for x in [-2.817,2.817]:
        box("hazard",(x,1.813,.057),(.079,1.284,.082))


def switch_house():
    gantry()
    # Walk through the broken sliding doors on the east. Porcelain breakers are
    # fed from the transformer yard behind the generator hall.
    box("tile",(0,-.117,0),(8.791,.461,9.846))
    with assembly((0,.116,0)):
        for s in [-1,1]:
            with assembly((s*4.251,0,0),yaw=s*.5*pi):
                slots=[(-2.283,3.18,1.314,4.352),(2.257,2.76,1.288,4.318)]
                facade(9.693,5.349,"brick",slots)
                for x,w,y,h in slots:
                    transom(x,(y+h)/2,.029,w,h-y,4,"teal","pane" if x*s>0 else None)
                for z in [-4.593,0.,4.59]:
                    box("cement",(z,2.787,.028),(.433,5.613,.356))
            for u in [-1,1]:
                box("cement",(s*4.031,5.31,.172*u+u*4.575),(.412,.513,.537))
        with assembly((0,0,-4.83),yaw=pi):
            facade(8.64,5.398,"brick",[(0,5.56,1.338,3.957)])
            transom(0,2.647,.035,5.637,2.703,8,"teal",None)
            for j in range(3):
                box("timber",(0,1.874+j*.831,.161),(5.922,.28,.121),roll=.127*cos(j*7.83))
        with assembly((0,0,4.841)):
            facade(8.566,5.349,"chipped",[(0,4.813,0,4.412)])
            box("iron",(0,4.339,.143),(8.814,.216,.24))
            transom(0,3.771,.038,4.879,1.123,7,"frame","pane")
            for s in [-1,1]:
                with assembly((s*(2.893 if s>0 else 2.607),0,.213)):
                    box("marine",(0,1.588,0),(2.28,3.261,.152))
                    for j in [-1,1]:
                        box("frame",(j*1.071,1.596,.089),(.077,3.186,.071))
                        box("iron",(j*1.052,1.552,-.133),(.063,3.189,.157))
                    box("iron",(0,1.841,.079),(2.148,.104,.092))
                    pipe([(-s*.839,1.113,.091),(-s*.84,1.114,.224),(-s*.837,1.641,.223),(-s*.839,1.636,.082)],.033,"rust")
                    for j in range(4):
                        box("ink",(0,.319+j*.104,.082),(1.486,.053,.099))
                box("hazard",(s*2.583,.997,.115),(.192,2.027,.28))
                for j in range(5):
                    box("ink",(s*2.583,.213+j*.381,.264),(.202,.187,.025),roll=s*.371)
            box("marine",(0,4.781,.517),(8.831,.148,1.277),tilt=.106)
            for x in [-1.351,1.351]:
                box("ink",(x,3.104,.058),(1.351,.111,.179))
                box("filament",(x,3.046,.074),(1.316,.035,.158))
        switchboard()
        for z in [-4.537,.01,4.529]:
            box("iron",(0,5.112,z),(8.741,.198,.216))
            for s in [-1,1]:
                beam("frame",(0,6.746),(4.519*s,5.284),.223,.211,z)
                beam("iron",(.051*s,5.129),(2.079*s,5.968),.098,.142,z)
                box("iron",(2.121*s,5.539,z),(.121,.841,.122))
            if z:
                panel("plaster",[(-4.22,5.233),(0,6.636),(4.22,5.233)],z,.269)
        for s in [-1,1]:
            box("chipped",(s*2.351,6.089,0),(4.999,.268,10.441),roll=-s*.312)
            for i in range(7):
                box("marine",(s*2.37,6.249,-4.86+i*1.627),(5.077,.083,.071),roll=-s*.312)
        for z in [-2.331,2.314]:
            for s in [-1,1]:tube("ink",(.866*s,4.061,z),(.866*s,6.357,z),.016,n=7)
            box("iron",(0,4.021,z),(2.171,.167,.534))
            box("filament",(0,3.931,z),(2.069,.057,.374))
        for s in [-1,1]:
            x=s*3.446
            pipe([(x,.0,3.441),(x,.382,3.453),(x,.396,-3.672),(x,.163,-4.091),(x,.017,-4.099)],.116,"teal")
            for j in range(5):
                z=3.137-j*1.497
                tube("iron",(x,.397,z),(x,.397,z+.093),.158,n=12)
                tube("rust",(x,.127,z),(x,.315,z),.072)
            box("brass",(s*1.421,.011,2.498),(.08,.014,3.648))
        for j in range(7):
            box("rubber",(.111,.016,1.262+.169*j),(2.426,.039,.163),.01)
    rubble(-7.314,.0,3.245,2.441,36)
    with assembly((-4.657,.074,3.367),yaw=-.5*pi):ladder(5.376)
    # The source and take-off continue to the hall and pylons in transmission.py.
    for s in [-1,1]:
        tube("cement",(s*7.852,-.864,-10.13),(s*7.852,13.039,-10.13),.267,.127,n=10)
        box("frame",(s*7.852-1.614,12.664,-10.13),(4.538,.196,.173))
        for j in range(3):
            x=s*7.852-1.618+(j-1)*1.174
            bushing(x,12.759,-10.13,3)


def bus_stop():
    # Workers queued under this cantilevered concrete shelter at the end of the north road.
    box("slab",(0,-.063,0),(8.281,.386,3.51))
    for x in [-3.177,3.177]:
        box("cement",(x,1.757,-1.013),(.466,3.442,.419))
        with assembly((x,0,0),yaw=-pi*.5):
            panel("cement",[(-1.252,2.31),(-.775,2.365),(1.892,3.268),(1.917,3.468),(-1.531,3.496)],0,.272)
    box("marine",(0,3.577,.157),(8.576,.216,3.667))
    box("cement",(0,3.711,.143),(8.566,.103,3.69))
    box("brick",(0,1.365,-1.026),(6.152,2.544,.21))
    for i in [-1,1]:
        box("teal",(i*1.721,2.714,-.801),(2.714,.148,.081))
    for x in [-2.362,-1.194,0.,1.197,2.395]:
        for y,z,w,d in [(.549,-.129,.148,.654),(.922,-.637,.571,.127)]:
            box("teal",(x,y,z),(1.013,w,d),.066)
        box("iron",(x,.352,-.259),(.156,.385,.175))
        box("iron",(x,.579,-.537),(.141,.953,.143))
    for i in range(5):
        box("paper",(2.151-.206*i,1.988-.082*i,-.911+.006*i),(.41,.519,.011),0,roll=.171*sin(i*32))
    tube("iron",(-4.331,-.264,1.021),(-4.331,3.157,1.021),.063,n=9)
    tube("frame",(-4.331,2.951,.956),(-4.331,2.951,1.087),.463,n=19)
    tube("teal",(-4.331,2.951,1.087),(-4.331,2.951,1.103),.419,n=19)
    box("milk",(-4.331,2.954,1.107),(.587,.344,.021),.021)
    for j in range(3):box("ink",(-4.511+j*.187,3.012,1.121),(.133,.133,.012),.005)
    for x in [-4.15,-4.517]:tube("ink",(x,2.766,1.112),(x,2.766,1.132),.063,n=11)


def verge():
    # Everything is laid out in world XZ around the old ring road. The two
    # gaps in the low retaining wall are pedestrian approaches, not decals.
    from random import Random
    rng=Random(1652)

    def curb(a,b,z):
        count=max(1,round((b-a)/1.361))
        step=(b-a)/count
        for i in range(count):
            x=a+(i+.5)*step
            if rng.random()<.137:
                rubble(x,.021,z,.396,8)
                continue
            box("chipped",(x,.045,z+(.028 if i%3==1 else .0)),(step-.026,.169,.257),.016,roll=rng.uniform(-.014,.018))
            if rng.random()<.63:
                box("hazard" if i%2 else "milk",(x,.07,z),(step-.051,.121,.261),.008)
    curb(-34.361,-20.453,-180.351)
    curb(-14.52,-8.648,-180.351)
    curb(-35.73,-29.672,-171.961)
    curb(-15.42,-7.311,-171.961)
    # Cast drain covers between the curb stones.
    for x in [-33.441,-21.567,-10.643]:
        box("ink",(x,.014,-180.011),(1.013,.034,.492))
        for j in range(12):
            box("iron",(x-.458+.0833*j,.043,-180.011),(.036,.029,.481),.002)
    for x,z in [(-46.171,-179.78),(-30.89,-177.36),(-9.473,-166.213)]:
        tube("ink",(x,-.037,z),(x,.021,z),.63,n=24)
        tube("iron",(x,.021,z),(x,.042,z),.537,n=24)
        for i in range(7):
            box("ink",(x-.354+i*.118,.051,z),(.067,.025,.904-.147*abs(i-3)),.006)
    # The old play yard shares the shelter's island. One of the two swings
    # has snapped a chain, its board lying against a leg.
    with assembly((-31.209,0,-167.322),yaw=.203):
        for side in [-1,1]:
            for t in [-1,1]:
                tube("teal",(side*2.129,-.162,1.276*t),(side*2.129,3.145,0),.076,n=10)
                tube("cement",(side*2.129,-.129,1.242*t),(side*2.129,.187,1.242*t),.162,n=10)
            tube("frame",(side*2.129,1.538,-.664),(side*2.129,1.538,.664),.049,n=8)
        tube("teal",(-2.421,3.142,0),(2.412,3.142,0),.102,n=14)
        for i in [-1.436,-.514,.514,1.436]:
            tube("iron",(i-.056,3.142,0),(i+.056,3.142,0),.141,n=11)
            if i>1.:continue
            top=(i,3.132,0)
            low=(i,.584 if i<0 else .484,.01 if i<0 else -.033)
            tube("ink",top,low,.021,n=7)
            for j in range(21):
                box("zinc",(i,3.011-.112*j,0),(.03,.051,.061),.006,yaw=j*.5*pi)
        box("timber",(-.978,.594,0),(1.116,.128,.451))
        box("frame",(.976,.334,-.048),(1.073,.093,.417),roll=-.351)
        for z in [-1.821,1.821]:
            box("chipped",(0,.114,z),(5.534,.342,.262),.021)
    # A derelict roundabout. The triangular pull bars follow the circular rim.
    with assembly((-13.882,0,-165.921),tilt=.058,roll=-.081):
        tube("iron",(0,-.31,0),(0,.376,0),.443,n=17)
        tube("teal",(0,.231,0),(0,.328,0),1.751,n=31)
        tube("rust",(0,.346,0),(0,1.168,0),.091,n=13)
        tube("hazard",(0,1.155,0),(0,1.216,0),.134,n=13)
        for j in range(5):
            with assembly((0,0,0),yaw=j*2*pi/5):
                pipe([(0,1.09,0),(1.415,1.083,.041),(1.651,.908,.024),(1.651,.298,.029)],.043,"hazard")
                box("timber",(1.031,.581,-.483),(.571,.107,.569),.043,yaw=.543)
                tube("teal",(1.041,.312,-.481),(1.039,.578,-.481),.066)
    # Torn side wall and the steel yard fence.
    for a,b,z in [(-62.418,-46.771,-189.83),(-62.1,-48.299,-165.514),(-35.718,-30.834,-157.11),(-20.895,-8.161,-157.11)]:
        span=b-a
        count=round(span/2.43)
        for j in range(count):
            x=a+j*span/count
            x1=x+span/count
            if not j%2:box("cement",(x,.734,z),(.381,1.616,.413))
            box("brick",((x+x1)*.5,.28,z),(x1-x,.772,.29))
            box("chipped",((x+x1)*.5,.674,z),(x1-x,.106,.419))
            if j==2:
                rubble(x+.91,.015,z-.373,.85,12)
                continue
            if j==3:
                box("frame",((x+x1)*.5,1.047,z),(x1-x,.064,.07),roll=.29)
                continue
            for y in [.751,1.413]:
                box("iron",((x+x1)*.5,y,z),(x1-x,.054,.076))
            for i in range(11):
                box("marine",(x+(x1-x)*i/11,1.159,z),(.036,.823,.048),0,roll=.069*sin(i+j))
    for x,z,n in [(-49.392,-170.457,19),(-33.113,-159.201,28),(-15.32,-180.666,21),(-6.801,-170.533,47),(-48.321,-183.421,33),(-32.263,-185.991,25),(-29.416,-160.483,21)]:
        rubble(x,.007,z,rng.uniform(.994,1.934),n)
