"""A roadside filling station pressed back into service as a canteen."""
from math import sin, cos, pi, tau
from random import Random

from architecture import (aerial, cable, drain, facade, iron_door, ladder, pipe,
                          shutter, transom)
from letterpress import frame, label, page
from mesh_parts import assembly, beam, box, loft, plate, tube

rng=Random(3367)


def porcelain(x,y,z):
    with assembly((x,y,z),yaw=rng.uniform(-1.3,1.4)):
        tube("milk",(0,0,0),(0,.104,0),.046,.049,n=14,bevel=.004)
        tube("jade",(0,.103,0),(0,.108,0),.05,n=14)
        tube("timber",(0,.108,0),(0,.109,0),.044,n=14)
        pipe([(.043,.079,0),(.074,.079,0),(.088,.063,0),(.083,.034,0),(.041,.018,0)],.008,"milk")


def seat(x,z,yaw):
    with assembly((x,.149,z),yaw):
        box("marine",(0,.133,0),(.524,.265,1.196),.048)
        box("wine",(0,.321,0),(.55,.215,1.232),.064)
        box("wine",(-.242,.581,0),(.143,.953,1.229),.068,roll=.094)
        for i in range(7):
            box("stripe",(-.165,.704,.167*(i-3)),(.091,.567,.165),.043,roll=.094)
        tube("milk",(-.309,1.036,-.59),(-.309,1.036,.59),.019,n=12)


def seating():
    for x in [-6.43,-4.048,4.272]:
        seat(x-.827,2.385,0)
        seat(x+.827,2.385,pi)
        tube("zinc",(x,.085,2.381),(x,.893,2.381),.076)
        box("iron",(x,.189,2.389),(.554,.074,.613))
        box("teal",(x,.893,2.387),(.729,.126,1.139),.033)
        box("paper",(x,.956,2.387),(.702,.029,1.126),.013)
        porcelain(x-.127,.971,2.079)
        if x>0:
            porcelain(x+.131,.971,2.553)
        box("jade",(x,1.065,2.855),(.239,.188,.118),.019)
        box("milk",(x,1.172,2.855),(.209,.087,.049),.007,roll=.051)
        for dx in [-.227,.227]:
            tube("oxide" if dx>0 else "ochre",(x+dx,.978,2.843),(x+dx,1.161,2.843),.042,n=10)
            tube("ink",(x+dx,1.16,2.843),(x+dx,1.206,2.843),.02,n=10)


def kitchen():
    box("jade",(0,.668,-.647),(8.623,1.047,.715),.036)
    box("boards",(0,1.192,-.644),(8.794,.142,.938),.039)
    for y in [.247,.34,1.062]:
        box("zinc",(0,y,-.266),(8.631,.042,.108))
    for x in [-3.625,-2.567,-1.494,1.482,2.536,3.611]:
        tube("zinc",(x,.134,.259),(x,.815,.259),.054,n=12)
        tube("frame",(x,.141,.259),(x,.219,.259),.236,.104,n=14)
        tube("wine",(x,.733,.259),(x,.87,.259),.242,n=24,bevel=.029)
        with assembly((x,.422,.258),tilt=pi*.5):
            for k in range(12):
                a,b=k*pi/6,(k+1)*pi/6
                beam("zinc",(.162*cos(a),.162*sin(a)),(.162*cos(b),.162*sin(b)),.023,.024,0)
    # Meal tins, cups, stacked bowls, cooker, extraction hood and flue.
    for i in range(6):
        x=-2.24+.706*i
        with assembly((x,2.813,-.53)):
            tube("iron",(0,.185,0),(0,.974,0),.016,n=8)
            tube("jade",(0,0,0),(0,.211,0),.218,.058,n=20)
            tube("light",(0,-.02,0),(0,.005,0),.156,n=16)
    for x in [-2.087,2.527]:
        porcelain(x,1.263,-.459)
        tube("milk",(x+.33,1.263,-.511),(x+.33,1.341,-.511),.103,.153,n=20)
        tube("rust",(x+.33,1.341,-.511),(x+.33,1.344,-.511),.128,n=20)
    for j in range(5):
        tube("quilt" if j%2 else "paper",(3.682,1.257+j*.073,-.64),(3.682,1.344+j*.073,-.64),.125,.195,n=20)
    box("iron",(3.56,.578,-2.699),(2.816,.972,.883),.054)
    box("zinc",(3.56,1.124,-2.683),(2.946,.13,.933),.027)
    for dx in [2.621,3.609,4.581]:
        tube("frame",(dx,1.166,-2.639),(dx,1.26,-2.639),.316,n=19)
        tube("iron",(dx,1.252,-2.639),(dx,1.736,-2.639),.266,.352,n=23,bevel=.027)
        tube("rust",(dx,1.733,-2.639),(dx,1.747,-2.639),.316,n=23)
        for s in [-1,1]:
            box("iron",(dx+s*.38,1.575,-2.639),(.172,.065,.136))
    with assembly((3.62,0,-2.717)):
        plate("zinc",[(2.479,1.674,-.629,.613,.143),(2.786,1.677,-.635,.618,.146),(3.719,.476,-.425,.45,.062)],.019)
    # A salvaged set of travel prints and a routed wall rail above the benches.
    box("marine",(-4.979,1.018,-3.139),(4.692,.167,.137))
    for cell,x in [(6,-6.458),(8,-4.978),(11,-3.51)]:
        with assembly((x,2.203,-3.216)):frame(cell,.991,"ink")
    for i in range(3):
        x=-3.942+.261*i
        tube("zinc",(x,1.268,-.467),(x,1.597,-.467),.113,n=24,bevel=.009)
        label([0,1,5][i],x,1.291,-.467,.115,.273,.239*cos(i*5))
    for y in [.878,1.606,2.317]:
        box("boards",(-1.422,y,-2.944),(2.708,.105,.447))
        for j in range(9):
            x=-2.6+.297*j
            if rng.random()<.23:
                continue
            h=rng.uniform(.201,.452)
            tint=rng.choice(["jade","wine","bottle","frame","oxide","brass"])
            tube(tint,(x,y+.055,-2.884),(x,y+h,-2.884),.074,.069,n=9)
            tube(tint,(x,y+h,-2.884),(x,y+h+.093,-2.884),.069,.028,n=9)
            label(9+(j%3),x,y+.083,-2.884,.076,min(.181,h-.077),.412*sin(j))


