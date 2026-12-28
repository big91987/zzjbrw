"""Machining bench for the motor shed and the enamel specialist's upper room."""

from math import cos, pi, sin, tau

from architecture import cable, pipe
from fittings import anglepoise, bolts, books, pressure_gauge, ring, wheel_valve
from letterpress import frame, label, page
from mesh_parts import assembly, box, plate, tube, turned
from roundhouse import LOFT, WING
from town_materials import save


def handwheel(x, y, z, radius, start):
    with assembly((x, y, z), roll=start):
        turned("zinc",[(-.012,radius-.015),(-.024,radius),(.0,radius+.01),(.013,radius),
                        (.008,radius-.015)],26)
        for j in range(3):
            a=tau*j/3
            tube("iron",(0,0,-.046),(radius*cos(a),radius*sin(a),0),.012,n=9)
        tube("iron",(0,0,-.167),(0,0,-.006),.032,n=14)
        tube("ink",(radius,.0,.0),(radius,0,.109),.014,.022,n=11)


def lathe():
    for x in [-.815,.773]:
        box("iron",(x,.07,0),(.714,.138,.741),.029)
        box("jade",(x,.427,.0),(.63,.679,.65),.034)
        box("marine",(x,.423,.329),(.557,.582,.043),.021)
        box("iron",(x,.638,.369),(.174,.021,.056))
        for j in range(6):
            box("ink",(x,.174+.041*j,.363),(.386,.017,.034),.003,tilt=.332)
    box("jade",(0,.773,.0),(2.526,.083,.833),.036)
    box("ink",(0,.802,0),(2.49,.036,.722),.007)
    box("marine",(0,.899,0),(2.318,.182,.513),.012)
    for z in [-.192,.194]:
        box("zinc",(0,1.011,z),(2.346,.072,.091),.011)
    box("jade",(-.896,1.201,-.04),(.632,.738,.697),.048)
    box("marine",(-.899,1.244,.322),(.526,.552,.061),.032)
    box("ink",(-.899,1.453,.357),(.33,.082,.018))
    for i in range(3):
        y=1.346-i*.151
        for j in range(2):
            x=-1.047+.299*j
            tube("zinc",(x,y,.341),(x,y,.387),.055,n=16)
            end=(x+sin(i*2.78+j)*.094,y+.046,.474)
            tube("iron",(x,y,.366),end,.013,n=10)
            tube("stripe" if i==2 else "ink",end,(*end[:2],.491),.027,n=11)
    # Chuck, new shaft, tailstock and a three-axis travelling saddle.
    for m,x1,x2,r in [
        ("iron",-.583,-.478,.151),("zinc",-.487,-.345,.191),("ink",-.356,-.317,.143),
        ("zinc",-.319,.569,.069),("brass",-.22,-.109,.108),("iron",.499,.681,.084),
        ("zinc",.618,.811,.117),("jade",.764,1.026,.161),("iron",1.018,1.198,.031)]:
        tube(m,(x1,1.293,.0),(x2,1.293,.0),r,n=32,bevel=.004)
    for i in range(3):
        with assembly((-.299,1.293,0),tilt=tau*i/3):
            box("iron",(0,.102,0),(.069,.133,.054))
            for j in range(3):
                box("zinc",(.031,.073+.032*j,0),(.038,.014,.058),.002)
    box("teal",(.893,1.169,0),(.314,.31,.463),.029)
    with assembly((1.121,1.293,0),yaw=pi*.5):handwheel(0,0,.081,.123,.561)
    for h in [.854,.953]:
        tube("zinc",(-.59,h,.31),(1.143,h,.31),.027,n=18)
    for i in range(48):
        x=-.589+.0356*i
        tube("iron",(x,.953,.31),(x+.009,.953,.31),.03,n=14)
    box("teal",(.147,.996,.288),(.523,.327,.248),.02)
    box("ink",(.153,1.068,.159),(.552,.069,.628))
    box("zinc",(.15,1.137,.168),(.309,.073,.334))
    box("iron",(.15,1.226,.171),(.18,.139,.154))
    box("zinc",(.034,1.233,.103),(.22,.036,.036))
    for x in [.09,.211]:
        tube("brass",(x,1.263,.17),(x,1.317,.17),.019,n=6)
    handwheel(.121,.898,.491,.114,2.184)
    handwheel(.146,1.127,.551,.066,4.214)
    handwheel(.397,1.017,.453,.047,.184)
    pipe([(-.672,.946,-.295),(-.669,1.638,-.306),(-.54,1.707,-.306),
          (-.417,1.637,-.286),(-.334,1.392,.004)],.027,"rubber")
    tube("brass",(-.342,1.443,-.059),(-.318,1.362,.038),.031,.013,n=12)
    anglepoise(-.972,1.573,-.14,"bone")
    for sign in [-1,1]:
        box("iron",(sign*1.197,1.568,-.362),(.059,1.626,.04))
        box("iron",(sign*1.197,2.387,-.093),(.063,.059,.646))
    box("iron",(0,2.377,.113),(2.534,.123,.262))
    for z in [.047,.163]:
        tube("light",(-1.076,2.331,z),(1.076,2.331,z),.037,n=14)


