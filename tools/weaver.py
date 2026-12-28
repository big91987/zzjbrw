"""A family weaving house with a tall passive cooling shaft and exterior dye yard."""

from math import cos, sin, pi, tau
from architecture import facade, steps, veranda, pipe, transom
from caravan import turned, pitcher
from cistern import lantern, lattice
from fittings import books, ring, anglepoise
from letterpress import frame, hanging, mat, sheet, page
from mesh_parts import assembly, beam, box, fabric, panel, tube
from residence import camp_bed, table
from streets import pavement

FLOOR=3.738


def bobbin(tint,h=.216):
    turned("timber",[(0,.093),(.025,.093),(.028,.021),(h,.026),(h+.004,.095),(h+.023,.093)],13)
    tube(tint,(0,.032,0),(0,h,0),.077,n=14)
    for j in range(5):
        t=.035+j*(h-.047)*.227
        tube(tint,(0,t,0),(0,t+.016,0),.08,n=12)


def loom():
    # Vertical warp, two heddles, hand shuttle, ratchet wheels and treadles.
    for s in [-1,1]:
        x=s*1.383
        box("timber",(x,1.485,0),(.164,2.917,.219),.023)
        box("timber",(x,.113,0),(.251,.114,1.737))
        for z in [-.637,.637]:
            tube("plank",(x,.145,z),(x,.918,0),.058,n=7)
        for j in range(3):
            tube("brass",(x,2.421+.146*j,-.132),(x,2.421+.146*j,.117),.035,n=7)
        tube("plank",(x,1.713,-.393),(x,1.713,.478),.051,n=8)
        for y in [.362,2.817]:
            tube("plank",(-1.55,y,0),(1.55,y,0),.125,n=15)
            tube("iron",(s*1.426,y,0),(s*1.505,y,0),.152,n=24)
    for y in [.424,2.672]:
        tube("plank",(-1.53,y,.094),(1.569,y,.094),.061,n=16)
    with assembly((1.54,2.817,0),yaw=pi*.5):
        ring(0,0,.0,.205,.039,"iron")
        for j in range(8):
            a=j*tau/8
            tube("plank",(0,0,0),(.264*cos(a),.264*sin(a),0),.027,n=7)
    for j in range(112):
        x=-1.199+.02156*j
        colour=["paper","cloth","cloth","curtain"][j%4]
        tube(colour,(x,1.452,.133),(x,1.781,.036+.081*(j%2)),.005,n=4)
        tube(colour,(x,1.781,.036+.081*(j%2)),(x,2.787,.111),.005,n=4)
    for j in range(2):
        box("timber",(0,1.777+j*.166,.133*j),(2.642,.048,.059))
        for s in [-1,1]:
            tube("curtain",(1.206*s,1.774+j*.166,.117*j),(1.206*s,2.805,.033),.009,n=6)
    for i in range(2):
        box("plank",(-.16+.343*i,.186,.604),(.194,.079,1.051),.013,tilt=-.098)
    sheet("weave",1,32,12,lambda u,v:((u-.5)*2.418,.44+1.072*v,.144+.015*sin(18*u)),.018)
    tube("quilt",(-1.211,.412,.045),(1.204,.412,.045),.149,n=20)
    box("plank",(0,1.497,.186),(2.683,.071,.142),.023)
    with assembly((.28,1.591,.203)):
        tube("jade",(-.26,0,0),(.26,0,0),.059,n=10)
        for s in [-1,1]:
            tube("timber",(.216*s,0,0),(.391*s,0,0),.074,.012,n=9)
            tube("timber",(-.296,.02,.061*s),(.291,.02,.061*s),.016,n=6)
    with assembly((.061,0,1.213),yaw=-.092):
        table(0,0,1.476,.471,.524)
        box("wine",(0,.589,0),(1.331,.122,.428),.048)


def wind_tower():
    # Four-way windcatcher with deep shadowed ports, white ceramic caps
    # and old iron tie rods bridging its split southern corner.
    box("oxide",(0,2.017,0),(2.764,4.057,2.567),.052)
    for a in range(4):
        with assembly((0,0,0),yaw=pi*.5*a):
            for j in [-1,0,1]:
                box("clay",(j*.769,4.703,1.153),(.691,3.424,.287),.022)
                box("ink",(j*.769,4.816,1.312),(.564,2.748,.062))
                for k in range(7):
                    box("timber",(j*.769,3.727+k*.334,1.377),(.537,.081,.308),tilt=-.242)
            for x in [-1.21,-.379,.379,1.21]:
                box("sand",(x,4.752,1.471),(.201,3.147,.521),.013)
                box("teal",(x,6.362,1.478),(.25,.134,.541))
            for height in [1.168,2.976,6.361]:
                box("sand",(0,height,1.361),(3.117,.19,.387))
            for x in [-.758,0,.758]:
                box("teal",(x,2.161,1.405),(.371,.371,.124),.026,roll=pi/4)
    for y in [3.067,6.584]:
        box("clay",(0,y,0),(3.361,.199,3.356))
        box("chalk",(0,y+.112,0),(3.427,.074,3.384))
    for x in [-1.346,1.346]:
        tube("clay",(x,6.436,0),(x,7.173,0),.182,.086,n=8)
        tube("timber",(-1.643,5.966,x),(1.741,5.966,x),.041,n=7)


