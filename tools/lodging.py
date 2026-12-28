"""Personal belongings and soft furnishings for the two rooms over the inn."""

from math import cos, pi, sin
from random import Random

from mesh_parts import assembly, beam, box, fabric, tube


def curtain(x,y,z,w,mat,spread,length=1.975):
    with assembly((x,y,z)):
        tube("brass",(-w*.69,0,0),(w*.69,0,0),.021,n=10)
        for side in [-1,1]:
            tube("brass",(side*w*.672,0,0),(side*w*.718,0,0),.044,.032,n=10)
            broad=spread*(.72 if side==1 else 1)

            def drape(u,v):
                crease=cos(pi*10*u+v*.617)
                gather=1-.161*sin(pi*v)
                return (side*(w*.596-w*broad*u*gather),
                        -v*(length+.074*sin(3.312*u))-.041+crease*.019*v,
                        crease*(.038+.033*v)-.021*v+.028*sin(4.736*v+3.141*u))
            fabric(mat,40,11,drape)
            for k in range(6):
                xx=side*w*(.596-k*broad/5)
                box("brass",(xx,-.041,.019),(.022,.125,.057),.005)
            tube("brass",(side*w*.598,-1.211,.097),(side*w*(.598-.866*broad),-1.222,.084),.016,n=9)


def journals():
    # Six existing shelf tops measured from the imported worn bookcase.
    rng=Random(247)
    colors=["book","wine","plank","ink","marine","oxide","jade","curtain"]
    with assembly((-5.13,3.94,1.02),yaw=pi*.5):
        for j,y in enumerate([.115,.42,.719,1.029,1.367,1.782]):
            x=[-.493,-.091,-.629,-.596,-.143,-.625][j]
            for i in range([4,6,11,4,10,7][j]):
                w=rng.uniform(.029,.069)
                h=rng.uniform(.171,.238)+.016*max(0,j-1)
                color=rng.choice(colors)
                with assembly((x,y,.092+rng.uniform(-.054,.06)),yaw=rng.uniform(-.029,.029)):
                    box("paper",(0,h*.5,0),(w-.008,h-.016,.19),.003)
                    box(color,(0,h*.5,.1),(w,h,.022),.006)
                    for side in [-1,1]:
                        box(color,((w-.004)*side*.5,h*.5,0),(.004,h,.219),0)
                    for dy in [.155,.764]:
                        box("brass",(0,h*dy,.112),(.93*w,.007,.003),0)
                x+=w+.008
        for y,x in [(.115,.265),(.42,-.406),(1.029,.364),(1.782,.059)]:
            for j in range(4):
                with assembly((x,y+.041*j,.081),yaw=.193*sin(2.641*j)):
                    box("paper",(0,.019,0),(.267,.038,.194),.005)
                    box(colors[j],(0,.019,.098),(.269,.041,.016),.004)
        for k in range(3):
            x=.212+.166*k
            tube("bottle",(x,.719,.054),(x,.866,.054),.071,.059)
            tube("frame",(x,.855,.054),(x,.893,.054),.061)


def traveling_lamp():
    tube("brass",(0,0,0),(0,.042,0),.096,.082)
    tube("iron",(0,.028,0),(0,.289,0),.021)
    tube("canvas",(0,.237,0),(0,.386,0),.173,.091,n=24)
    for y,r in [(.234,.173),(.383,.091)]:
        tube("brass",(0,y,0),(0,y+.011,0),r,n=24)


