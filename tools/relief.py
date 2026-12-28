"""Display windows, communal food line and a former music salon."""
from math import sin, cos, pi, tau, hypot, atan2
from random import Random

from architecture import pipe, cable
from fittings import anglepoise, books, wheel_valve
from letterpress import box_label, frame, hanging, label, mat, page
from mesh_parts import assembly, box, tube, loft, panel, fabric, beam
from residence import camp_bed, table, trunk
from roadhouse import porcelain
from ruins import fall, concrete

def tailor_dummy(x,z,tint,angle):
    with assembly((x,.726,z),yaw=angle):
        tube("brass",(0,0,0),(0,.061,0),.269,.163,n=20)
        tube("timber",(0,.061,0),(0,1.826,0),.035,n=12)
        tube("brass",(0,1.784,0),(0,1.862,0),.058,.041)
        body=[(.781,.212,.146),(.999,.194,.142),(1.194,.139,.109),(1.467,.219,.129),(1.538,.214,.114),(1.604,.071,.066),(1.733,.069,.065)]
        loft("cloth",[[(rx*cos(i*tau/20),y,rz*sin(i*tau/20)) for i in range(20)] for y,rx,rz in body],smooth=True)
        skirt=[(.23,.454,.377),(.49,.404,.334),(.976,.241,.183),(1.133,.171,.132),(1.238,.158,.119),(1.431,.223,.148),(1.512,.227,.139)]
        def dress(i,h,rx,rz):
            a=tau*i/42
            f=(1.+.064*cos(13.*a+.57*h)*max(0.,1.14-h))
            return (rx*f*cos(a),h+.04*sin(3*a)*max(0.,1.13-h),rz*f*sin(a))
        loft(tint,[[dress(i,*r) for i in range(42)] for r in skirt],smooth=True)
        tube("wine",(.0,1.162,.0),(.0,1.235,.0),.177,.165,n=24)
        box("brass",(0,1.21,.171),(.084,.066,.019),.006)
        for d in [-1,1]:
            pipe([(d*.211,1.424,.063),(d*.236,1.553,-.013),(d*.126,1.562,-.066)],.021,tint)

def dress_window():
    for x,t,yaw in [(-3.299,"marine",.578),(-2.042,"oxide",.081),(-1.13,"quilt",-.606)]:
        tailor_dummy(x,13.143,t,yaw)
    with assembly((-6.891,.726,12.983),yaw=.129):
        mat(0,3.177,1.337)
        for i in range(3):
            trunk(i*.84-.873,.02,.066,["wine","quilt","timber"][i])
        trunk(.31,.328,.062,"ink")
        trunk(-.123,.636,.039,"oxide")
    for x in [-12.232,-10.676]:
        with assembly((x,.722,12.968),yaw=-.348):
            tube("jade",(0,0,0),(0,.448,0),.451,n=24)
            tube("brass",(0,.441,0),(0,.459,0),.468,n=24)
            for j in range(6):
                a=j*tau/6
                tube("brass",(0,.474,0),(.293*cos(a),1.123,.293*sin(a)),.029,n=8)
                tube("cloth",(.293*cos(a),1.12,.293*sin(a)),(.283*cos(a),1.22,.283*sin(a)),.126,.088,n=10)
    # A jeweller's bevelled display line behind the curved windows.
    for i in range(6):
        a=(.5+i)*pi/12
        with assembly((4.62+7.733*cos(a),.054,4.62+7.733*sin(a)),yaw=pi*.5-a):
            box("timber",(0,.358,.0),(1.878,.732,.964),.012)
            box("wine",(0,.759,.0),(1.901,.073,.967))
            box("pane",(0,1.168,.02),(1.893,.024,.968),0)
            for d in [-1,1]:
                for j in [-1,1]:box("brass",(.924*d,.981,.459*j),(.031,.394,.035),0)
                if i!=2:box("pane",(.0,1.009,.476*d),(1.831,.36,.017),0)
                tube("zinc",(.532*d,.806,0),(.532*d,.961,0),.143,.079,n=14)
            for j in range(6 if i!=2 else 0):
                tube("brass",(-.645+j*.232,.796,.225),(-.645+j*.232,.841,.225),.051,n=14)