def curved_bay():
    # Glazed, rounded end on the side facing the western approach.
    for i in range(12):
        a=(i+.5)*pi/12
        with assembly((-3.329*sin(a),0,3.329*cos(a)),yaw=-a):
            box("milk",(0,.578,0),(.893,1.136,.221))
            box("marine",(0,.372,.109),(.913,.451,.038))
            box("oxide",(0,.928,.109),(.914,.114,.047))
            transom(0,2.142,.022,.876,2.01,1,"iron","pane")
            box("milk",(0,3.471,0),(.895,.613,.238))
            if i in [1,5,9]:
                box("timber",(0,2.028,.147),(.946,.14,.068),roll=.483)
    for y,r,h,mat in [(0,3.541,.153,"tile"),(3.762,4.091,.264,"zinc"),(3.956,4.087,.51,"milk"),
                       (4.394,4.054,.143,"oxide"),(4.565,3.731,.079,"ink")]:
        outline=[(r*cos(pi*.5+i*pi/30),r*sin(pi*.5+i*pi/30)) for i in range(31)]
        loft(mat,[[(x,v,z) for x,z in outline] for v in [y,y+h]],bevel=.01)
    for x in [-1.526,-2.293]:
        box("boards",(x,.932,0),(.63,.081,1.33))
        for z in [-.467,.467]:
            tube("iron",(x,.073,z),(x,.918,z),.092)
    porcelain(-1.68,.974,.123)


def fuel_pump():
    # Cast-iron metering cabinet with two dials, hanging nozzle and coiled hose.
    plate("oxide",[(0,.412,-.317,.317,.124),(.192,.39,-.264,.264,.073),
                 (1.22,.326,-.239,.239,.071),(1.309,.42,-.303,.303,.122)],.023)
    box("milk",(0,1.581,0),(.873,.795,.623),.113)
    for s in [-1,1]:
        with assembly((0,1.6,s*.314),yaw=0 if s>0 else pi):
            box("ink",(0,0,.002),(.639,.413,.037),.028)
            box("paper",(0,.014,.016),(.591,.327,.025))
            for x in [-.123,.123]:
                tube("iron",(x,.048,.025),(x,.048,.053),.104,n=19)
                tube("milk",(x,.048,.052),(x,.048,.061),.088,n=19)
                beam("frame",(x,.032),(x-.036,.106),.011,.01,.065)
            for i in range(6):
                box("ink",((i-2.5)*.054,-.095,.051),(.036,.039,.012),0)
            for i in range(5):
                box("frame",(0,-.611-.071*i,-.056),(.433,.035,.094),tilt=-.32)
    for y in [.061,.207,1.239,1.97]:
        box("frame",(0,y,0),(.846,.043,.613),.019)
    tube("iron",(0,1.957,0),(0,2.105,0),.102)
    tube("frame",(0,2.305,-.097),(0,2.305,.098),.245,n=24)
    tube("paper",(0,2.305,-.107),(0,2.305,.109),.195,n=24)
    pipe([(.147,1.059,0),(.586,1.732,0),(.793,1.769,0),(.861,1.572,-.047),(.793,.357,-.14),
          (.594,.173,-.083),(.487,.276,.047),(.621,.957,.128),(.421,1.208,.119)],.035,"rubber")
    box("iron",(.49,1.27,.139),(.126,.39,.093),.023,roll=.54)