def vat(tint):
    turned("clay",[(0,.37),(.098,.421),(.554,.571),(.731,.55),(.841,.566),(.854,.49),(.762,.462)],20)
    tube(tint,(0,.753,0),(0,.776,0),.461,n=20)
    for y,w in [(.218,.471),(.697,.569),(.806,.579)]:
        tube("iron",(0,y,0),(0,y+.038,0),w,n=20)
    tube("timber",(.131,.761,.141),(.466,1.419,.49),.036,n=10)
    def cloth(u,v):
        fold=.031*sin(u*28+2.33*v)
        return ((u-.5)*.478,.793+.091*sin(v*pi)-max(v-.52,0)*1.56+fold,.136+.489*sin(pi*v*.511)+fold)
    fabric(tint,18,12,cloth)


def workroom():
    with assembly((-2.887,.061,-1.672),yaw=-.113):loom()
    with assembly((-5.738,.056,1.463),yaw=pi/2-.131):
        table(0,0,2.821,.817,.943)
        for j,color in enumerate(["wine","quilt","jade","blue","ochre","cloth","wine","quilt"]):
            with assembly((-1.102+.306*j,.944,.134*sin(2.841*j))):bobbin(color,.232+.095*cos(j))
        with assembly((1.211,.944,.013)):anglepoise(0,0,0)
    with assembly((2.871,.056,-2.144)):
        table(0,0,3.648,.822,.907,"boards")
        for i in range(3):
            with assembly((-.861+i*.822,.909,0),yaw=.073*i):
                turned("brass",[(0,.096),(.149,.205),(.21,.247),(.241,.244),(.235,.213),(.174,.201)],14)
                tube(["stripe","ochre","jade"][i],(0,.163,0),(0,.252,0),.206,.073,n=14)
    # Skeins beside the dye vats. The beam holds them clear of the stair.
    with assembly((6.319,0,-.141),yaw=-pi*.5):
        box("plank",(-.414,2.451,0),(4.183,.339,.116))
        for i in range(12):
            x=-2.267+.336*i
            y=2.461+.093*sin(i)
            tube("timber",(x,y,-.039),(x,y,.219),.031,n=7)
            tint=["quilt","wine","ochre","clay","teal","canvas"][i%6]
            for k in [-1,1]:
                pipe([(x,y,.125),(x+.113*k,y-.197,.126),(x+.063*k,y-.739,.161),(x,y-.873,.141)],.068,tint)
            box("paper",(x,y-.446,.141),(.273,.117,.163),.026)
    for j,tint in enumerate(["wine","teal","blue"]):
        with assembly((4.064-j*1.377,.052,2.174+.111*cos(j)),yaw=.606*j):vat(tint)
    for x in [-3.343,.496,3.563]:lantern(x,3.529,.331,.93)
    lantern(-1.223,6.668,-3.126,1.067)
    with assembly((-.332,.054,2.595),yaw=pi*.5):mat(4,2.275,1.484)


def apartment():
    with assembly((.311,0,-1.022),yaw=pi*.5):mat(0,1.965,4.357)
    with assembly((-1.989,.0,.272),yaw=0):
        facade(8.712,3.041,"chalk",[(1.213,1.947,0,2.363)],.182)
        with assembly((-1.928,1.886,.017)):frame(6,.806)
        with assembly((3.124,1.749,.063)):hanging(3,1.282,1.916)
    # The bed faces the morning breeze through the wooden screen.
    with assembly((-.619,0,2.364),yaw=pi):
        camp_bed("curtain",True)
    table(-2.159,2.411,.861,.719,.57)
    books(-2.391,.572,2.391,["wine","jade"])
    with assembly((-1.989,.572,2.416)):pitcher("clay",.274)
    with assembly((4.731,0,-2.681)):
        table(0,0,2.673,1.094,.625,"timber","jade")
        with assembly((-.62,.625,-.15)):pitcher("jade",.461)
        for j in range(3):
            with assembly((.042+j*.296,.641,.007),tilt=-pi/2,roll=.122*j):page(j+4,.231,.341)
        for z in [-1,1]:
            box("cloth",(0,.13,z*.846),(2.237,.217,.494),.097)
    for k in range(4):
        with assembly((2.991+.544*k,0,2.896),yaw=.134*sin(k)):
            pitcher(["clay","teal","sand","oxide"][k],.924-.161*k)
    for x,z in [(-.488,1.821),(.664,-1.512),(3.441,1.574)]:lantern(x,3.13,z,.721)
    table(-3.322,-.418,1.643,.819,.791)
    with assembly((-3.793,.792,-.438)):anglepoise(0,0,0)
    with assembly((-3.091,.803,-.471),tilt=-pi/2,roll=-.071):page(10,.294,.396)
    with assembly((-3.192,0,-.948),yaw=-.121):
        table(0,0,.448,.429,.459)
        box("wine",(0,.486,0),(.436,.072,.426),.024)
        for x in [-.184,.184]:
            box("timber",(x,.692,-.193),(.041,.49,.043))
        box("plank",(0,.861,-.196),(.43,.139,.046))