def pantry(rng):
    # Two soup tureens with safety valves on a mobile steam table.
    table(0,0,6.384,1.287,.875,"zinc")
    for x in [-1.963,-.218]:
        tube("ink",(x,.876,0),(x,.991,0),.523,n=18)
        tube("jade",(x,.991,0),(x,1.599,0),.431,.514,n=22)
        tube("zinc",(x,1.563,0),(x,1.631,0),.547,n=22)
        tube("ink",(x,1.621,0),(x,1.636,0),.489,n=22)
        for d in [-1,1]:
            pipe([(x+d*.456,1.337,.023),(x+d*.634,1.413,.028),(x+d*.631,1.551,.028),(x+d*.473,1.546,.031)],.028,"iron")
        pipe([(x,1.099,.441),(x,1.034,.639),(x,.947,.715)],.047,"brass")
        wheel_valve(x,1.14,.71,.105)
        if x< -1.:
            tube("zinc",(x,1.63,0),(x,1.765,0),.517,.132,n=24)
            tube("ink",(x,1.764,0),(x,1.819,0),.111,n=8)
        else:
            tube("brass",(x,1.381,.075),(x+.41,1.923,.227),.019,n=10)
    for j in range(4):
        x=.978+.584*j
        for k in range([6,10,8,3][j]):
            y=.876+.047*k
            tube("milk",(x,y,.273),(x,y+.091,.273),.091,.178,n=16)
            tube("jade",(x,y+.082,.273),(x,y+.092,.273),.181,n=16)
            tube("chalk",(x,y+.093,.273),(x,y+.096,.273),.163,n=16)
        porcelain(x,.879,-.294)
    # The salvaged shop shelves are deliberately only partially stocked.
    for dz in [-3.077,-5.773]:
        for x in [-3.,.0,3.]:
            for z in [-.31,.31]:
                box("teal",(x,1.161,dz+z),(.083,2.327,.078),.003)
        for k in range(5):
            y=.224+.497*k
            box("plank",(.0,y-.039,dz),(6.118,.078,.734))
            r=rng.random()
            for j in range(12):
                if rng.random()<.38+r*.51:continue
                x=(j-5.5)*.459
                if rng.random()<.374:
                    box("canvas",(x,y+.172,dz),(.37,.341,.375),.014)
                    box_label(rng.randrange(12),x,y+.177,dz+.192,.336,.31)
                else:
                    tube("zinc",(x,y,dz),(x,y+.297,dz),.137,n=16)
                    label(rng.randrange(12),x,y+.024,dz,.14,.249)
    # Folded cots and an attendant's chair against the old sales counter.
    for i in range(3):
        trunk(-2.17+i*.906,0,-1.411,["oxide","wine","ink"][i])

def queue():
    for z0,count in [(-.0,4),(1.419,3),(2.821,4)]:
        for j in range(count):
            x=-.331+j*2.181
            tube("frame",(x,0,z0),(x,.081,z0),.223,.174,n=12)
            tube("brass",(x,.081,z0),(x,1.081,z0),.032,n=10)
            tube("brass",(x,1.079,z0),(x,1.167,z0),.079,.035,n=12)
            if j+1<count:
                cable((x,1.,z0),(x+2.181,1.,z0),.348,.029,"wine")

def keyboard():
    # White and black key patterns on a real 88-note grand.
    outline=[(-.737,-1.279),(-.61,-1.424),(-.379,-1.489),(-.141,-1.41),(.253,-1.003),(.403,-.674),(.488,-.482),(.718,-.276),(.752,-.173),(.753,.658),(-.737,.658)]
    for h in [.603,.671]:
        concrete("timber",outline,h,.062)
    for i,a in enumerate(outline):
        b=outline[(i+1)%len(outline)]
        length=hypot(b[0]-a[0],b[1]-a[1])
        if i!=9:
            box("ink",((a[0]+b[0])*.5,.758,(a[1]+b[1])*.5),(length+.019,.422,.064),.019,yaw=atan2(a[1]-b[1],b[0]-a[0]))
    with assembly((-.706,.971,0),roll=.443):
        concrete("wine",[(x+.735,z) for x,z in outline],.044,.049)
    tube("frame",(.574,.832,.023),(.442,1.543,.036),.022)
    for x,z in [(-.609,.531),(.626,.529),(-.417,-1.15)]:
        tube("timber",(x,.057,z),(x,.659,z),.039,.096,n=10)
        tube("brass",(x,.0,z),(x,.091,z),.064,n=8)
    for j in range(52):
        x=(j-25.5)*.0261
        box("cloth",(x,.728,.593),(.025,.036,.213),.001)
        # The first white note is A0. No black note follows B or E.
        if j%7 not in [1,4] and j!=51:
            box("ink",(x+.012,.753,.552),(.016,.027,.143),.001)
        tube("brass",(x,.771,.377),(x*.858-.085,.777,-1.11+.734*j/52.),.00181,n=5)
    for x in [-.044,.0,.044]:
        box("brass",(x,.089,.421),(.026,.021,.113),.003,tilt=.31)
        tube("frame",(x,.101,.39),(x,.563,.39),.013,n=8)
    box("timber",(0,.876,.405),(.766,.449,.047),.013,tilt=-.19)
    with assembly((.0,.943,.443),tilt=-.19):page(9,.218,.304)
    box("wine",(.131,.448,1.123),(.669,.098,.374),.037)
    for d in [-1,1]:
        for t in [-1,1]:
            tube("ink",(.131+d*.28,0,1.123+.151*t),(.131+d*.243,.414,1.123+.132*t),.024,n=8)