def hub():
    turned("rubber",[(-.093,.223),(-.094,.293),(-.064,.328),(-.043,.341),(.048,.341),
                     (.093,.298),(.091,.217),(.064,.216)],42)
    for i in range(34):
        with assembly((0,0,0),roll=tau*i/34):
            for s in [-1,1]:
                box("ink",(0,.342,.046*s),(.026,.011,.089),0,yaw=.412*s)
    turned("zinc",[(-.09,.193),(-.088,.222),(.092,.222),(.092,.193),(.014,.191)],40)
    tube("iron",(0,0,-.101),(0,0,.12),.054,n=24)
    for i in range(24):
        a=tau*i/24
        tube("zinc",(.052*cos(a),.052*sin(a),(-1)**i*.057),
             (.207*cos(a+.451),.207*sin(a+.451),(-1)**i*.043),.005,n=6)
    turned("iron",[(.104,.052),(.104,.127),(.118,.127),(.117,.052)],32)
    bolts(0,0,.116,.086,8,.009,.017)


def cans(x,y,z,mat,opened=False):
    tube(mat,(x,y,z),(x,y+.231,z),.124,n=24)
    for depth in [.0,.219]:
        tube("zinc",(x,y+depth,z),(x,y+depth+.014,z),.131,n=24)
    if opened:
        tube("ink",(x,y+.231,z),(x,y+.234,z),.12,n=23)
        tube(mat,(x,y+.234,z),(x,y+.237,z),.116,n=23)
        box("boards",(x+.041,y+.291,z),(.035,.289,.01),.0,roll=.29)
        box(mat,(x+.049,y+.264,z),(.038,.069,.013),.0,roll=.29)
    else:tube(mat,(x,y+.228,z),(x,y+.242,z),.111,n=21)
    label(15,x,y+.04,z,.126,.147,sin(x*5.762+13.19*z)*2.116,arc=1.483)
    with assembly((x,y+.127,z),tilt=.797 if opened else .243):
        for i in range(12):
            a=pi*i/12
            b=a+pi/12
            tube("iron",(.138*cos(a),-.139*sin(a),0),(.138*cos(b),-.139*sin(b),0),.005,n=6)


def shelves(width,h,depth,n=3):
    for x in [-width*.47,width*.47]:
        for z in [-depth*.402,depth*.402]:box("iron",(x,h*.5,z),(.043,h,.045))
    for i in range(n+1):
        box("timber",(0,h/n*i+.053,0),(width,.061,depth))
        box("zinc",(0,h/n*i+.049,depth*.5),(width,.039,.021))