def room_contents():
    journals()
    # The west room is occupied by a travelling mechanic.
    with assembly((-4.822,3.967,-1.735),yaw=.019):
        for s in [-1,1]:
            for t in [-1,1]:
                box("timber",(s*.637,.39,t*1.011),(.091,.781,.089),.01)
            box("timber",(s*.623,.331,0),(.11,.134,2.184))
            box("plank",(0,.457,s*1.058),(1.329,.327,.085),.019)
        for y in [.627,.828,1.025]:
            box("plank",(0,y,-1.055),(1.351,.185,.092))
        box("cloth",(0,.463,0),(1.298,.234,2.061),.101)
        for s in [-1,1]:
            box("paper",(s*.291,.662,-.768),(.59,.181,.402),.085,yaw=.065*s,tilt=-.14)
        def blanket(u,v):
            x=(u-.5)*1.86
            smooth_side=sin(min(abs(x)/.7,1.)*pi*.5)
            drop=max(abs(x)-.595,0)
            zz=-.591+v*1.572
            wrinkle=.014*cos(28*x+zz*8.17)+.029*cos(6.75*x+zz*5.373)+.009*sin(42*x-2.38*zz)
            return (smooth_side*(.689+.038*sin(zz*10.847)*drop/.33)*(1 if x>0 else -1),.648-drop*.912+wrinkle,zz+.048*sin(4.28*x))
        fabric("quilt",38,26,blanket,.019)
        for y in [.044,.864,.899]:
            def stripe(u,v):
                x,h,z=blanket(u,y+.016*v)
                return x*1.014,h+.014,z
            fabric("cloth",38,2,stripe,.005)
        # Clothes folded at the foot of the bed.
        for k in range(3):
            box(["cloth","book","paper"][k],(.219,.664+.053*k,.58),(.513,.059,.297),.023,yaw=-.11+.071*k)
    with assembly((-3.616,3.963,-2.342),yaw=-.115):
        box("timber",(0,.304,0),(.625,.607,.509),.019)
        box("plank",(0,.637,0),(.667,.067,.548),.014)
        for y in [.234,.47]:
            box("boards",(0,y,.253),(.551,.201,.021),.012)
            tube("brass",(0,y,.264),(0,y,.302),.041,.029,n=10)
        with assembly((-.12,.671,-.044)):
            traveling_lamp()
        tube("milk",(.157,.672,.107),(.157,.778,.107),.042,.048)
        tube("ink",(.157,.778,.107),(.157,.782,.107),.039)
    # Eastern room. Its tenant is plotting a route on the desk.
    with assembly((4.59,4.507,2.41),yaw=pi*.5):
        with assembly((-.459,.003,-.054)):
            traveling_lamp()
        for k in range(3):
            box("paper",(.117,.002+.005*k,.057),(.507,.004,.369),0,yaw=.136*sin(2.463*k))
        for k in range(6):
            box("ink",(.247,.017,-.038+.031*k),(.127,.002,.005),0)
        for k in range(5):
            tube("wine",(-.077+.047*k,.017,.106+.055*sin(k*2.16)),(-.03+.047*k,.017,.106+.055*sin((k+1)*2.16)),.004,n=5)
        tube("brass",(-.277,.009,.131),(-.149,.009,-.033),.009,.005,n=8)
    with assembly((3.114,3.939,-1.633),yaw=.197):
        box("wine",(0,.196,0),(.729,.389,.487),.082)
        for x in [-.188,.188]:
            box("timber",(x,.209,0),(.049,.413,.496),.014)
            box("brass",(x,.258,.257),(.071,.083,.028),.012)
        for x in [-.092,.092]:
            beam("brass",(x,.396),(x,.473),.022,.047,0)
        tube("timber",(-.109,.467,0),(.109,.467,0),.023,n=10)


