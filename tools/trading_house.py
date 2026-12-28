"""The east caravan's accounting room and the stone stair over the arcade."""

from math import cos, pi, sin, tau
from random import Random

from architecture import arch, cable, facade, pipe, transom, veranda
from caravan import pitcher
from fittings import anglepoise, books, ring
from letterpress import frame, hanging, mat, page
from mesh_parts import assembly, beam, box, panel, plate, tube, turned
from town_materials import save

STOREY=4.838
TABLE=(-3.578,STOREY,1.274)


def staircase():
    # West flight in thick sun-baked brick, braced by three open arches.
    start=8.131
    end=-.061
    run=start-end
    n=26
    rise=STOREY-.01
    with assembly((-8.867,.0,start),yaw=pi/2):
        for j in range(n):
            x=(j+.5)*run/n
            h=(j+1)*rise/n
            box("sand",(x,h-.163,.0),(run/n+.011,.321,1.996),.007)
            box("mosaic",(x,h-.021,0),(run/n+.014,.051,2.047),.004)
            box("teal",(x-run/n*.46,h-.052,0),(.054,.077,2.067))
        for z in [-.928,.928]:
            panel("clay",[(0,-.238),(run,STOREY-.233),(run,STOREY+.341),(0,.481)],z,.214)
            beam("sand",(0,.487),(run,STOREY+.357),.138,.234,z)
            beam("timber",(0,.987),(run,STOREY+.908),.083,.091,z)
            for j in range(n+1):
                x=j*run/n
                h=x*rise/run
                box("iron",(x,.683+h,z),(.044,.549,.044),.003)
                if j%5==0:
                    tube("brass",(x,.639+h,z),(x,.821+h,z),.061,.034,n=10)
        # Treads stand on a raked stone diaphragm, no hidden boxes in the arches.
        beam("plaster",(.013,-.132),(run,STOREY-.17),.214,1.899,0)
        panel("clay",[(0,-.287),(1.889,-.287),(1.889,.969),(.0,-.034)],0,1.889)
        for i,(a,b) in enumerate([(1.819,3.441),(3.894,5.647),(6.127,7.966)]):
            h=a*rise/run-.121
            box("clay",(a-.225,.5*h-.071,0),(.501,h+.22,1.843),.025)
            arch(a,b,h-.514,.422,h+.109,0,1.731,"clay","sand")
            panel("clay",[(a,h+.081),(b,h+.081),(b,b*rise/run-.062)],0,1.71)
            box("teal",(a-.21,h-.518,.0),(.621,.129,2.055),.007)
        box("clay",(8.214,2.311,0),(.507,4.739,1.841))
    box("sand",(-8.188,4.671,-1.039),(3.516,.338,1.996))
    box("mosaic",(-8.188,4.828,-1.039),(3.46,.019,1.936))
    veranda(-9.852,-6.673,4.827,-1.957,"timber")
    with assembly((-9.833,4.83,-1.061),yaw=pi/2):veranda(-1.027,1.068,0,0,"timber")
    for x in [-9.661,-7.447]:
        box("clay",(x,2.283,-1.683),(.512,4.782,.555))
        for y in [.334,3.617,4.527]:
            box("sand",(x,y,-1.68),(.644,.204,.713))
    for j in range(4):
        z=5.07-j*1.883
        xx=-10.109
        y=.598*(start-z)+2.551
        tube("timber",(xx,-.263,z),(xx,y+.196,z),.095,n=10)
        tube("timber",(xx,y,z),(xx+2.676,y,z),.071,n=10)
        tube("timber",(xx,y-1.361,z),(xx+1.227,y,z),.049,n=9)
        if j:
            for s in [0,1]:
                tube("timber",(xx+2.492*s,y,z),(xx+2.492*s,y-1.129,z+1.881),.066,n=9)
            for i in range(12):
                u=i/12
                tube("plank",(xx-.117,y-1.126*u+.109,z+1.883*u),
                    (xx+2.672+.119*sin(i),y-1.13*u+.078,z+1.887*u),.055,n=7)
    # Sheltered oil vessels and a pair of worn packing sleds.
    for i in range(3):
        with assembly((-8.959-.246*(i%2),.0,3.861-.757*i),yaw=i*.726):
            pitcher("teal" if i==1 else "clay",.783+.105*i)
    for j in [0,1]:
        with assembly((-8.33,.21+j*.51,.956),yaw=.155-.227*j):
            box("frame",(0,.0,.0),(1.453,.427,.944),.03)
            for z in [-.253,.253]:box("iron",(0,.0,z),(1.478,.446,.056))
            box("ochre",(-.736,.0,.0),(.029,.148,.348))
    # Arcade landing. Both the counting-room door and the terrace have a sill.
    for x in [-1.942,-.048]:
        box("timber",(x,6.058,4.171),(.129,2.526,.487))
    box("timber",(-.987,7.35,4.164),(2.047,.174,.562))
    box("mosaic",(-.987,4.863,4.816),(2.096,.082,.857))
    with assembly((-6.644,STOREY,-.791),yaw=-pi/2):
        for x in [-.888,.888]:
            box("timber",(x,1.262,.0),(.147,2.649,.584))
        box("teal",(0,2.608,.0),(1.984,.147,.582))
        for x in [-.878,.878]:
            box("brass",(x,.239,.037),(.169,.482,.629))
    # A cracked tile base and the scale trays rescue the main counter from
    # the appearance of a closed warehouse.
    for s in [-1,1]:
        for x in [s*2.171,s*6.496]:
            for y in [.786,2.796]:
                tube("mosaic",(x,y-.137,7.953),(x,y+.137,7.953),.373,n=8)
            for k in range(8):
                with assembly((x,0,7.953),yaw=(k+.5)*pi/4):
                    box("jade",(0,2.791,.348),(.082,.082,.036),0,roll=pi/4)
        for j in range(2):
            x=s*(2.088+.568*j)
            z=-.993
            tube("brass",(x,1.142,z),(x,1.24,z),.101,.069,n=15)
            tube("clay",(x,1.235,z),(x,1.3,z),.066,.159,n=16)
            for q in range(6):
                at=(x+.064*cos(q*1.13),1.301+q*.008,z+.044*sin(q))
                tube("brass",at,(at[0],at[1]+.013,at[2]),.035,n=10)


