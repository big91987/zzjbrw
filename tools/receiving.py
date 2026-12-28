"""The relief entrance to Grey Harbour's pre-war department store.

Local positive Z faces the motorcoach. The arcade on the other side of the
building belongs to department_store.py. The stairs start at street level,
join the concert hall gallery and then climb to the old rooftop fairground.
"""

from math import pi, sin, cos
from random import Random

from architecture import cable, drain, facade, gooseneck, pipe, steps, veranda
from fittings import bolts
from letterpress import frame, notice, box_label
from mesh_parts import assembly, beam, box, fabric, panel, tube
from ruins import concrete, fall, pane

LANDING = 4.846
ROOF = 9.509


def casement(rng, width, bottom, top, count, patched=False):
    """Thin brass dividers sit behind stone jambs and an overhanging drip edge."""
    box("slate", (0,bottom-.052,.022), (width+.274,.142,.38))
    box("milk", (0,top+.076,.008), (width+.338,.162,.463))
    step=width/count
    for k in range(count):
        with assembly(((k-(count-1)*.5)*step,(bottom+top)*.5,-.149)):
            pane(rng,step,top-bottom,"marine",.82 if patched else .44)
    if patched:
        for i in range(3):
            box("plank" if i==1 else "timber",(.031,bottom+.18+i*.328,.063), (width+.204,.213,.068),.003,roll=rng.uniform(-.118,.042))
        for end in [-1,1]:
            box("zinc",(end*(width*.5+.054),bottom+.473,.101),(.055,1.352,.036),.0)


def loading_bay(rng, index, span):
    """Folding doors are stowed at each jamb. The two bays retain clear headroom."""
    box("iron",(0,3.562,-.192),(span+.2,.137,.341))
    for s in [-1,1]:
        with assembly((s*(span*.5-.054),.051,-.171)):
            box("frame",(0,1.831,0),(.124,3.681,.227))
            box("brass",(0,1.371,.119),(.071,2.379,.06))
            for leaf in range(2):
                with assembly((-s*(.087 if not leaf else .302),0,.053),yaw=-s*(1.328 if not leaf else 1.706)):
                    x=-s*.433
                    for y,h in [(.497,.939),(2.881,1.114)]:
                        box("jade",(x,y,.0),(.817,h,.068))
                        box("marine",(x,y,.044),(.688,h-.131,.053))
                    for edge in [.0,2*x]:
                        box("ink",(edge,1.713,0),(.059,3.452,.101))
                    with assembly((x,1.648,.0)):
                        pane(rng,.807,1.337,"brass",.724)
                    tube("brass",(x*1.736,.783,.084),(x*1.736,1.153,.084),.023,n=8)
            # Metal guards are painted through the bends, not flat symbols.
            for k in range(5):
                tube("ink" if k%2 else "ochre",(.17*s,k*.184,.617),(.17*s,(k+1)*.184,.617),.112,n=10)
            tube("iron",(.17*s,.017,.617),(.17*s,.1,.617),.183,n=12)
            tube("iron",(.17*s,.911,.617),(.17*s,.974,.617),.122,.092,n=12)
    with assembly((0,3.99,-.123)):
        for i in [-1,0,1]:
            with assembly((i*span/3,0,0)):
                pane(rng,span/3,.699,"teal",.155)
    if index==1:
        # A tyre mark is interrupted by the brass threshold.
        for x in [-.682,.682]:
            box("iron",(x,.066,-.085),(.105,.019,.722),.003)


