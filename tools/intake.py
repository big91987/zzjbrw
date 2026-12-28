"""The lake intake carried both cooling water and a navigation light.
Coordinates are relative to the surveyed water level at the tower foot.
"""
from math import pi, tau, sin, cos, tan
from random import Random

from architecture import steps, pipe, cable, transom, facade, gooseneck, ladder
from fittings import pressure_gauge, wheel_valve, ring, books, anglepoise
from letterpress import notice, frame, box_label, page
from mesh_parts import assembly, beam, box, tube, plate

JETTY=4.536
APRON=7.384
LIGHT=11.584


def stanchion(x,y,z):
    tube("frame",(x,y-.068,z),(x,y+1.137,z),.046,n=8)
    tube("iron",(x,y-.033,z),(x,y+.089,z),.094,n=8)
    tube("hazard",(x,y+.74,z),(x,y+.986,z),.048,n=8)


def rail(x0,x1,y,z,spacing=2.13):
    n=max(1,round((x1-x0)/spacing))
    for i in range(n+1):
        stanchion(x0+(x1-x0)*i/n,y,z)
    for dy in [.54,1.107]:
        tube("hazard" if dy>1 else "frame",(x0,y+dy,z),(x1,y+dy,z),.037,n=8)
    box("frame",((x0+x1)/2,y+.092,z),(x1-x0,.155,.053),0)


def headrace():
    for z in [-.944,.944]:
        tube("marine",(0,-4.812,z),(0,3.413,z),.638,n=20)
        pipe([(0,2.796,z),(.123,3.17,z),(.496,3.468,z),(35.212,3.468,z),
              (35.867,3.325,z),(36.583,2.701,z),(39.319,.771,z),(40.044,-.164,z),
              (43.614,-1.373,z)],.617,"marine")
        for k in range(11):
            x=.973+3.363*k
            tube("rust",(x,3.467,z),(x+.166,3.467,z),.743,n=18)
            tube("iron",(x+.074,3.467,z),(x+.114,3.467,z),.757,n=18)
            if k%2:continue
            for i in range(12):
                a=i*tau/12
                v=3.468+.681*cos(a)
                u=z+.681*sin(a)
                tube("iron",(x-.024,v,u),(x+.198,v,u),.028,n=6)
    for x in [7.911,15.832,23.753,31.674,35.462]:
        box("cement",(x,-1.718,0),(1.024,8.87,4.244))
        box("chipped",(x,2.534,0),(1.416,.546,4.678))
        for s in [-1,1]:
            box("iron",(x,3.412,s*1.827),(.241,2.051,.148))
            box("iron",(x,3.429,s*1.827),(.286,.484,.226))
            for d in [-1,1]:
                beam("frame",(x,2.582),(x+d*1.679,4.268),.124,.138,s*1.827)
    for s in [-1,1]:
        z=1.673*s
        for y in [4.249,2.128]:
            box("frame",(19.953,y,z),(32.006,.244,.224))
        for k in range(32):
            x=4.011+k
            beam("marine",(x,2.125 if k%2 else 4.271),(x+1.,4.271 if k%2 else 2.125),.097,.109,z)
        rail(11.352,35.371,JETTY,s*1.331)
        box("iron",(23.347,JETTY-.139,s*1.266),(24.276,.24,.225))
        for i in range(22):
            x=11.892+i*1.091
            box("slate" if i%5!=3 else "iron",(x,JETTY-.067,s*.667),(1.079,.13,1.35))
            for k in [-.421,.422]:
                box("frame",(x+k,JETTY-.178,s*.907),(.061,.187,2.205))
    for j in range(3):
        x=12.718+9.813*j
        tube("marine",(x,JETTY,1.324),(x,JETTY+2.956,1.324),.082)
        gooseneck(x,JETTY+2.764,1.278)
        if j:
            cable((x-9.813,JETTY+2.774,1.333),(x,JETTY+2.774,1.333),.676,.032)
    for x,y,run,rise,n in [(42.215,.97,6.844,JETTY-.97,20),(11.352,JETTY,5.874,APRON-JETTY,16)]:
        with assembly((x,y,0),yaw=pi):
            steps(run,rise,2.641,n,"iron")
            for j in range(n):
                box("hazard",((j+.071)*run/n,(j+1)*rise/n+.003,.0),(.041,.011,2.399),.0)
    for x,y,z in [(34.064,7.311,1.494),(41.046,4.337,-1.885)]:
        tube("frame",(x,0.,z),(x,y+.27,z),.087,n=10)
        gooseneck(x,y,z)
    box("slab",(43.102,.528,.0),(1.817,.884,4.379),.057)
    for s in [-1,1]:
        box("slab",(41.407,.318,s*1.942),(3.268,1.347,.573))
        box("frame",(40.328,1.15,s*1.952),(.576,.412,.547))
        pipe([(40.264,1.219,1.973*s),(40.264,1.697,1.973*s),
              (40.499,1.928,1.967*s),(42.316,1.928,1.967*s),
              (42.614,1.679,1.967*s),(42.614,.881,1.967*s)],.14,"rust")