def provisions():
    rng=Random(2677)
    dress_window()
    with assembly((-8.717,.056,-2.676)):pantry(rng)
    with assembly((-11.703,.056,.236)):queue()
    for x in [-10.337,-6.388]:
        with assembly((x,.056,7.483),yaw=rng.uniform(.0,.2)):
            table(0,.0,1.266,5.214,.771,"boards")
            for d in [-1,1]:
                table(1.046*d,.0,.421,4.81,.434,"timber")
                for i in range(4):
                    if rng.random()<.321:continue
                    z=(i-1.5)*1.315
                    porcelain(.389*d,.774,z+.242)
                    tube("milk",(.325*d,.771,z),(.325*d,.798,z),.121,.2,n=18)
                    tube("zinc",(.325*d,.799,z),(.325*d,.801,z),.146,n=18)
    for j in range(4):
        with assembly((4.367+j*2.036,.055,-8.11),yaw=.097*j):camp_bed(["canvas","wine","ink","quilt"][j])
    for x in [3.067,8.366]:
        tube("iron",(x,.08,-6.336),(x,2.743,-6.336),.054)
        tube("brass",(x,2.56,-6.336),(x+3.178,2.56,-6.336),.047,n=10)
        with assembly((x+1.392,1.523,-6.374)):hanging(2,2.723,2.142,.076)
    with assembly((9.114,.056,4.719),yaw=-.29):
        table(0,0,2.927,1.116,.916,"plank")
        anglepoise(.948,.917,-.318)
        books(-.839,.917,.064,["wine","ink","jade","book"])
        for i in range(5):
            with assembly((rng.uniform(-.513,.613),.917+i*.006,rng.uniform(-.212,.241)),yaw=.294*i,tilt=-pi*.5):
                page(13,.343,.416)
    # The stage is in view from the top of the escalators.
    with assembly((1.921,4.846,-9.139),yaw=-.172):
        box("plank",(.0,.149,0),(8.616,.297,5.627),.04)
        box("timber",(.0,.079,3.037),(8.107,.169,.449),.018)
        with assembly((0,.299,0),yaw=-.27):
            mat(4,3.641,3.791)
            keyboard()
        for d in [-1,1]:
            for j in range(5):
                with assembly((d*(2.457+j*.349),1.863,-2.55),yaw=d*.087*j):
                    box("wine",(0,0,0),(.397,3.108,.278),.135)
                    box("brass",(0,-.689,.01),(.38,.096,.311))
    for x,z in [(-10.07,5.19),(-9.72,-8.235),(9.614,-4.376),(7.657,9.187),(1.212,10.846)]:
        with assembly((x,4.847,z),yaw=.289*z):
            tube("iron",(0,0,0),(0,.822,0),.123,.064)
            tube("brass",(0,0,0),(0,.076,0),.338,.289)
            tube("slate",(0,.792,0),(0,.862,0),.741,n=24)
            porcelain(.184,.863,.31)
            for d in [-1,1]:
                box("wine",(d*.947,.471,0),(.458,.118,.46),.041)
                box("timber",(d*1.163,.768,.0),(.078,.521,.471),.024,roll=-.121*d)
                for t in [-1,1]:
                    for k in [-1,1]:
                        tube("frame",(d*.956+k*.166,.0,t*.17),(d*.95+k*.141,.436,t*.146),.027,n=8)
    fall(rng,10.737,4.846,4.141,2.172,2.327,1.149,45)
