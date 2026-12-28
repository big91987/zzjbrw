"""Vehicles from before the fracture, distinct wheelbases and panel pressings."""
from math import cos, pi, sin, tau
from random import Random

from architecture import cable, pipe
from fittings import bolts, ring
from letterpress import page
from mesh_parts import assembly, beam, box, fabric, loft, panel, plate, tube


def wheel(flat=0.,wire=False):
    # Wheel in XY, hub out along +Z. The flat spot is against the pavement.
    rings=[]
    for d,r in [(-.117,.204),(-.106,.311),(-.079,.347),(.067,.348),(.101,.324),(.119,.223),(.084,.195)]:
        rings.append([(r*cos(a*tau/36),max(r*sin(a*tau/36),-.345+flat),d) for a in range(36)])
    loft("rubber",rings,True)
    ring(0,0,.109,.231,.016,"zinc")
    for j in range(24):
        a=tau*j/24
        if .343*sin(a)<-.327+flat:continue
        box("rubber",(.342*cos(a),.342*sin(a),0),(.018,.047,.167),0,roll=a,tilt=.216)
    tube("rust",(0,0,.082),(0,0,.127),.206,n=28,bevel=.009)
    tube("ink",(0,0,.12),(0,0,.13),.164,n=26)
    for j in range(16):
        a=tau*j/16
        if wire:
            for turn in [-1,1]:
                tube("zinc",(.194*cos(a),.194*sin(a),.136),(.087*cos(a+.574*turn),.087*sin(a+.574*turn),.153),.009,n=7)
        elif j%2==0:
            box("oxide",(.133*cos(a),.133*sin(a),.138),(.139,.071,.025),.006,roll=a)
    tube("iron",(0,0,.134),(0,0,.159),.092,n=22,bevel=.012)
    bolts(0,0,.159,.061,5,.017,.021)
    if wire:tube("zinc",(0,0,.169),(0,0,.201),.089,.061,n=21,bevel=.009)


def steering():
    tube("ink",(0,.0,-.432),(0,.0,0.),.033,n=12)
    ring(0,0,0,.206,.023,"timber")
    ring(0,0,-.017,.123,.009,"zinc")
    for a in [-.436,.612,pi-.274]:
        tube("zinc",(0,.0,0.),(.198*cos(a),.198*sin(a),.0),.016,n=8)
    tube("brass",(0,0,-.034),(0,0,.041),.053,n=18)


def bench(width,tint="wine"):
    plate(tint,[(.0,width*.487,-.28,.246,.066),(.086,width*.5,-.292,.273,.082),
        (.167,width*.493,-.297,.259,.068),(.211,width*.473,-.271,.216,.074)],.014)
    with assembly((0,.442,.283),tilt=.214):
        plate(tint,[(-.36,width*.5,-.121,.069,.036),(-.229,width*.5,-.111,.093,.079),
                   (.271,width*.46,-.089,.057,.044),(.301,width*.404,-.051,.043,.042)],.013)
        for j in range(round(width/.097)):
            x=.084*(j-round(width/.097)*.5+.5)
            tube("timber",(x,-.238,-.112),(x,.233,-.091),.007,n=6)


def headlight(x,y,z,broken=False):
    with assembly((x,y,z)):
        for r,a,b,m in [(.187,-.167,.018,"iron"),(.168,.016,.051,"zinc"),(.141,.05,.071,"ink")]:
            tube(m,(0,0,a),(0,0,b),r,n=26,bevel=.009)
        ring(.0,.0,.07,.144,.009,"zinc")
        if broken:
            cable((-.093,.033,.083),(.092,-.227,.11),.083,.012)
            tube("ink",(.069,-.193,.126),(.128,-.246,.124),.039,n=12)
            tube("filament",(.126,-.246,.122),(.169,-.262,.112),.031,n=13)
            return
        tube("filament",(0,0,.071),(0,0,.088),.134,.113,n=28)
        for j in range(9):
            t=(j-4)*.028
            box("zinc",(t,.0,.088),(.007,2.*(.125**2-t*t)**.5,.005),0)


def nose():
    # A split grille with warped bumper, parking lights and sprung overriders.
    box("ink",(0,.598,.0),(1.491,.398,.089),.031)
    for j in range(19):
        x=(j-9)*.076
        with assembly((x,.591,.092-.089*x*x),roll=.141*sin(j*.73)):
            box("zinc" if j%4 else "rust",(0,0,0),(.039,.328-.091*x*x,.073),.008)
    for y in [.397,.791]:
        for d in [-1,1]:
            a,b=(d*.739,y+.036),(0,y)
            beam("zinc",a,b,.046,.087,.064)
    tube("brass",(0,.732,.076),(0,.732,.184),.076,n=14)
    for d in [-1,1]:
        headlight(d*.76,.772,.061,d<0)
        box("ochre",(d*.783,.532,.096),(.194,.061,.043),.016)
        tube("ink",(d*.61,.291,-.386),(d*.61,.291,.143),.06,n=14)
        box("zinc",(d*.568,.371,.211),(.119,.261,.124),.034,tilt=.231)
    loft("zinc",[[(x,h-.056,z-.051),(x,h+.059,z-.052),(x,h+.083,z+.008),(x,h+.043,z+.074),
                    (x,h-.062,z+.066),(x,h-.083,z+.004)] for x,h,z in
                 [(-1.038,.411,-.277),(-1.012,.356,.051),(-.84,.346,.161),(.0,.321,.198),(.821,.29,.176),(.991,.241,.026),(1.147,.209,-.214)]],True,.011)