def tower():
    # Open pile grid with paired caissons, a diagonal tie and a scour skirt.
    for s in [-1,1]:
        for d in [-1,1]:
            x,z=3.829*s,3.79*d
            tube("cement",(x,-6.77,z),(x,1.632,z),.871,.775,n=16)
            tube("chipped",(x,.744,z),(x,1.327,z),.897,n=16)
            tube("oxide",(x,1.553,z),(x,7.235,z),.419,n=12)
            for y in [2.12,6.444]:
                tube("iron",(x,y,z),(x,y+.134,z),.537,n=12)
            beam("frame",(x,1.916),(-x,6.716),.231,.178,z)
            tube("frame",(x,1.916,z),(x,6.716,-z),.125,n=8)
        for y in [1.716,6.84]:
            box("iron",(0,y,s*3.79),(8.77,.292,.44))
            box("frame",(s*3.83,y,0),(.388,.312,9.701))
        box("iron",(0,7.123,s*4.791),(10.783,.47,.228))
        rail(-5.399,5.361,APRON,s*5.068)
        with assembly((s*5.357,0,0),yaw=pi/2):
            if s<0:
                rail(-5.061,5.071,APRON,0)
            else:
                rail(-5.061,-1.332,APRON,0)
                rail(1.332,5.066,APRON,0)
    box("cement",(0,APRON-.214,0),(10.964,.427,10.412))
    # An octagonal keeper's room. Each opening is cut through the two walls.
    radius=3.117
    width=2*radius*tan(pi/8)
    for j in range(8):
        a=j*pi/4
        with assembly((radius*sin(a),APRON,radius*cos(a)),yaw=a):
            if j==2:
                facade(width,3.976,"milk",[(0,1.641,0,2.685)])
                transom(0,2.387,.013,1.631,.502,4,"teal","pane")
                for s in [-1,1]:
                    box("teal",(s*.843,1.28,.03),(.099,2.57,.128))
                gooseneck(0,2.964,.0)
                # A dogged steel door with a circular deadlight, left open.
                with assembly((-.871,.0,.019),yaw=-1.503):
                    box("marine",(-.714,1.093,0),(1.478,2.175,.082),.037)
                    ring(-.712,1.618,.063,.321,.056,"brass")
                    tube("glass",(-.712,1.618,.041),(-.712,1.618,.075),.286,n=21)
                    wheel_valve(-1.01,.911,.11,.232)
                    for t in [-.267,-1.143]:
                        box("teal",(t,.591,.065),(.079,1.059,.07))
            else:
                closed=j in [5,6]
                facade(width,3.976,"milk",[] if closed else [(.0,1.854,1.103,2.849)])
                if not closed:
                    transom(0,1.976,0,1.861,1.752,4,"teal","pane")
                    box("cement",(0,1.066,.013),(2.181,.124,.566))
                    box("frame",(0,2.917,.126),(2.203,.099,.75),tilt=.13)
                box("marine",(0,.623,.027),(width+.052,.884,.071))
                box("frame",(0,.137,.051),(width+.056,.268,.113))
            box("teal",(0,3.531,.046),(width+.09,.456,.103))
            tube("iron",(width*.5,0.,0.),(width*.5,3.912,0.),.139,n=8)
            box("frame",(0,3.841,-.84),(.126,.192,2.247))
    box("slab",(0,LIGHT-.124,.076),(9.727,.248,6.521))
    box("iron",(-3.939,LIGHT-.085,-4.148),(1.851,.171,1.968))
    with assembly((4.436,APRON,-4.111),yaw=pi):
        steps(7.458,LIGHT-APRON,1.871,24,"frame")
    for z in [-4.914,-3.247]:
        for i in range(3):
            x=2.422-i*2.517
            y=1.078+i*1.409
            box("iron",(x,APRON+y*.5,z),(.119,y,.123))
            beam("frame",(x,APRON+.09),(x-1.73,APRON+y+.811),.081,.06,z)
    rail(-4.794,4.784,LIGHT,3.245)
    rail(-4.802,-3.028,LIGHT,-5.014)
    rail(-2.993,4.802,LIGHT,-3.102)
    with assembly((4.789,0,0),yaw=pi*.5):
        rail(-3.246,3.121,LIGHT,0)
    with assembly((-4.811,0,0),yaw=pi*.5):
        rail(-3.246,5.013,LIGHT,0)
    for s in [-1,1]:
        tube("frame",(4.163*s,APRON,2.912),(4.163*s,LIGHT,.0+2.912),.097,n=9)
    tube("frame",(-4.094,APRON,-4.73),(-4.094,LIGHT,-4.73),.088,n=10)
    tube("frame",(4.184,APRON,-2.942),(4.184,LIGHT,-2.942),.09,n=8)