def base():
    staircase()
    # Narrow polished coping around the building's uncovered east wing.
    for s in [-1,1]:
        box("sand",(s*6.799,5.059,-3.348),(.311,.413,3.154))
        box("slab",(s*6.799,5.296,-3.348),(.351,.124,3.204))
    box("sand",(0,5.041,-4.894),(13.974,.462,.32))
    box("slab",(0,5.281,-4.894),(14.011,.139,.376))


def map_case():
    with assembly(TABLE):
        for a in range(4):
            with assembly((.0,.0,.0),yaw=a*pi/2):
                x=1.291
                for y,h,r,tone in [(.0,.144,.171,"timber"),(.141,.061,.185,"brass"),(.19,.135,.137,"plank"),
                              (.304,.272,.106,"timber"),(.559,.091,.129,"jade"),(.638,.083,.181,"frame")]:
                    tube(tone,(x,y,x),(x,y+h,x),r,n=8)
                box("timber",(0,.271,x),(2.62,.134,.123))
                box("timber",(0,.773,x),(2.732,.249,.181))
                box("brass",(0,.856,x+.092),(2.719,.037,.039))
                for i in range(18):
                    box("jade",((i-8.5)*.131,.762,x+.103),(.069,.074,.023),.001,roll=pi/4)
        plate("plank",[(.832,1.471,-1.471,1.471,.103),(.917,1.521,-1.521,1.521,.082),
                     (.994,1.521,-1.521,1.521,.082),(1.043,1.446,-1.446,1.446,.067)],.013)
        box("ink",(0,1.043,0),(2.767,.009,2.767),0)
        for j in range(4):
            with assembly((0,0,0),yaw=j*pi/2):
                box("jade",(0,1.066,1.434),(2.89,.136,.104))
                box("brass",(0,1.128,1.403),(2.846,.026,.071),.004)
                box("timber",(0,1.139,1.445),(2.879,.026,.041))
                for i in range(65):
                    w=.051 if i%8==0 else (.032 if i%4==0 else .018)
                    box("ink",((i-32)*.0425,1.142,1.413-w*.5),(.004,.003,w),0)
                tube("frame",(1.414,.951,1.414),(1.414,1.168,1.414),.099,n=16)
                tube("brass",(1.414,1.168,1.414),(1.414,1.179,1.414),.084,n=16)
                tube("ink",(1.414,1.179,1.414),(1.414,1.187,1.414),.042,n=8)
        # Compass rose on the north rail.
        tube("jade",(0,1.037,-1.441),(0,1.173,-1.441),.171,n=24)
        tube("brass",(0,1.173,-1.441),(0,1.181,-1.441),.146,n=24)
        tube("ink",(0,1.181,-1.441),(0,1.19,-1.441),.136,n=24)
        with assembly((0,1.192,-1.441),tilt=-pi/2):
            for j in range(8):
                r=.181 if j==0 else (.119 if j%2==0 else .079)
                with assembly((0,0,0),roll=j*pi/4):
                    panel("stripe" if j==0 else "paper",[(-.024,.013),(.0,r),(.024,.013)],.0,.006)
            tube("brass",(0,0,-.005),(0,0,.008),.031,n=10)
    # The light is to one side so no fitting can block a close inspection.
    for x in [-5.956,-1.246]:
        box("timber",(x,7.879,.953),(.187,.274,5.919))
        for z in [-.662,3.464]:
            beam("timber",(x-.546,7.761),(x-.019,7.468),.099,.122,z)
            tube("brass",(x,7.811,z),(x,7.236,z),.023,n=7)
            tube("frame",(x,7.249,z),(x,7.018,z),.093,.269,n=9)
            tube("filament",(x,7.044,z),(x,6.919,z),.133,.073,n=11)