def bike_bay():
    with assembly((0,.127,-3.646)):lathe()
    with assembly((-1.497,.128,0),yaw=pi*.5):
        for i in range(4):
            x=.871*i-1.057
            box("iron",(x,1.703,.108),(.081,.223,.22))
            tube("brass",(x,1.676,.046),(x,1.676,.26),.039,n=12)
            with assembly((x,1.674,.218),roll=i*.323):hub()
        box("jade",(-1.689,1.671,.087),(.247,.469,.154),.024)
        pipe([(-1.687,2.863,.026),(-1.687,1.838,.089)],.021,"iron")
        for z in [.03,.183]:
            tube("oxide",(-2.566,2.493,z),(3.914,2.493,z),.05,n=12)
        box("frame",(.231,2.287,.06),(3.966,.071,.305))
        for j in range(8):cans(-1.328+j*.385,2.321,.112,"bottle" if j%3==0 else "oxide")
    with assembly((1.383,.128,1.978),yaw=-pi*.5):
        shelves(2.811,1.472,.399)
        for r in range(3):
            for i in range(7):
                x=-1.106+i*.359
                if (r+i)%5==2:continue
                if r==1:
                    y=.574
                    tube("brass",(x,y,0),(x,y+.288,0),.107,n=16)
                    for j in range(4):
                        tube("rubber",(x,y+.151+.035*j,0),(x,y+.163+.035*j,0),.109,n=17)
                else:cans(x,.084+r*.491,.0,"teal" if i%4 else "ink")
        for j in range(2):
            with assembly((-.739+j*1.342,1.614,0)):
                tube("iron",(-.474,.0,0),(.474,.0,0),.066,n=18)
                for k in range(3):
                    tube("zinc",(-.342+k*.303,0,0),(-.212+k*.303,0,0),.12,n=18)
    with assembly((1.449,.136,-2.05),yaw=-pi*.5):
        ring(.0,1.029,.0,.372,.026,"rubber",7,.047)
        box("teal",(0,1.554,.0),(.487,.282,.303),.028)
        for x in [-.119,.119]:
            pressure_gauge(x,1.606,.195,.088,x*5.)
        pipe([(-.288,.736,.119),(-.324,.196,.108),(-.437,.073,.219),(-.687,.047,.148)],.026,"rubber")
    for x in [-1.189,1.189]:
        for z in [2.231,-1.474]:
            tube("iron",(x,2.67,z),(x,3.171,z),.013,n=8)
    for z in [2.231,-1.474]:
        box("marine",(0,2.714,z),(2.562,.091,.173))
        box("light",(0,2.657,z),(2.188,.031,.113),.005)


def spray_gun(x,y,z):
    with assembly((x,y,z)):
        box("jade",(0,-.065,0),(.061,.143,.045),.018,roll=-.278)
        tube("ink",(-.006,-.006,0),(.199,.0,0),.039,.031,n=17)
        tube("brass",(.199,.0,0),(.238,.0,0),.045,.016,n=17)
        tube("zinc",(.119,0,0),(.119,.048,0),.016,n=12)
        tube("bone",(.119,.043,0),(.119,.197,0),.035,.079,n=24)
        tube("zinc",(.119,.186,0),(.119,.207,0),.085,n=19)
        tube("iron",(.102,-.018,.0),(.059,-.091,.0),.011,n=7)
        tube("brass",(-.017,-.117,.0),(-.017,-.174,.0),.016,n=11)