def mill(rng):
    box("iron",(0,.582,-1.764),(.567,.436,.876),.04,roll=.1)
    for s in [-1,1]:
        with assembly((.216*s,.711,-1.745),roll=-s*.539):
            box("oxide",(0,0,0),(.214,.363,.732),.034)
            box("zinc",(0,.193,0),(.232,.113,.794),.019)
            for j in range(6):
                box("frame",(.01*(j-2),.242,0),(.012,.029,.621))
            for j in range(4):
                z=-.287+j*.194
                cable((.12*s,.11,z),(.323*s,.089,z+.048),-.079,.014,"ink")
        tube("rust",(.459*s,.436,-2.011),(.459*s,.436,-.962),.046,n=11)
        box("ink",(.591*s,.621,-1.819),(.196,.158,.59),.021)
    tube("rubber",(.0,.773,-1.594),(.0,.904,-1.594),.204,n=19)
    tube("iron",(.0,.896,-1.594),(.0,.943,-1.594),.21,n=17,bevel=.019)
    for j in range(5):
        x=.223*j-.478
        cable((x,.811,-2.232),(x*.55,.821,-1.303),-.054,.017,"rubber")


def wheel_well(x,paint):
    for j in range(16):
        a,b=pi*j/16,pi*(j+1)/16
        def p(t,r):return (r*cos(t),.323+r*sin(t))
        beam("zinc",p(a,.444),p(b,.444),.039,.047,x)
        panel(paint,[p(a,.447),p(b,.447),(p(b,.447)[0],.873),(p(a,.447)[0],.873)],x-.043,.084)
    tube("ink",(0,.346,x-.228),(0,.346,x-.213),.412,n=26)