def forecourt():
    for x in [-6.941,5.76]:
        with assembly((x,.086,6.354)):
            plate("slab",[(-.865,1.919,-.728,.729,.566),(.061,1.866,-.673,.674,.529),
                          (.141,1.781,-.612,.618,.493)],.023)
            tube("chipped",(0,.064,0),(0,.466,0),.398,.286,n=18)
            tube("marine",(0,.444,0),(0,4.145,0),.261,.211,n=22)
            for y in [.444,.709,.871,3.611]:
                tube("milk",(0,y,0),(0,y+.096,0),.281,n=20)
            for side in [-1,1]:
                beam("frame",(0,3.192),(side*1.44,3.832),.132,.162,0)
            with assembly((-.942,.142,0),yaw=.116 if x<0 else pi):
                fuel_pump()
            tube("hazard",(1.422,.101,0),(1.422,1.056,0),.113,n=12)
            for i in range(3):
                tube("ink",(1.422,.176+.266*i,0),(1.422,.306+.266*i,0),.116,n=12)
    for x in [-4.79,2.399]:
        box("iron",(x,3.776,5.29),(1.41,.115,.424))
        box("light",(x,3.716,5.29),(1.251,.051,.237))
    # Underside beams at the pump island, curved leading edge, broken red bands.
    for x in [-6.941,-3,1.279,5.76]:
        box("frame",(x,3.769,5.62),(.147,.161,4.463))
    for y,h,w,front,mat in [(3.793,.221,9.584,7.831,"zinc"),(4.001,.426,9.598,7.829,"milk"),
                            (4.394,.135,9.669,7.886,"oxide"),(4.545,.075,9.283,7.568,"roof")]:
        plate(mat,[(y,w,2.316,front,1.431),(y+h,w,2.314,front,1.43)],.016)
    for x,w in [(-6.058,4.168),(-2.418,2.542),(.104,1.986),(4.864,6.685)]:
        box("stripe",(x,4.123,7.861),(w,.109,.053),.006)
    for k in range(3):
        z=3.961+1.434*k
        box("oxide",(-9.599,4.113,z),(.049,.094,1.31))
    for x in [-4.742,3.61]:
        box("iron",(x,3.793,3.517),(.124,.27,5.869))
    with assembly((-8.147,0,5.729),yaw=-1.388):
        ladder(4.843)