def laundry(x,k):
    # Pegged to the same sagging rope as the balcony rail. Patterns are
    # folded towels, two shirts and a pair of work trousers.
    mat=["canvas","jade","milk","stripe","quilt"][k]
    width=[.728,.437,.539,.633,.411][k]
    height=[1.053,.661,.738,.586,1.097][k]

    def rope(t):
        u=1+t/5.879
        return 6.554+.03*u-1.288*u*(1-u)

    def fold(u,v):
        phase=17.341*u+k*1.458+sin(2.519*v)
        p=x+(u-.5)*width*(1+.131*v)+.078*v*v*sin(k)
        sag=.041*sin(u*pi)+.016*sin(phase+v*2.674)
        gap=.177*(.5-abs(u-.5)) if k in [1,2] else .014
        y=rope(p)-v*height-(1-v)*gap-sag-.024*v*cos(phase*2.)
        z=6.634+.059*sin(phase)*(.181+.762*v)+v*.062*cos(k)+.112*sin(v*1.671)
        return p,y,z

    if k==4:
        fabric(mat,19,5,lambda u,v:fold(u,v*.292))
        for half in range(2):
            def leg(u,v):
                a,b,c=fold((u+half)*.5,.286+v*.714)
                return a+(half-.5)*v*.107,b,c+half*v*.061
            fabric(mat,13,14,leg)
    else:
        fabric(mat,28,14,fold)
        if k in [1,2]:
            for side in [-1,1]:
                def sleeve(u,v):
                    a,b,c=fold(.5+.494*side,.32*v)
                    return a+side*u*(.187-.049*v),b-u*(.112+.053*v),c+.044*u*sin(7.32*u+k)
                fabric(mat,11,8,sleeve)
            fabric("paper" if k==1 else "teal",15,3,lambda u,v:fold(.24+.52*u,.045*v))
        else:
            fabric("wine" if k==0 else "canvas",28,2,lambda u,v:fold(u,.868+v*.045),.011)
    for sign in [-1,1]:
        xx=x+sign*width*.442
        box("timber",(xx,rope(xx)-.024,6.635),(.031,.15,.051),.005,roll=.136*sign)


def lobby():
    from fittings import anglepoise, books
    from letterpress import frame, page

    # Two padded leather chairs and a low table around a travelling chess set.
    for p,angle in [((-4.906,.051,2.792),2.241),((-3.102,.051,1.062),-.689)]:
        with assembly(p,yaw=angle):
            for side in [-1,1]:
                for z in [-.342,.355]:
                    box("timber",(.316*side,.139,z),(.09,.318,.085),.009,roll=-.067*side)
                box("wine",(.429*side,.519,0),(.191,.478,.946),.089)
                box("frame",(.429*side,.738,0),(.183,.074,.915),.032)
                for j in range(5):
                    tube("brass",(.428*side,.384+.066*j,.471),(.428*side,.384+.066*j,.486),.013,n=9)
            box("timber",(0,.269,0),(.885,.174,.859),.029)
            box("wine",(0,.411,.068),(.71,.211,.749),.105)
            box("wine",(0,.769,-.378),(.885,.881,.221),.104,tilt=-.217)
            for i in [-1,0,1]:
                for j in [-1,1]:
                    tube("brass",(i*.201,.856+.133*j,-.324),(i*.201,.856+.133*j,-.241-.028*j),.019,n=11)
    with assembly((-4.005,0,1.884),yaw=.369):
        tube("brass",(0,.104,0),(0,.659,0),.092,.063,n=18)
        tube("timber",(0,.05,0),(0,.137,0),.346,.301,n=21)
        tube("timber",(0,.616,0),(0,.707,0),.561,n=36,bevel=.019)
        tube("brass",(0,.669,0),(0,.687,0),.565,n=36)
        box("timber",(0,.722,0),(.612,.033,.612),.008)
        for i in range(8):
            for j in range(8):
                x=(i-3.5)*.068
                z=(j-3.5)*.068
                box("paper" if (i+j)%2 else "frame",(x,.742,z),(.068,.011,.068),0)
                if (i,j) in [(1,6),(4,7),(5,4),(2,1),(2,0),(3,2),(6,1),(7,3),(5,3)]:
                    h=.056 if i in [5,1,6] else .079
                    c="milk" if j>3 else "ink"
                    tube(c,(x,.747,z),(x,.761,z),.025,.018,n=10)
                    tube(c,(x,.759,z),(x,.738+h,z),.016,.008,n=10)
                    tube(c,(x,.73+h,z),(x,.747+h,z),.019,.016,n=10)
        with assembly((-.298,.712,-.248),yaw=.435,tilt=-pi*.5):
            page(14,.114,.191,.002)
    with assembly((-3.146,1.788,-4.368)):
        frame(9,.894,"frame")
    with assembly((4.088,1.81,-4.368)):
        frame(5,.874)
    anglepoise(1.287,1.115,-1.841,"jade")
    books(-.879,1.115,-1.448,["book","quilt"])