def saloon():
    rng=Random(7054)
    # Narrowed front body and an upswept rear wing. The two different
    # wheel wells are left as real openings, clear of the main floor pan.
    box("iron",(0,.341,.073),(1.488,.226,4.65),.063)
    for s in [-1,1]:
        tube("frame",(s*.63,.239,-2.069),(s*.63,.239,2.138),.062,n=11)
        for z in [-1.593,1.549]:
            with assembly((s*.831,.323,z),yaw=s*pi*.5+(.227 if z<0 else .0)):
                wheel(.029,z<0 and s>0)
            with assembly((0.,.0,z),yaw=s*pi*.5):wheel_well(.964,"oxide")
        for z1,z2 in [(-2.469,-2.033),(-1.151,1.104),(1.986,2.361)]:
            box("oxide",(.912*s,.572,(z1+z2)*.5),(.167,.573,z2-z1+.02),.029)
        # Swept sill, rocker, button handles and individual panel gaps.
        box("zinc",(.997*s,.379,-.063),(.049,.061,2.151),.016)
        for z in [-1.016,.151,1.037]:
            box("ink",(.996*s,.659,z),(.014,.524,.016),.004)
        for z in [.022,.902]:
            tube("zinc",(.998*s,.791,z-.098),(.998*s,.791,z+.084),.022,n=13)
        pts=[(-2.467,.864),(-2.319,.949),(-1.563,.999),(-.95,.974),(.362,.918),
             (1.103,.932),(1.756,1.046),(2.459,1.117)]
        loft("oxide",[[(s*.733,h-.161,z),(s*.978,h-.167,z),(s*1.01,h-.091,z),
                       (s*.984,h-.006,z),(s*.951,h+.021,z),(s*.762,h+.019,z),(s*.72,h-.047,z)]
                      for z,h in pts],True,.008)
        for (z,h),(k,t) in zip(pts,pts[1:]):
            tube("zinc",(1.007*s,h-.099,z),(.999*s,t-.099,k),.018,n=9)
        pipe([(s*.807,.91,-.619),(s*1.034,1.103,-.611),(s*1.081,1.107,-.638)],.02,"zinc")
        tube("ink",(s*1.086,1.114,-.699),(s*1.086,1.114,-.653),.079,n=14)
        tube("glass",(s*1.086,1.114,-.654),(s*1.086,1.114,-.636),.069,n=14)
        for j in range(3):
            tube("zinc",(s*.874,.601+j*.129,2.343),(s*.874,.601+j*.129,2.429),.079,n=14)
            tube("stripe",(s*.874,.601+j*.129,2.412),(s*.874,.601+j*.129,2.472),.058,n=14)
        p=(s*.864,.941,-.997)
        q=(s*.704,1.492,-.394)
        tube("iron",p,q,.048,n=7)
        tube("zinc",(s*.88,.946,-.993),(s*.733,1.492,-.379),.023,n=9)
        tube("oxide",(s*.876,.892,.188),(s*.752,1.529,.248),.053,n=7)
        tube("oxide",(s*.729,1.458,1.076),(s*.811,.943,1.697),.102,n=8)
        tube("zinc",(s*.821,.978,1.361),(s*.717,1.449,1.021),.03,n=10)
        if s<0:
            loft("pane",[[(-.87+d,.971,.244),(-.733+d,1.489,.281),(-.729+d,1.447,1.043),(-.823+d,.974,1.336)] for d in [-.008,.008]])
        with assembly((.863*s,.945,-.494),yaw=pi*.5*s,tilt=-s*.265):
            tips=[(-.421,.0),(.455,.0)]
            for k in range(7):
                tips.append((.433-k*.121,rng.uniform(.018,.239 if k%2 else .071)))
            panel("pane",tips,.0,.018)
    with assembly((0,.0,-2.442),yaw=pi):nose()
    mill(rng)
    # The bonnet has been prised up at one corner and used as a chipped tray.
    with assembly((0.,.937,-.958),tilt=.673,roll=.084):
        loft("oxide",[[(-w,.0,z),(-w,.061,z),(-.461,.102,z),(.0,.142,z),(.452,.104,z),(w,.046,z),(w,.0,z),(.0,.061,z)] for z,w in [(-1.451,.722),(-1.284,.767),(-.364,.749),(0.,.813)]],True)
        box("zinc",(.0,.136,-.728),(.036,.044,1.431),.012)
        for s in [-1,1]:
            box("frame",(.441*s,.041,-.713),(.083,.074,1.289))
            for j in range(5):box("ink",(.467*s,.112,-.242-j*.059),(.358,.021,.026),.003,roll=-s*.114)
    tube("frame",(-.587,.677,-2.228),(-.611,1.636,-1.991),.014,n=8)
    box("ink",(0,.679,-.914),(1.726,.552,.129))
    box("timber",(0,.898,-.796),(1.701,.189,.303),.056)
    for i in range(3):
        tube("slate",(-.551+i*.138,.876,-.664),(-.551+i*.138,.876,-.622),.064,n=15)
    with assembly((-.446,1.049,-.423),tilt=-.484):steering()
    for z in [-.118,.903]:
        with assembly((0,.384,z)):bench(1.626)
    # Torn roof skin over the pillars. A few strips of glass remain in the
    # curved windscreen rebate, but the driver compartment is visible.
    loft("milk",[[(-w,h-.041,z),(-w,h+.017,z),(-w*.86,h+.077,z),(-.33,h+.118,z),
                  (.228,h+.087,z),(w*.81,h+.073,z),(w,h+.018,z),(w,h-.042,z),(.0,h+.007,z)]
                 for z,w,h in [(-.467,.686,1.461),(-.343,.774,1.487),(.21,.809,1.449),(.569,.791,1.536),(1.091,.731,1.428),(1.192,.622,1.39)]],True)
    with assembly((0,.943,-1.011),tilt=.774):
        for s in [-1,1]:
            tube("zinc",(0,0,0),(s*.861,0,0),.026,n=9)
            tube("ink",(s*.557,0,-.027),(s*.14,.097,-.046),.013,n=7)
        tube("ink",(0,0,0),(0,.749,.0),.027,n=8)
        panel("pane",[(-.855,.0),(.8,.0),(.773,.112),(.349,.078),(.188,.223),(.0,.067),
                      (-.236,.183),(-.406,.096),(-.651,.396)],0,.014)
        box("ink",(.0,.639,.076),(.233,.078,.037))
    with assembly((0.,.93,1.641),tilt=-.793):
        panel("pane",[(-.769,0),(.773,0),(.632,.711),(-.648,.711)],0,.015)
    box("oxide",(0.,.737,1.998),(1.7,.454,.822),.074)
    box("zinc",(0.,.378,2.427),(1.974,.131,.196),.054,roll=.038)
    box("slate",(.0,.584,2.419),(.446,.197,.051))
    for s in [-1,1]:
        tube("iron",(s*.617,.223,2.12),(s*.617,.221,2.533),.057)
    for j in range(5):
        with assembly((1.43+rng.random()*.551,.011,-.486+rng.random()*1.218),tilt=-pi*.5,roll=.794*j):
            page([14,13,10,8,15][j],.187,.234)