def rear():
    rng=Random(36201)
    # The original masonry module is continued around the rear corner.
    # Every column falls *between* openings on both storeys.
    for bay in range(6):
        center=(bay-2.5)*4.664
        width=[3.278,3.341,3.324,3.367,2.956,3.087][bay]
        with assembly((center,0,0)):
            if bay<2:
                facade(4.665,LANDING,"brick",[(0,width,0.,4.362)])
                loading_bay(rng,bay,width)
            else:
                facade(4.665,LANDING,"brick",[(0,width,1.249,3.689)])
                casement(rng,width,1.249,3.689,4,bay in [2,5])
                box("slate",(0,.417,.047),(4.648,.711,.129))
            with assembly((0,LANDING,0)):
                if bay==4:
                    facade(4.665,4.498,"chipped",[(.486,2.397,0.,2.83)])
                    with assembly((.486,0,0)):
                        for s in [-1,1]:
                            box("iron",(1.227*s,1.42,.047),(.119,2.863,.212))
                        box("iron",(0,2.853,.047),(2.566,.138,.212))
                        with assembly((-1.077,0,-.071),yaw=1.461):
                            box("quilt",(.527,1.391,0),(1.077,2.739,.068))
                            box("jade",(.528,.684,.038),(.874,1.161,.028))
                            with assembly((.532,1.985,.062)):
                                pane(rng,.849,1.122,"frame",.904)
                            tube("brass",(.84,.992,.057),(.84,.992,.177),.049,.071,n=10)
                    gooseneck(.533,3.199,.061)
                else:
                    top=3.857 if bay!=5 else 3.68
                    facade(4.665,4.498,"chipped",[(0,width,.894,top)])
                    casement(rng,width,.894,top,3,bay==3)
                    for i in [-1,0,1]:
                        box("oxide",(i*.321,.368,.049),(.194,.521,.09))
    for j in range(7):
        x=(j-3)*4.664
        box("slate",(x,4.6,-.088),(.782,9.433,.672))
        box("teal",(x,5.112,.232),(.494,7.632,.173))
        box("slate",(x,.668,.104),(.936,1.336,.528))
        box("milk",(x,8.941,.132),(.914,.206,.505))
        for d in [-1,1]:
            box("brass",(x+d*.156,7.447,.329),(.043,3.016,.051),0)
    for y,h,m in [(4.573,.251,"jade"),(4.861,.135,"milk"),(9.352,.271,"teal")]:
        box(m,(0,y,.085),(28.806,h,.536))
    # A rainwater leader snakes around the roof slab.
    for x in [-13.437,-5.241,13.332]:
        drain(x,9.509,.447,"zinc")
    cable((-12.073,9.592,.58),(-4.349,9.732,.58),1.064,.026)
    cable((-11.211,9.46,.568),(-5.414,4.662,.419),2.012,.019,"rust")
    for j,m in enumerate(["frame","iron","zinc"]):
        pipe([(-13.741,1.172+j*.126,.524),(-13.741,4.317,.524+j*.103),
              (-13.61,4.526,.524+j*.103),(-9.348,4.526,.524+j*.103)],.034,m)
    # An old enamel canopy hung on tie rods, with soffit lamps.
    with assembly((-9.263,3.837,.01)):
        for i in range(23):
            x=(i-11)*.451
            if i not in [1,19]:
                box("teal" if i%3 else "jade",(x,.094,1.925),(.452,.083,3.946),.006,tilt=.035)
                box("zinc",(x+.212,.131,1.923),(.043,.07,3.947),.001,tilt=.035)
        for x in [-4.672,.0,4.672]:
            box("iron",(x,-.101,1.962),(.147,.207,3.972))
            tube("frame",(x,-.061,3.617),(x,3.318,.362),.033,n=8)
            tube("zinc",(x,.711,2.879),(x,1.137,2.471),.056,n=8)
            box("rust",(x,3.286,.313),(.28,.323,.16))
            bolts(x,3.283,.39,.091,4)
        for z in [1.051,2.673,3.82]:
            box("iron",(0,-.063,z),(10.356,.179,.106))
        for y,h,m in [(0.,.246,"jade"),(-.108,.046,"brass"),(.115,.037,"milk")]:
            box(m,(0,y,3.911),(10.451,h,.121))
        for x in [-2.358,2.331]:
            for z in [1.076,2.667]:
                tube("brass",(x,-.114,z),(x,-.176,z),.189,.229,n=12)
                tube("filament",(x,-.18,z),(x,-.241,z),.156,.118,n=16)


def escape():
    # Load transfers down three pairs of riveted stanchions instead of
    # hanging an unattached flight against the wall.
    for x in [-3.257,-1.342,8.914]:
        top=9.478 if x<0 else 4.819
        for z in ([.612,2.271] if x<0 else [.631,4.583]):
            box("iron",(x,top*.5,z),(.195,top,.189))
            for dx in [-.09,.09]:
                box("rust",(x+dx,top*.5,z),(.045,top,.246),.003)
            box("slate",(x,.111,z),(.48,.339,.52))
            box("iron",(x,.292,z),(.371,.058,.431))
            for h in [top*.5,top]:
                box("zinc",(x,h-.375,z),(.268,.063,.271))
    for x in [-3.257,-1.342]:
        for h in [0.,4.643]:
            for u,v in [(.613,2.265),(2.266,.613)]:
                tube("frame",(x,h+.352,u),(x,h+4.372,v),.039,n=7)
    for x0,x1,y,z in [(6.846,9.064,LANDING,4.698),(-3.474,-1.204,ROOF,2.284)]:
        mid=.5*(x0+x1)
        w=x1-x0
        box("iron",(mid,y-.083,z*.5),(w,.166,z+.083))
        for side in [x0+.18,x1-.18]:
            box("rust",(side,y-.234,z*.5),(.18,.224,z))
            tube("frame",(side,y-.333,z-.148),(side,y-2.227,.456),.065,n=8)
        for i in range(8):
            box("zinc",(mid,y+.006,(i+.5)*z/8),(w,.012,.071),0)
        veranda(x0,x1,y,z,"jade")
    with assembly((9.039,LANDING,0.),yaw=-pi*.5):veranda(.28,4.694,0,0,"jade")
    with assembly((-3.438,ROOF,0.),yaw=-pi*.5):veranda(.0,2.272,0,0,"jade")
    with assembly((-1.204,.036,3.888)):steps(8.05,LANDING-.036,1.572,29,"iron")
    with assembly((6.846,LANDING,1.487),yaw=pi):steps(8.05,ROOF-LANDING,1.538,28,"iron")
    # Safe edges around the two stair heads, never across the stair itself.
    with assembly((6.879,LANDING,0.),yaw=-pi*.5):
        veranda(.283,.737,0,0,"rust")
        veranda(2.258,3.125,0,0,"rust")
    with assembly((-1.236,ROOF,0.),yaw=-pi*.5):veranda(.04,.766,0,0,"jade")
    for x,y,z in [(-1.163,.055,3.891),(6.838,LANDING,1.48)]:
        for i in [-1,1]:
            tube("brass",(x,y+.972,z+i*.712),(x,y+1.077,z+i*.712),.082,.024,n=10)
    for x in [1.273,4.593]:
        h=.036+(x+1.204)/8.05*(LANDING-.036)
        box("frame",(x,h*.5-.043,3.831),(.107,h-.142,.12))
        box("iron",(x,h-.186,3.831),(.176,.143,1.724))
        tube("rust",(x,.134,3.832),(x+.872,h+.219,3.832),.05,n=8)