def diner():
    # A single horseshoe-shaped room. The windows and entry are actual voids.
    box("tile",(.319,-.346,0),(16.011,.988,6.986),.038)
    with assembly((-7.639,0,0)):
        curved_bay()
    with assembly((.287,0,3.411)):
        windows=[(-5.49,4.413),(-2.306,1.905),(2.346,1.929),(5.584,4.496)]
        facade(15.87,3.796,"milk",[(x,w,1.122,3.148) for x,w in windows]+[(0,2.392,0,2.922)])
        for x,w in windows:
            transom(x,2.135,.05,w,2.029,round(w), "iron","pane")
            box("marine",(x,.489,.036),(w+.181,.621,.102))
            box("oxide",(x,.981,.037),(w+.165,.089,.082))
        for x in [-1.216,1.216]:
            box("teal",(x,1.491,.067),(.112,2.981,.213))
        box("teal",(0,2.975,.086),(2.55,.158,.21))
        with assembly((1.26,0,.15),yaw=-.433):
            transom(.595,1.499,0,1.185,2.747,1,"jade","pane")
            box("teal",(.595,.694,-.009),(1.078,1.087,.126))
            box("brass",(.149,1.149,.112),(.064,.498,.053))
        box("slab",(0,-.14,.858),(4.861,.44,1.902),.044)
    box("tile",(.371,1.541,-3.339),(16.11,4.47,.241))
    box("chipped",(8.291,1.849,.037),(.271,3.914,6.872))
    for y,h,d,mat in [(3.787,.24,7.968,"zinc"),(4.015,.441,7.961,"milk"),(4.393,.143,7.972,"oxide"),(4.556,.087,7.679,"roof")]:
        box(mat,(.341,y+h/2,0),(16.014,h,d),.018)
    with assembly((.1,0,0)):
        kitchen()
    seating()
    with assembly((-4.009,.977,2.231),yaw=.384,tilt=-pi*.5):
        page(14,.174,.266,.006)
    forecourt()
    # Re-used service bay and ventilating tower with a high air intake.
    with assembly((10.227,0,-.453)):
        plate("chipped",[(-1.291,2.128,-3.336,3.92,.412),(4.67,2.128,-3.336,3.92,.417),
                          (8.916,1.824,-2.656,3.442,.411)],.046)
        for i in range(10):
            y=5.382+.291*i
            box("iron",(0,y,3.89-.113*(y-4.68)),(2.406,.253,.301),.027,tilt=-.382)
        for x in [-1.392,1.392]:
            box("oxide",(x,6.726,3.725),(.164,4.681,.167),tilt=-.112)
        for y in [8.929,9.326]:
            plate("oxide",[(y,2.065,-2.822,3.659,.386),(y+.117,2.071,-2.814,3.652,.346)],.019)
        box("milk",(0,9.131,.393),(3.511,.394,5.787))
        iron_door(0,3.908,2.752,2.915,"marine")
        with assembly((1.097,9.348,1.727),yaw=-.695):
            aerial(4.662)
        with assembly((4.541,0,.36)):
            box("brick",(0,1.834,0),(5.614,4.297,6.272),.041)
            shutter(.267,1.61,3.127,4.316,3.265,"frame")
            box("roof",(0,4.018,0),(5.896,.206,7.031),tilt=-.049)
            drain(2.504,4.224,3.133)
            for s in [-1,1]:
                pipe([(s*2.015,0,3.721),(s*2.015,1.293,3.721),(s*1.752,1.494,3.721),(s*1.319,1.494,3.721)],.064,"rust")
    tube("iron",(3.717,3.619,-2.71),(3.717,6.977,-2.71),.313,n=22)
    for y in [5.247,5.823,6.727]:
        tube("rust",(3.717,y,-2.71),(3.717,y+.131,-2.71),.374,n=22)
    # Small tilted solar rack and radio feeder supported at both ends.
    for x in [-6.474,-3.627]:
        box("iron",(x,5.333,-.755),(.162,1.447,.137))
        box("iron",(x,4.863,1.893),(.162,.711,.167))
    with assembly((-5.067,5.634,.571),tilt=.321):
        box("zinc",(0,0,0),(5.718,.172,3.607))
        for i in range(6):
            for j in range(4):
                box("glass",((i-2.5)*.936,.091,(j-1.5)*.878),(.883,.061,.837),0)
    cable((-3.613,5.771,-.751),(11.401,10.672,1.607),1.447,.032)


def apron():
    # Service paving starts at the inspection bay and feathers out into gravel.
    for k in range(11):
        x=-12.29+2.792*k
        for j in range(3):
            z=4.413+2.299*j
            if k==0 and j==2: continue
            y=.043+rng.uniform(-.019,.017)
            with assembly((x,y,z),roll=rng.uniform(-.006,.006)):
                cut=rng.uniform(.041,.218) if j==2 else .028
                plate("slab" if (k+j*4)%5 else "chipped",[(-.718,1.392,-1.141,1.141,cut),(0,1.381,-1.136,1.136,cut)],.008)
                if j==2 and k in [1,4,7,9]:
                    box("iron",(0,-.001,.882),(2.611,.041,.31))
                    for n in range(16):
                        box("ink",(-1.146+.154*n,.021,.882),(.092,.009,.236),0)
                if k in [0,10]:
                    box("chipped",(-1.36 if k==0 else 1.366,.039,0),(.167,.19,2.286),.021)
    for x in [-9.838,-9.019,3.141,3.947]:
        tube("iron",(x,.009,7.056),(x,.087,7.056),.28,n=15)
        tube("rust",(x,.08,7.056),(x,.094,7.056),.213,n=14)
        for k in range(3):
            box("iron",(x,.101,6.962+.092*k),(.307,.019,.036),0)
    for x in [-10.969,9.826,12.817]:
        for s in [-1,1]:
            box("hazard",(x,.073,7.981+s*.69),(.096,.012,1.317),0)
            box("milk",(x+s*.333,.073,8.592),(.691,.012,.089),0)
    # Stools at the curved end, a returned enamel cup and a field notebook.
    for x,z,yaw in [(-9.36,.966,.08),(-9.456,-1.161,-.211)]:
        with assembly((x,.158,z),yaw=yaw):
            for s in [-1,1]:
                for t in [-1,1]:
                    tube("iron",(s*.192,0,t*.171),(s*.127,.42,t*.124),.024,n=10)
            tube("marine",(0,.391,0),(0,.47,0),.211,n=18,bevel=.016)
    box("wine",(-9.875,.993,-.362),(.278,.038,.385),.008,yaw=-.262)
    box("paper",(-9.877,1.013,-.358),(.255,.018,.362),.003,yaw=-.264)