def keeper():
    with assembly((0,APRON,0)):
        for x in [-.712,.712]:
            pipe([(x,-.096,-1.842),(x,.406,-1.842),(x,.811,-2.178),(x,3.2,-2.178),
                  (x,3.451,-1.687),(x,3.451,.019)],.179,"jade")
            for y in [.379,1.26,1.709,2.259,3.096]:
                tube("rust",(x,y,-2.178),(x,y+.084,-2.178),.233,n=16)
            wheel_valve(x,1.462,-1.886,.321)
            pressure_gauge(x,2.116,-1.921,.153,x*.99)
        for x in [-.386,.386]:
            tube("marine",(x*.252,.468,-2.462),(x,2.84,-2.462),.106,n=14)
        box("frame",(0,1.386,-2.413),(.806,2.472,.61))
        box("teal",(0,1.421,-2.101),(.721,2.211,.093),.036)
        for j in range(3):
            pressure_gauge(0.,2.192-.323*j,-1.925,.126,.472-.875*j)
        for x in [-.205,0,.205]:
            tube("brass",(x,1.352,-2.057),(x,1.356,-1.97),.053)
            tube("bottle",(x,1.352,-1.977),(x,1.356,-1.942),.037)
        # Work light and a folded paper log on the night operator's desk.
        with assembly((-2.279,0.,.061),yaw=pi*.5):
            box("plank",(0,.801,-.056),(1.924,.103,.812),.024)
            for x in [-.792,.792]:
                for z in [-.281,.205]:
                    box("timber",(x,.361,z),(.092,.783,.092))
            box("timber",(.577,.479,-.078),(.527,.635,.563))
            for j in range(3):
                box("plank",(.587,.263+j*.193,.226),(.496,.174,.06))
                box("brass",(.587,.262+j*.193,.268),(.185,.041,.043))
            anglepoise(-.822,.857,-.206,"marine")
            books(.367,.854,-.228,["slate","wine","jade","plank"])
            with assembly((-.144,.867,.111),yaw=-.469,tilt=-pi*.5):
                page(13,.424,.316)
            with assembly((.599,.856,.124)):
                tube("ink",(0,0.,0),(0,.131,0),.069,n=14)
                tube("rust",(0,.125,0),(0,.147,0),.074,n=14)
                tube("ink",(0,.143,0),(0,.151,0),.053)
            with assembly((-.079,1.293,.134),yaw=.124):
                box("teal",(0,0,0),(.309,.137,.112),.022)
                box("paper",(0,.012,.058),(.264,.075,.009))
                box("ink",(0,.02,.063),(.198,.053,.006))
                for i in range(5):
                    box("chalk",(-.082+i*.043,.014,.072),(.006,.046,.006))
                tube("brass",(-.083,-.446,0),(-.083,0,0),.016)
        with assembly((-.221,.0,2.361),yaw=pi):
            box("marine",(0,.391,0),(1.779,.807,.787),.031)
            box("timber",(0,.814,0),(1.94,.086,.868))
            for i in [-1,1]:
                box("teal",(i*.421,.388,.404),(.818,.723,.029))
                box("frame",(i*.097,.536,.447),(.035,.158,.064))
            for j in range(3):
                box("paper",(.472+j*.094,1.018,-.053),(.093,.324,.162))
                box_label(9,.472+j*.094,1.016,.031,.091,.323)
            # Copper hard-hat with a hinged grille and a hose connector.
            with assembly((-.34,.86,.026),yaw=.166):
                for y,r,cap,r2 in [(0,.278,.086,.243),(.082,.207,.179,.167),
                                    (.16,.166,.259,.222),(.25,.222,.374,.217),
                                    (.37,.219,.478,.171),(.478,.171,.538,.081)]:
                    tube("brass",(0,y,0),(0,cap,0),r,r2,n=22)
                tube("rust",(0,.536,0),(0,.571,0),.096,n=18)
                for j in [-1,0,1]:
                    with assembly((0,.322,0),yaw=j*pi*.5):
                        tube("rust",(0,0,.156),(0,0,.243),.127,n=20)
                        tube("glass",(0,0,.239),(0,0,.253),.092,n=20)
                        ring(0,.0,.251,.099,.012,"brass")
                        for i in [-1,0,1]:
                            box("brass",(i*.047,0,.261),(.013,.159,.012))
            for j in range(5):
                ring(.314,1.25,.215-j*.026,.253,.023,"rubber")
        # Log charts and a mounted life ring under the side window.
        with assembly((-1.909,1.592,-1.908),yaw=pi*.25):
            frame(5,1.148,"frame")
        with assembly((1.812,1.166,1.812),yaw=-pi*.75):
            ring(0,.0,.141,.411,.097,"stripe")
            for j in range(4):
                a=j*pi*.5+.375
                box("milk",(.411*cos(a),.411*sin(a),.14),(.206,.216,.21),.043,roll=a)
            ring(.0,.0,.138,.56,.014,"paper")
        for s in [-1,1]:
            tube("frame",(s*.871,3.813,.238),(s*.871,3.347,.238),.03)
            tube("marine",(s*.871,3.132,.238),(s*.871,3.366,.238),.274,.121,n=20)
            tube("filament",(s*.871,3.094,.238),(s*.871,3.126,.238),.208,n=18)