def dolly():
    # Folding scissor frame, with the steering casters toed in different directions.
    box("marine",(0,.961,0),(.758,.086,2.019),.027)
    box("canvas",(.0,1.03,-.048),(.708,.093,1.842),.036)
    for s in [-1,1]:
        x=s*.284
        for d in [-1,1]:
            tube("zinc",(x,.253,d*.714),(x,.907,-d*.757),.034,n=8)
            tube("frame",(x,.2,d*.709),(x,.399,d*.709),.043,n=8)
            with assembly((x,0,d*.713),yaw=sin(s+.34*d)*.619):
                tube("rubber",(-.035,.113,.051),(.035,.113,.051),.111,n=16)
                tube("zinc",(-.052,.113,.051),(.052,.113,.051),.061,n=12)
                for side in [-.041,.041]:
                    tube("frame",(side,.111,.051),(side,.228,0),.018,n=7)
            pipe([(x,.922,d*.927),(x,.903,d*1.159),(x,.883,d*1.222),(x,.815,d*1.222),(x,.808,d*.94)],.017,"iron")
        pipe([(s*.388,.966,-.679),(s*.388,1.27,-.679),(s*.388,1.303,-.63),
              (s*.388,1.303,.63),(s*.388,1.268,.68),(s*.388,.928,.68)],.019,"zinc")
        for i in [-1,0,1]:
            tube("zinc",(s*.388,.969,i*.351),(s*.388,1.289,i*.351),.013,n=7)
        box("jade",(0,.206,s*.71),(.637,.079,.102))
    box("cloth",(.027,1.154,-.693),(.481,.149,.336),.067,yaw=.132)
    def linen(u,v):
        return ((u-.5)*.733,1.094+.015*sin(u*33+v*9)+.015*cos(v*31)+.129*(v**5),.748-v*.966)
    fabric("quilt",19,13,linen)


def yard():
    # Splayed broken corner nearest the road, the expansion joints guide
    # a handcart from the bus to the folding doors, with two paths clear.
    rng=Random(213)
    for i in range(8):
        x=-12.32+i*3.521
        for j in range(3):
            z=j*2.42
            shift=rng.uniform(-.011,.006)
            loss=.873 if (i,j) in [(0,2),(7,2)] else .123
            concrete("slab" if j<2 else "paving",
                     [(x-1.75,z),(x+1.75,z),(x+1.75,z+2.388-loss),(x+1.75-loss,z+2.394),(x-1.75,z+2.394)],.049+shift,.561)
    for i in range(30):
        box("ink",(-13.817+i*.917,.06,5.173),(.886,.031,.227),0)
        for k in range(8):
            box("iron",(-14.217+(i*8+k)*.115,.079,5.173),(.066,.039,.233),0)
    for i in [-9.348,-4.672,-1.218]:
        box("milk",(i,.077,3.774),(.088,.022,2.621),0)
    for k in [0,1]:
        with assembly((-9.324+k*5.934,.05,2.133+k*.174),yaw=.411-k*.717):
            if not k:dolly()
            else:
                for i in range(3):
                    box("ink",(0,.194+i*.392,0),(.967,.386,.681))
                    box("jade",(0,.187+i*.392,0),(.953,.319,.702))
                    for d in [-1,1]:
                        box("frame",(d*.336,.187+i*.392,.0),(.056,.374,.727),.004)
                    box_label(13,.019,.174+i*.392,.354,.257,.192)
    for j in [0,1]:
        x=-9.349+j*4.646
        box("milk",(x,2.568,.354),(.802,.788,.032))
        # First aid lozenge used by the shelter, mounted at eye level.
        for w,h in [(.498,.144),(.144,.514)]:
            box("jade",(x,2.568,.374+w*.005),(w,h,.012),0)
    notice(9,-.054,1.71,.339,.482,-.042)
    notice(4,-.032,2.319,.345,.327,.211)
    for x,z in [(10.886,1.757),(-13.334,5.976),(5.754,1.136)]:
        fall(rng,x,.052,z,1.19,.774,.269,13)