def abacus():
    rng=Random(46)
    with assembly((0,.043,0),tilt=.176):
        for x in [-.385,.385]:
            box("timber",(x,0,0),(.041,.092,.514))
        for z in [-.234,-.102,.234]:
            box("timber",(0,0,z),(.774,.091,.036))
        for j in range(12):
            x=(j-5.5)*.058
            tube("brass",(x,0,-.249),(x,0,.231),.007,n=7)
            n=rng.randrange(6)
            for k in range(6):
                z=rng.choice([-.194,-.143]) if k==5 else (-.064+.039*k+.093*(k>=n))
                tone="jade" if j%4 else "oxide"
                tube(tone,(x,0,z-.019),(x,0,z+.0),.017,.028,n=9)
                tube(tone,(x,0,z),(x,0,z+.019),.028,.017,n=9)


def balance():
    # A portable beam scale. The empty pan rides above the pan of coin.
    tube("frame",(0,0,0),(0,.061,0),.18,.149,n=20)
    tube("brass",(0,.041,0),(0,.786,0),.029,n=12)
    tube("zinc",(0,.692,-.038),(0,.692,.047),.068,n=12)
    beam("brass",(-.381,.736),(.381,.648),.028,.038,.0)
    for i in range(7):
        tube("brass",(0,.376+i*.027,0),(0,.394+i*.027,0),.044,n=14)
    for s in [-1,1]:
        with assembly((s*.368,.693-.042*s,0)):
            for j in range(3):
                a=j*tau/3
                tube("brass",(0,0,0),(.173*cos(a),-.433,.173*sin(a)),.006,n=6)
            tube("brass",(0,-.478,0),(0,-.431,0),.073,.176,n=23)
            tube("iron",(0,-.433,0),(0,-.426,0),.152,n=22)
            if s>0:
                for j in range(17):
                    x=.071*sin(j*3.911)
                    z=.079*cos(j*2.37)
                    tube("brass",(x,-.424+.0025*j,z),(x,-.41+.0025*j,z),.031,n=13)


def strongbox():
    # Bolts, live hinges and a handwheel on an open safe.
    box("ink",(0,.126,.0),(1.257,.253,1.127),.046)
    box("ink",(0,1.186,-.49),(1.218,1.981,.213),.028)
    box("jade",(0,2.159,.0),(1.215,.167,1.136),.026)
    for x in [-.557,.557]:
        box("jade",(x,1.179,0),(.116,1.933,1.13),.033)
        box("brass",(x,1.179,.563),(.026,1.879,.015),.004)
        for j in range(5):
            tube("iron",(x,.471+j*.349,.555),(x,.471+j*.349,.578),.037,n=9)
    for y in [.655,1.099,1.532]:
        box("iron",(0,y,.03),(1.078,.056,.938))
    for j in range(3):
        x=(j-1)*.304
        for i in range([5,4,3][j]):
            with assembly((x,.716+i*.072,.131),yaw=.071*sin(i*2.36+j*4.257)):
                box("paper",(0,0,0),(.267,.067,.422),.007)
                box("teal",(0,0,0),(.281,.069,.128),.003)
        for i in range(4-j):
            box("brass",(x,1.178+.097*i,.14),(.221,.093,.39),.014)
    for k in range(4):
        box("frame",((k-1.5)*.234,1.798,.036),(.224,.349,.658))
        box("paper",((k-1.5)*.234,1.818,.373),(.137,.11,.021),.002)
    with assembly((.594,.0,.572),yaw=1.967):
        box("teal",(-.548,1.159,.0),(1.162,1.89,.143),.035)
        box("iron",(-.541,1.174,-.106),(.893,1.713,.094))
        for i in range(5):
            tube("zinc",(-1.214,.434+i*.361,-.111),(-.789,.434+i*.361,-.111),.064,n=10)
        for y in [.573,1.781]:
            tube("brass",(.0,y-.206,.0),(.0,y+.206,.0),.081,n=13)
        for y in [.742,1.681]:
            box("frame",(-.516,y,-.149),(.338,.398,.102),.021)
        tube("zinc",(-.577,1.262,-.19),(-.577,1.262,.219),.112,n=17)
        ring(-.577,1.262,.221,.281,.026,"brass")
        for j in range(4):
            a=j*pi/2
            tube("brass",(-.577,1.262,.219),(-.577+.28*cos(a),1.262+.28*sin(a),.219),.031,n=9)