def lantern_room():
    with assembly((0,LIGHT,0)):
        tube("rust",(0,-.219,0),(0,.117,0),1.489,n=36)
        tube("marine",(0,.117,0),(0,.806,0),1.213,.971,n=32)
        tube("iron",(0,.702,0),(0,.752,0),1.232,n=32)
        tube("zinc",(0,.748,0),(0,.804,0),1.099,n=32)
        for j in range(14):
            a0=j*tau/14
            with assembly((2.219*sin(a0),0,2.219*cos(a0)),yaw=a0):
                for x in [-.506,.506]:
                    tube("teal",(x,0,0),(x,3.352,0),.057,n=8)
                if j!=11:
                    box("marine",(0,.362,0),(1.058,.716,.124))
                    transom(.0,1.88,0,1.003,2.354,1,"teal","pane")
                box("milk",(0,3.12,0),(1.049,.219,.264))
                box("frame",(0,3.33,-.858),(.066,.145,2.703))
                tube("brass",(0,.485,-1.185),(0,.485,-.978),.076,n=10)
        tube("frame",(0,3.291,0),(0,3.54,0),2.863,n=28)
        tube("rust",(0,3.541,0),(0,4.777,0),2.841,.311,n=28)
        for i in range(14):
            with assembly((0,0,0),yaw=i*tau/14):
                tube("marine",(0,3.523,2.84),(0,4.761,.342),.046,n=8)
        tube("iron",(0,4.667,0),(0,5.036,0),.484,.354,n=20)
        tube("brass",(0,4.947,0),(0,5.668,0),.078)
        tube("rust",(0,5.626,0),(0,5.942,0),.188,.064)
        tube("iron",(0,5.116,0),(0,8.578,0),.039,n=10)
        for j in range(3):
            y=6.314+j*1.031
            tube("iron",(-.82,y,0),(.82,y,0),.036,n=8)
        tube("redlight",(0,8.453,0),(0,8.823,0),.116,n=12)
        for i in range(4):
            a=i*tau/4
            cable((0,6.461,0),(2.163*cos(a),3.718,2.163*sin(a)),.064,.017)
        # Manual gear lever, battery, bus ducts and main isolator.
        with assembly((.046,.0,1.581),yaw=pi):
            box("frame",(0,.472,0),(1.081,.964,.47),.031)
            box("marine",(0,.58,.251),(.899,.633,.06))
            for d in [-1,1]:
                box("zinc",(d*.362,.453,.284),(.093,.11,.059))
                pipe([(d*.362,.093,0),(d*.586,.093,0),(d*.636,.093,.146),(d*.637,.093,.997)],.06,"rubber")
            box("rust",(0,1.051,0),(1.133,.254,.578),.043,tilt=-.246)
            for j in range(5):
                x=-.421+j*.21
                tube("brass",(x,1.093,0),(x,1.209,0),.064,n=10)
                tube("filament" if j==4 else "ink",(x,1.211,0),(x,1.236,0),.046,n=10)
            pressure_gauge(-.343,1.243,.143,.143,.13)