def weaving_house():
    # The rear flight is on the outside of the workroom. A walled top
    # landing preserves the open alcove and the daylight under the shaft.
    box("tile",(0,-.08,0),(13.373,.274,8.438))
    box("mosaic",(0,FLOOR-.111,.934),(13.361,.222,6.398))
    box("boards",(-5.616,FLOOR-.111,-3.181),(2.228,.222,2.217))
    box("plaster",(0,6.893,-.01),(13.716,.26,8.813))
    for side in [-1,1]:
        with assembly((side*6.693,0,0),yaw=side*pi/2):
            facade(8.476,FLOOR,"clay",[(-.671,2.266,1.118,2.756)],.324)
            with assembly((0,FLOOR,0)):
                facade(8.476,6.946-FLOOR,"clay",[(-1.05,1.748,.841,2.643),(2.424,1.434,.923,2.503)],.324)
            for x,y,w,h in [(-.671,1.951,2.269,1.637),(-1.05,5.483,1.748,1.807),(2.424,5.436,1.434,1.596)]:
                with assembly((x,y,.01)):lattice(w,h)
            for y in [.614,3.611,6.923]:
                box("sand",(0,y,.029),(8.587,.149,.212))
        box("clay",(side*6.584,7.312,0),(.23,.631,8.461))
        box("sand",(side*6.584,7.675,0),(.341,.12,8.717))
    box("clay",(0,3.617,-4.116),(13.379,8.109,.32))
    # A stepped façade, rounded chimney, inset balconies and crossed eaves.
    with assembly((0,0,4.217)):
        facade(13.364,3.672,"clay",[(-3.048,4.794,0,3.014),(2.548,4.721,.724,2.981)],.429)
        for x in [-5.467,-.679,.164,4.909]:
            box("timber",(x,1.818,-.148),(.171,3.438,.414))
            box("sand",(x,.283,.0),(.287,.491,.531))
            for j in range(3):
                box("plank",(x,2.721+j*.156,-.021),(.25+.19*j,.174,.437))
        with assembly((0,FLOOR,0)):
            facade(13.364,3.135,"sand",[(-4.623,2.819,.654,2.631),(-.671,2.511,.697,2.63),(3.728,3.297,.501,2.51)],.419)
            transom(-.671,1.669,.0,2.506,1.987,4,"teal","pane")
            for x,w in [(-4.623,2.819),(3.728,3.297)]:
                with assembly((x,1.611,.174)):lattice(w,2.05)
                box("timber",(x,2.859,.39),(w+.436,.132,1.243),tilt=.172)
        for x in [-6.259,5.598]:
            box("oxide",(x,3.637,.043),(.583,7.716,.471),.098)
            for y in [1.214,3.621,6.68]:
                box("sand",(x,y,.142),(.617,.184,.504),.041)
        for k in range(18):
            box("timber",((k-8.5)*.715,3.451,.669),(.16,.161,2.478))
        box("plank",(0,3.567,.759),(13.613,.081,2.192))
        box("teal",(0,3.562,1.869),(13.728,.196,.111))
        tube("brass",(-5.872,3.25,1.534),(6.171,3.25,1.534),.046,n=12)
        for i,(x,w,h) in enumerate([(1.327,1.744,2.341),(3.253,1.851,2.226),(5.125,1.337,2.037)]):
            with assembly((x,3.239-h*.5,1.573)):hanging([3,2,4][i],w,h,.125)
        for x in [-5.69,.017,6.013]:
            tube("timber",(x,-.069,1.769),(x,3.421,1.769),.104,n=10)
            for side in [-1,1]:
                beam("plank",(x,2.663),(x+.693*side,3.372),.122,.159,1.757)
        box("clay",(0,7.184,0),(13.371,.649,.413))
        box("sand",(0,7.557,0),(13.673,.174,.461))
        for j in range(14):
            box("timber",((j-6.5)*.954,6.753,.376),(.182,.218,1.063))
    # Rear access is through the workshop. The landing to its west is open.
    with assembly((1.043,.056,-3.038),yaw=pi):
        steps(5.541,FLOOR-.056,1.704,21,"timber")
    with assembly((-6.114,FLOOR,-1.187),yaw=pi/2):veranda(-2.048,1.014,0,0,"timber")
    veranda(-4.461,3.084,FLOOR,-2.244,"timber")
    box("boards",(4.891,FLOOR-.111,-3.182),(3.601,.222,2.167))
    box("clay",(3.07,5.314,-3.144),(.139,3.21,1.978))
    with assembly((.0,FLOOR,0)):apartment()
    workroom()
    with assembly((-5.124,7.041,2.739)):wind_tower()
    pavement(13.263,4.216,2.49,11,"paving")