def mixing():
    with assembly((0,LOFT,-3.59)):
        for x in [-1.03,1.03]:
            box("ink",(x,.413,.041),(.502,.804,.687),.04)
            for i in range(4):
                y=.136+i*.184
                box("teal",(x,y,.386),(.458,.167,.066))
                box("iron",(x,y+.031,.427),(.254,.026,.047))
        box("timber",(0,.866,0),(2.775,.118,.971),.018)
        box("zinc",(0,.932,.0),(2.711,.026,.899))
        # A rack of steel armour coupons, each clamped at the same angle.
        for j in range(6):
            x=(j-2.5)*.339
            with assembly((x,1.444,-.301),tilt=-.213):
                box("ink",(0,0,0),(.312,.509,.047),.012)
                for dx in [-.124,.124]:
                    tube("brass",(dx,.178,.05),(dx,.178,.073),.015,n=7)
        for side in [-1,1]:
            box("iron",(side*1.221,1.368,-.254),(.066,.863,.076))
            box("iron",(0,1.47+side*.206,-.384),(2.481,.053,.06))
        for i,mat in enumerate(["stripe","bottle","ochre","marine","bone","ink"]):
            cans(-.854+i*.339,.948,.057,mat,i==2)
        for x in [1.113,-1.113]:
            anglepoise(x,.946,-.195,"teal")
        with assembly((.679,.945,.284),yaw=.028,tilt=-pi*.5):
            page(13,.34,.207,.0011)
    with assembly((-1.236,LOFT,.511),yaw=pi/2):
        box("zinc",(0,.931,.0),(3.232,.113,.692))
        for x in [-1.366,1.366]:
            box("teal",(x,.431,.0),(.281,.942,.577),.021)
        box("ink",(-.721,1.409,-.061),(1.402,.806,.188))
        for i in range(4):
            x=-1.271+i*.327
            spray_gun(x,1.421,.092)
            ring(x,1.186,.071,.068,.009,"rubber",7,.014)
        for i,color in enumerate(["slate","bone","marine"]):
            with assembly((.416,1.01+.086*i,.062),yaw=sin(i*1.17)*.156):
                plate(color,[(.0,.332,-.21,.213,.041),(.067,.331,-.208,.211,.04)],.009)
        box("jade",(1.129,1.192,0),(.312,.418,.48),.043)
        pressure_gauge(1.128,1.232,.294,.106,.813)
        cable((1.199,1.133,.227),(.891,.897,.118),.377,.021)
        for i in range(3):
            box("frame",(-.276,1.911+i*.192,-.109),(2.882,.07,.331),tilt=.127)
    # Curved-window drawing desk, instrument box and a dog-eared manual.
    with assembly((0,LOFT,4.176),yaw=pi):
        box("boards",(0,.862,.0),(2.46,.101,.973))
        for x in [-1.052,1.054]:
            for z in [-.369,.393]:
                box("timber",(x,.427,z),(.098,.866,.098))
        with assembly((.0,.938,.016),tilt=-1.39):
            box("timber",(0,0,-.021),(1.104,.788,.047))
            page(12,.976,.736)
            tube("brass",(-.513,.323,.017),(.533,.323,.017),.013,n=8)
            box("iron",(-.119,-.183,.021),(.541,.031,.011),roll=.477)
        books(.857,.912,.129,["oxide","ink","jade","book"])
        anglepoise(-.793,.917,.016,"stripe")
        tube("bone",(.571,.922,.211),(.571,1.077,.211),.061,n=16)
        ring(.632,1.003,.211,.044,.009,"bone")
    with assembly((1.097,LOFT,.394),yaw=-pi*.5):
        shelves(1.271,1.379,.517)
        for i in range(3):
            books(-.222,.086+.464*i,0,["oxide","slate","book","ink"])
            box("jade",(.216,.247+i*.462,0),(.36,.337,.43),.024)
            box("paper",(.215,.27+i*.462,.216),(.176,.101,.014),.0)
    with assembly((1.417,LOFT+1.894,-.26),yaw=-pi*.5):frame(10,.481)
    for z in [-2.04,2.678]:
        tube("iron",(0,2.41+LOFT,z),(0,2.943+LOFT,z),.014,n=9)
        tube("ink",(0,2.43+LOFT,z),(0,2.32+LOFT,z),.086,.21,n=22)
        tube("light",(0,2.34+LOFT,z),(0,2.312+LOFT,z),.166,n=24)


def fit_out():
    with assembly(WING):
        bike_bay()
        mixing()
    save("motor_tools")
    # Each sample receives the same shader as its corresponding tank finish.
    box("milk",(0,.0,.022),(.293,.474,.069),.026)
    save("coat_sample")