def western():
    rng=Random(991)
    facade(28.76,LANDING,"brick",[(-8.26,1.876,0,2.755),(-3.211,3.047,1.236,3.463),(2.811,3.126,1.143,3.394),(9.847,4.394,0.,4.322)])
    for x,w,b,t in [(-3.211,3.047,1.236,3.463),(2.811,3.126,1.143,3.394)]:
        with assembly((x,0,0)):casement(rng,w,b,t,4,x<0.)
    for x,z,w in [(-8.26,.043,1.876),(9.847,.164,4.394)]:
        for s in [-1,1]:
            box("slate",(x+s*(w/2+.173),2.271,z),(.338,4.681,.456))
        h=2.883 if x<0 else 4.368
        box("jade",(x,h,.023),(w+.537,.311,.517))
        if x<0.:
            with assembly((x-.899,.023,-.039),yaw=-1.441):
                box("teal",(.83,1.355,.0),(1.728,2.717,.094))
                box("frame",(.831,1.936,.061),(1.301,.991,.099))
                box("glass",(.831,1.936,.123),(1.118,.817,.033))
                pipe([(1.429,.911,.05),(1.429,.911,.196),(1.429,1.176,.196),(1.429,1.176,.062)],.027)
            gooseneck(x,3.473,.037)
            with assembly((x-1.943,1.896,.054)):frame(5,.866,"marine")
        else:
            for i in range(13):
                box("frame" if i%6==0 else "zinc",(x,h-.113-i*.125,-.034),(w,.122,.091),.013,roll=.021)
            cable((x-1.716,4.21,.464),(x+1.741,4.211,.413),1.768,.019)
    with assembly((0,LANDING,0)):
        facade(28.76,4.449,"brick",[(x,3.68,1.012,2.81) for x in [-8.907,-2.749,4.142,11.046]])
        for x in [-8.907,-2.749,4.142,11.046]:
            with assembly((x,0,0)):casement(rng,3.68,1.012,2.81,4,x>10.)
    for x in [-12.326,-5.399,1.74,7.076]:
        drain(x,9.424,.443,"rust")
    for y,m in [(4.628,"slate"),(4.878,"milk"),(9.411,"teal")]:
        box(m,(0,y,.056),(28.788,.214,.428))


def records(level):
    """The missing east wall exposes the former storeroom in cross section."""
    rng=Random(3395+level)
    for x,w,b,t in [(-4.163,3.29,1.04,2.476),(.81,3.147,1.03,2.453),(4.698,2.441,.994,2.619)]:
        with assembly((x,0,0)):casement(rng,w,b,t,3,level==1 and x<0.)
    for x in [-6.628,-1.796,2.876,6.633]:
        box("teal",(x,1.486,.097),(.324,3.021,.323))
        box("slate",(x,2.851,.137),(.411,.237,.398))
    for x in [-2.55,1.497,4.491]:
        with assembly((x,0,-7.754 if level!=1 else -4.227),yaw=rng.uniform(-.217,.117)):
            for d in [-1,1]:
                for z in [-.453,.453]:
                    box("rust",(d*1.394,1.218,z),(.086,2.421,.063),0)
            for k in range(4):
                h=.131+k*.632
                box("iron",(.0,h,0),(2.878,.071,.977),0)
                for i in [-1,0,1]:
                    if rng.random()<.386:continue
                    size=rng.uniform(.271,.51)
                    with assembly((i*.88,h+.044,.03),yaw=rng.uniform(-.078,.177)):
                        box(rng.choice(["clay","paper","quilt","oxide"]),(0,size*.5,.0),(.815,size,.781),.018)
                        box("timber",(0,size*.5+.031,.389),(.069,size-.096,.023),.0)
    if level>0:
        fall(rng,-3.582,.0,-3.268,2.742,1.632,.374,18)
    if level==1:
        cable((-1.518,2.789,-1.31),(-4.293,2.643,-8.17),1.393,.031,"ink")
        for x in [-2.414,-2.627,-2.914]:
            box("timber",(x,1.357,-8.873),(.197,3.306,.356),.012,roll=-.613)