def fresnel():
    # Opposed stepped lens panels, suspended clear of the stationary drum.
    for d in [-1,1]:
        with assembly((0,0,0),yaw=pi if d<0 else 0):
            for j in range(-7,8):
                y=j*.101
                z=.798+.117*cos(y*1.461)
                for k in range(9):
                    a=(k-4)*.153
                    with assembly((sin(a)*z,y,cos(a)*z),yaw=a):
                        box("pane",(.0,0,.0),(.154,.111,.093),.009,tilt=y*.774)
                        box("zinc",(.0,.044,.036),(.151,.009,.011),0.)
            for s in [-1,1]:
                box("brass",(s*.551,.0,.646),(.062,1.696,.077))
                tube("frame",(.0,s*.089,0),(s*.776,s*.686,.486),.044,n=10)
                box("oxide",(.0,s*.763,.511),(1.549,.061,.492))
    for s in [-1,1]:
        tube("brass",(0,s*.794,0),(0,s*.863,0),1.112,n=32)
        tube("zinc",(0,s*.852,0),(0,s*.887,0),.904,n=32)
        tube("marine",(s*.839,-.778,.0),(s*.839,.778,.0),.152,n=14)
        tube("iron",(.0,s*.709,.0),(.0,s*.429,.0),.221,.114,n=16)
    tube("filament",(0,-.409,0),(0,.409,0),.197,n=18)
    for i in range(46):
        a=i*tau/46
        box("rust",(sin(a)*1.072,-.834,cos(a)*1.072),(.077,.111,.148),.004,yaw=a+.077)