def offices():
    map_case()
    with assembly((1.891,STOREY,.312),yaw=-.093):mat(5,3.464,3.342)
    with assembly((3.27,STOREY,-.799),yaw=-.251):strongbox()
    with assembly((1.822,STOREY,1.947),yaw=pi-.143):
        for x in [-1.167,1.167]:
            box("timber",(x,.479,0),(.454,.94,1.051),.022)
            for i in range(4):
                box("plank",(x,.174+.211*i,.54),(.414,.182,.052))
                box("brass",(x,.184+.211*i,.571),(.178,.051,.027))
        box("timber",(0,.974,0),(3.02,.108,1.238),.022)
        box("quilt",(0,1.032,.01),(2.906,.012,1.116),.003)
        with assembly((.126,1.064,.066),yaw=.104):abacus()
        with assembly((-.802,1.044,-.132),yaw=-.32):balance()
        with assembly((.959,1.043,.069),tilt=-pi/2,yaw=-.149):page(13,.517,.698)
        tube("brass",(.856,1.058,-.068),(1.074,1.06,.099),.012,n=9)
        tube("ink",(.879,1.057,-.047),(1.016,1.059,.06),.014,n=9)
        anglepoise(1.219,1.044,-.361,"jade")
        books(-1.196,1.043,.347,["wine","book"])
        for j in range(4):
            tube("brass",(-.801+j*.076,1.041,.273),(-.801+j*.076,1.074+.03*j,.273),.037,n=15)
    with assembly((-.811,STOREY,-1.429)):
        box("timber",(0,1.333,0),(2.696,2.673,.181))
        for x in [-1.271,.0,1.271]:
            box("timber",(x,1.313,.138),(.098,2.706,.402))
        rng=Random(246)
        for k in range(7):
            y=.15+k*.405
            box("plank",(0,y,.139),(2.62,.053,.478))
            for s in [-1,1]:
                for j in range(rng.randint(5,11)):
                    x=s*(.118+j*.097)
                    height=rng.uniform(.241,.352)
                    with assembly((x,y+.024,.197),yaw=rng.uniform(-.145,.119)):
                        box("paper",(0,height*.5,0),(.065,height-.016,.198))
                        box(rng.choice(["book","marine","plank","frame","wine","jade"]),
                            (0,height*.5,.106),(.081,height,.033),.005)
                        box("brass",(0,height*.19,.129),(.071,.019,.011),.0)
                        box("canvas",(0,height*.72,.129),(.062,.046,.011),.004)
        for i in range(3):
            with assembly((2.163+i*.674,1.838,-.187),roll=.04*cos(i*8.)):
                frame([6,7,9][i],.471,"frame")
    for x in [-4.42,2.199]:
        # Intake screens under the two windcatchers.
        box("ink",(x,8.176,.316),(1.882,.147,1.528))
        for i in range(14):
            box("plank",(x+.132*(i-6.5),8.091,.316),(.047,.111,1.527),.006,roll=.167)
    save("counting_room")


def chart_pin():
    tube("brass",(0,-.043,0),(0,.139,0),.008,n=8)
    tube("frame",(0,.004,0),(0,.039,0),.042,.014,n=14)
    tube("brass",(0,.035,0),(0,.05,0),.018,.012,n=9)
    tube("brass",(0,.129,0),(0,.163,0),.011,.022,n=12)
    tube("brass",(0,.16,0),(0,.176,0),.021,.008,n=12)
    for i in range(6):
        x=.011+i*.017
        v=.013*sin(i*1.09)
        h=.042 if i<3 else .042-.009*(i-2)
        box("stripe",(x,.112+v*.281,v),(.024,h,.006),0,yaw=-.67*cos(i*1.09))
    save("route_pin")
