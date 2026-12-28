"""Surveyor's lodging above Bobu's spice yard, before the desert crossing."""
from math import cos, pi, sin, tau
from random import Random

from architecture import aerial, arch, cable, facade, pipe, shutter, steps, transom, veranda
from caravan import pitcher, turned
from fittings import bolts, books, ring
from letterpress import frame, hanging, mat, notice, page
from mesh_parts import assembly, beam, box, fabric, panel, plate, tube, turned as bezel

LEVEL=4.439
ROOF=7.578
WATCH=13.935


def lantern(x,y,z,r):
    tube("frame",(x,y,z),(x,LEVEL+2.926,z),.012,n=6)
    with assembly((x,y,z)):
        turned("brass",[(-2.17*r,.081*r),(-1.36*r,r),(-1.29*r,r),(1.17*r,r),(1.23*r,r),(1.9*r,.19*r)],8)
        # Eight amber panes set between the octagonal cage ribs.
        for j in range(8):
            a=tau*j/8
            with assembly((0,0,0),yaw=a):
                box("light",(0,-.054*r,r),(.71*r,2.135*r,.024),.004)
                for h in [-.891,.0,.891]:
                    box("brass",(0,h*r,r+.019),(.872*r,.041,.029),.003)
                tube("brass",(.386*r,1.28*r,r),(.384*r,-1.34*r,r),.013,n=7)
        tube("frame",(0,-2.223*r,0),(0,-1.938*r,0),r*.182)


def shell():
    # The west stair ends in a recessed arch half way around the rear wall.
    with assembly((-7.411,0,5.519),yaw=pi*.5):
        steps(6.838,LEVEL,1.807,25,"slate")
    box("sand",(-6.912,LEVEL-.149,-2.413),(2.889,.299,2.253),.032)
    veranda(-8.331,-5.789,LEVEL,-3.438,"timber")
    with assembly((-8.263,LEVEL,-2.422),yaw=pi/2):
        veranda(-1.103,1.011,0,0,"timber")
    for z in [-3.264,2.341,4.587]:
        h=LEVEL-.157 if z<0 else LEVEL*(5.518-z)/6.838-.184
        box("clay",(-7.496,h*.5,z),(1.714,h+.057,.269),.042)
        box("sand",(-7.468,h*.067,z),(1.875,h*.145+.072,.491),.042)
    for x in [-8.211,-6.442]:
        box("clay",(x,1.347,-1.42),(.246,2.728,.276))
    arch(-8.211,-6.442,2.701,.949,4.234,-1.42,.299)
    with assembly((-1.4,LEVEL,-1.267)):
        with assembly((0,0,2.434)):
            facade(8.776,2.934,"clay",[(-2.82,1.651,.711,2.398),(-.332,1.869,0,2.782),
                                       (2.313,2.186,.687,2.491)],.399)
            arch(-1.269,.603,1.827,.872,2.79,-.201,.397)
            for x,w in [(-2.82,1.654),(2.313,2.18)]:
                transom(x,1.565,.024,w,1.753,4,"jade","pane")
                for s in [-1,1]:
                    shutter(x+s*(.319+w*.5),1.571,.141,.588,1.798,"jade",s*.241)
                box("sand",(x,.661,.059),(w+.272,.187,.414))
        with assembly((0,0,-2.434),yaw=pi):
            facade(8.778,2.926,"sand",[(-2.383,1.456,1.61,2.393),(.099,1.578,1.453,2.471),
                                       (2.436,1.482,1.623,2.417)],.382)
            for x in [-2.383,.099,2.436]:
                transom(x,1.989,.0,1.565,.902,4,"timber","pane")
            pipe([(-4.193,.202,.131),(-3.016,.462,.127),(-1.393,.467,.138),
                   (-1.394,1.347,.107),(-1.206,1.534,.11),(-1.117,3.412,.109)],.047,"oxide")
        with assembly((-4.382,0,0),yaw=-pi*.5):
            facade(4.124,2.921,"sand",[(-.937,1.92,.0,2.781),(.936,1.124,.567,2.137)],.314)
            arch(-1.895,.023,1.89,.763,2.804,-.157,.316)
            transom(.936,1.362,.0,1.12,1.562,3,"brass","pane")
            for y in [.243,1.063,1.939]:
                box("clay",(.162,y,.0),(.31,.117,.552),.018)
        box("clay",(4.232,1.483,.0),(.329,2.99,4.161))
        for i in range(13):
            x=(i-6)*.669
            tube("timber",(x,2.796,-2.681),(x,2.796,2.779),.124,n=9)
        box("sand",(0,3.018,0),(9.114,.242,5.302),.043)
    # Shaded balcony, with curved brackets and woven side screens.
    box("timber",(-1.407,LEVEL-.017,1.94),(9.221,.219,2.169))
    for k in range(18):
        x=-5.82+k*.513
        box("boards",(x,LEVEL+.097,2.131),(.491,.041,1.706),.009)
    veranda(-5.872,3.136,LEVEL+.116,2.935,"timber",1.089,1.47)
    with assembly((-5.921,LEVEL+.109,2.041),yaw=pi*.5):
        veranda(-.937,.885,0,0,"timber")
    for x in [-5.711,-3.581,-1.31,.681,2.866,5.372]:
        with assembly((x,LEVEL,2.184),yaw=pi*.5):
            beam("timber",(.514,-1.031),(-.733,-.123),.159,.211,0)
            for i in range(4):
                xx=.81-i*.439
                tube("brass",(xx,-.11,-.106),(xx,-.11,.106),.049,n=8)
    for s in [-1,1]:
        with assembly((-1.857+2.937*s,LEVEL+.134,1.577),yaw=-.284*s):
            pitcher("jade" if s>0 else "sand",.857)
    # Second flight around the outside of the east gable.
    box("sand",(4.478,LEVEL-.049,2.438),(2.688,.241,2.702))
    with assembly((4.411,LEVEL+.071,2.148),yaw=pi*.5):
        steps(4.463,ROOF-LEVEL-.071,1.968,17,"timber")
    box("sand",(4.073,ROOF-.112,-3.113),(2.916,.224,1.648))
    for z in [-3.712,-2.433]:
        box("timber",(5.392,(ROOF+LEVEL)*.5,z),(.182,ROOF-LEVEL,.179))
    veranda(3.122,5.731,LEVEL+.078,3.677,"timber")
    box("timber",(3.152,LEVEL+.589,3.343),(.139,1.1,.793))
    with assembly((5.711,LEVEL+.086,-.142),yaw=pi*.5):
        veranda(-3.824,3.717,0,0,"timber")
    with assembly((5.444,ROOF,-3.056),yaw=pi*.5):
        veranda(-.798,.819,0,0,"brass")
    for x in [-5.733,-2.938,.463,3.013,5.382]:
        box("sand",(x,ROOF+.347,-3.816),(.297,.712,.282),.022)
        tube("clay",(x,ROOF+.684,-3.815),(x,ROOF+.903,-3.815),.183,.026,n=11)
    for s in [-1,1]:
        with assembly((3.038 if s>0 else -5.824,ROOF,.0),yaw=pi*.5):
            end=2.325 if s>0 else 3.867
            veranda(-1.242,end,.0,.0,"teal",.838)
            box("clay",((end-1.239)*.5,.158,0),(end+1.264,.316,.217))
    veranda(-5.804,3.013,ROOF,1.293,"teal",.759)
    veranda(-5.709,5.363,ROOF,-3.846,"timber",.819)


def astrolabe(r):
    # Ecliptic, equator, meridian and horizon. An armillary sphere aligned
    # to the transit by the window, with a brass sun on the central shaft.
    turned("timber",[(0,r*.591),(.064,r*.713),(.119,.087),(.163,.058),(.216,.074)])
    with assembly((0,r+.233,.0),roll=-.435):
        tube("iron",(0,-r*1.053,0),(0,r*1.058,0),.016)
        for y in [-r*1.119,r*1.119]:
            tube("brass",(0,y-.05,.0),(0,y+.048,0),.024,.041)
        turned("ochre",[(-.106,.018),(-.084,.067),(0,.107),(.083,.067),(.106,.018)])
        ring(0,0,.0,r,.018,"brass")
        for j in [1,2]:
            with assembly((0,0,0),yaw=pi*j/3):
                ring(0,.0,.0,r*.929,.009,"brass")
        for phi,tilt,mat in [(0,0,"jade"),(.449,.0,"brass"),(-.47,.0,"brass"),(.0,.417,"oxide")]:
            with assembly((0,r*sin(phi),0),tilt=pi*.5+tilt):
                d=r*(.78 if tilt else .949)*cos(phi)
                bezel(mat,[(-.022,d),(-.022,d+.016),(.022,d+.016),(.022,d)],42)
                for k in range(24):
                    a=k*tau/24
                    box("bone",(cos(a)*(d+.016),sin(a)*(d+.016),.008),(.006,.007,.021),0,roll=a)


def drafting_table():
    for side in [-1,1]:
        for z in [-.544,.544]:
            box("timber",(side*1.641,.417,z),(.119,.85,.119))
            box("brass",(side*1.641,.123,z),(.137,.093,.137))
        box("plank",(side*1.284,.643,.0),(.667,.276,1.106),.021)
        for k in range(2):
            box("timber",(side*1.284,.58+k*.129,.559),(.609,.107,.081))
            tube("brass",(side*1.284,.58+k*.129,.574),(side*1.284,.58+k*.129,.646),.031,.044)
        box("timber",(.0,.751,side*.541),(3.38,.151,.109))
    box("boards",(0,.823,0),(3.716,.097,1.411),.021)
    # The actual world chart is laid flat inside the wooden splines at run time.
    box("paper",(0,.878,0),(1.211,.01,1.208),.004)
    for sign in [-1,1]:
        x=sign*.632
        tube("timber",(x,.899,-.664),(x,.899,.664),.048)
        for s in [-1,1]:
            tube("brass",(x,.898,.639*s),(x,.898,.703*s),.051)
    with assembly((1.196,.876,-.173),yaw=-.16):astrolabe(.429)
    books(-1.381,.874,-.291,["jade","wine","bottle","canvas","book"])
    with assembly((-1.023,.881,.336),yaw=-.234,tilt=-pi/2):
        page(13,.369,.518,.019)
    for i in range(5):
        with assembly((-1.473+i*.121,.931,.069),yaw=.418*i):
            tube("bone",(0,0,-.148),(0,0,.139),.046)
            for d in [-.107,.11]:
                tube("brass",(0,0,d),(0,0,d+.021),.048)
    with assembly((1.246,.878,.412),yaw=.436):
        tube("brass",(0,0,0),(0,.076,0),.147,n=28,bevel=.008)
        tube("paper",(0,.073,0),(0,.081,0),.124,n=28)
        for i in range(32):
            with assembly((0,.082,0),yaw=i*tau/32):
                box("iron",(0,0,.104),(.007,.004,.029 if i%4==0 else .013),0)
        for s in [-1,1]:
            box("stripe" if s>0 else "ink",(0,.089,s*.045),(.014,.009,.113),.003)
        tube("zinc",(0,.071,0),(0,.098,0),.016,n=9)


def parlour():
    lantern(-2.03,LEVEL+2.187,-1.877,.158)
    lantern(1.105,LEVEL+2.228,-.317,.163)
    with assembly((-2.116,LEVEL,-2.59)):
        drafting_table()
    with assembly((-1.768,LEVEL,-.521)):
        mat(3,2.257,1.727)
    with assembly((-4.329,LEVEL,-.316)):
        box("teal",(0,.296,.0),(1.543,.526,1.079),.047)
        box("timber",(0,.586,.0),(1.563,.158,1.097),.047)
        for s in [-1,1]:
            box("brass",(s*.576,.356,0),(.079,.594,1.144))
            box("frame",(s*.576,.667,0),(.079,.029,1.16))
        for j in range(3):
            with assembly((-.477+j*.481,1.032,.0),yaw=-.073,tilt=-.101):
                tube(["jade","curtain","wine"][j],(0,-.262,0),(0,.437,0),.207,n=16,bevel=.013)
                for y in [-.114,.31]:
                    tube("brass",(0,y,0),(0,y+.04,0),.229,n=18)
                tube("cloth",(0,.432,0),(0,.473,0),.18,n=19)
                tube("ink",(0,.471,0),(0,.48,0),.147,n=19)
    with assembly((2.584,LEVEL+1.819,-1.243),yaw=-pi/2):hanging(4,3.29,1.426)
    # A bolstered bench doubles as the caravan navigator's bed. Each cushion
    # has a piped edge and a little dip at the centre.
    with assembly((2.048,LEVEL,-1.261),yaw=-pi/2):
        box("plank",(0,.159,0),(3.65,.254,1.016),.046)
        for i in range(7):
            box("timber",((i-3)*.536,.067,.427),(.117,.13,.127))
        for i in range(3):
            x=(i-1)*1.199
            with assembly((x,.29,.033)):
                plate("wine",[(0,.48,-.321,.339,.124),(.093,.596,-.482,.477,.092),
                              (.224,.581,-.479,.478,.102),(.255,.453,-.347,.359,.093)],.048)
                box("sand",(.0,.173,.476),(1.076,.016,.018),.007)
            with assembly((x,.839,-.265),tilt=-.171):
                box("oxide",(.0,.0,.0),(1.18,.744,.218),.103)
            for j in [-1,1]:
                with assembly((x+.284*j,.834,.027),yaw=.241*j,tilt=-.286,roll=i*.186-.144):
                    box("cloth" if i%2 else "quilt",(.0,.0,.0),(.568,.556,.227),.109)
                    for k in range(4):
                        with assembly((0,0,.119),roll=pi*k*.5):
                            beam("ochre",(.0,.211),(.211,.0),.022,.014,.0)
                    tube("brass",(0,0,.092),(0,0,.122),.028)
        for s in [-1,1]:
            tube("canvas",(s*1.663,.727,-.192),(s*1.663,.727,.416),.209,n=20,bevel=.024)
    with assembly((.783,LEVEL,-.476),yaw=.397):
        mat(1,1.526,1.866)
        with assembly((0,.023,.0)):
            turned("timber",[(0,.331),(.071,.329),(.156,.182),(.307,.202),(.381,.451),(.407,.439)],8)
            turned("brass",[(.41,.379),(.444,.471),(.463,.45),(.451,.339)],24)
            with assembly((.083,.454,-.147),yaw=-.79):pitcher("teal",.349)
            for x,z in [(-.198,-.011),(.025,.221),(.236,.077)]:
                with assembly((x,.454,z)):
                    turned("bone",[(0,.036),(.031,.053),(.082,.059),(.082,.047),(.034,.039)],14)
                    tube("curtain",(0,.064,0),(0,.072,0),.048)
    with assembly((.541,LEVEL+1.341,-3.32),yaw=.0):frame(7,.536,"teal")
    with assembly((1.297,LEVEL+1.351,-3.32),yaw=.0):frame(6,.44)
    for i in range(5):
        x=-3.657+.574*i
        notice([13,7,11,4,9][i],x,LEVEL+1.266+.034*sin(i*1.5),-3.307,.284,.109*cos(i*11.))
    # A brace for the shutters, not a decorative signboard.
    pipe([(-5.906,LEVEL+.861,-3.771),(-5.906,LEVEL+2.553,-3.771),
          (-5.326,LEVEL+2.629,-3.874),(-5.196,ROOF+.064,-3.993)],.049,"oxide")


def screen(width,height):
    # Slatted wind screens between the masonry piers, open above eye level.
    for y in [.06,height-.06]:
        box("teal",(0,y,0),(width,.122,.133))
    for k in range(6):
        x=(k-2.5)*width/5.16
        box("timber",(x,height*.5,0),(.069,height,.114))
        if k!=5:
            for j in range(3):
                a=(x,.106+(height-.212)*j/3)
                b=(x+width/5.16,.106+(height-.212)*(j+1)/3)
                beam("timber",a,b,.031,.041,0.)
                beam("timber",(b[0],a[1]),(a[0],b[1]),.032,.039,.033)


def lookout():
    # Two flights over the roof of the clay house. The rear passage stays
    # open under the high return run from the first half landing.
    rise=(WATCH-ROOF)/2
    with assembly((-3.031,ROOF,.009)):
        steps(4.721,rise,1.741,18,"timber")
    box("timber",(2.39,ROOF+rise-.111,-1.071),(1.441,.222,4.097))
    with assembly((1.69,ROOF+rise,-2.183),yaw=pi):
        steps(4.721,rise,1.791,18,"timber")
    veranda(1.703,3.056,ROOF+rise,.943,"teal")
    veranda(1.72,3.051,ROOF+rise,-3.031,"teal")
    with assembly((3.037,ROOF+rise,-1.),yaw=pi/2):veranda(-1.953,1.998,0,0,"teal")
    for x in [1.808,2.946]:
        for z in [-3.73,.913]:
            box("timber",(x,ROOF+rise*.5,z),(.183,rise,.178))
        box("timber",(x,ROOF+rise-.185,-1.221),(.239,.234,4.381))
    # Upstairs load is on the four corners, with a smaller lantern arcade
    # back to the east. Roof porch and threshing mats lie in the shade.
    for x in [-5.786,-3.068]:
        for z in [-3.479,1.034]:
            h=WATCH-ROOF
            with assembly((x,ROOF,z)):
                plate("clay",[(0,.307,-.287,.287,.047),(.576,.247,-.237,.237,.036),
                    (h-.739,.193,-.192,.192,.026),(h,.316,-.318,.318,.017)],.009)
                for k,y in enumerate([.292,.494,2.439,2.587,h-.677,h-.529]):
                    w=.643 if k<2 else .511
                    box("jade" if k%2 else "sand",(0,y,0),(w,.112,w),.016)
    for z in [-3.487,1.019]:
        with assembly((-4.425,ROOF,z)):
            arch(-1.371,1.371,4.258,1.188,5.988,0,.31,"sand","clay")
            screen(2.461,1.394)
        beam("timber",(-3.046,ROOF+.031),(1.821,ROOF+rise-.177),.172,.186,z)
        beam("timber",(-3.091,WATCH-.139),(1.78,ROOF+rise-.167),.169,.175,z)
        if z>0:
            for i in range(9):
                x=-2.823+i*.537
                y=ROOF+.238+i*.351
                box("timber",(x,y+.741,z),(.112,1.636,.112))
                for k in range(6):
                    box("teal",(x+.268,y+.273+k*.192,z),(.549,.147,.054),.003,tilt=.426,roll=.031)
    with assembly((-5.736,ROOF,-1.284),yaw=-pi*.5):
        arch(-2.24,2.283,4.237,1.271,5.981,.0,.382)
        screen(4.104,1.741)
        box("timber",(0,2.482,0),(4.493,.194,.173))
        with assembly((0.,3.379,.004)):screen(4.119,1.38)
    box("sand",(-4.636,WATCH-.131,-1.284),(3.217,.262,5.247),.028)
    box("timber",(-4.636,WATCH-.365,-1.284),(3.118,.197,5.139))
    for i in range(6):
        x=-6.048+i*.557
        tube("timber",(x,WATCH-.437,-4.041),(x,WATCH-.437,1.562),.097,n=9)
    for x in [-6.124,-3.198]:
        for z in [-3.817,1.224]:
            with assembly((x,WATCH,z)):
                turned("teal",[(0,.175),(.186,.145),(.86,.102),(.941,.151),(.989,.072)],8)
                turned("brass",[(.933,.062),(1.052,.105),(1.096,.083),(1.232,.013)],10)
    for z in [-3.813,1.218]:
        veranda(-6.117,-3.163,WATCH,z,"teal",.937)
    with assembly((-6.126,WATCH,-1.179),yaw=pi*.5):veranda(-2.351,2.612,0,0,"teal",.934)
    with assembly((-3.119,WATCH,-.017),yaw=pi*.5):veranda(-1.196,1.226,0,0,"teal",.934)
    # White and red cloth sleeves on the navigation flagstaff.
    with assembly((-5.889,WATCH,.943)):
        tube("oxide",(0,-.216,0),(0,3.484,0),.091,.034,n=12)
        tube("brass",(0,3.467,0),(0,3.793,0),.084,.016)
        for s in [-1,1]:
            tube("frame",(0,3.311,.0),(.073,2.979,.237*s),.015,n=7)
        for k in range(6):
            def cloth(u,v):
                t=(k+u)/6
                r=.281-.152*t
                return (.093+1.394*t,2.983-.242*t+.062*sin(t*6.721)+r*cos(v*tau),.065*t+r*sin(v*tau))
            fabric("stripe" if k%2==0 else "cloth",4,14,cloth,.007)


def house():
    shell()
    parlour()
    lookout()
    with assembly((-4.292,ROOF,-1.104),yaw=-.12):mat(5,2.21,3.221)
    with assembly((-5.279,ROOF,.467)):pitcher("teal",1.071)
    with assembly((-4.617,ROOF,.6)):pitcher("oxide",.736)
    # A stone plinth with embedded base bolts and tripod damping pads.
    with assembly((-4.019,WATCH,-1.474)):
        turned("slab",[(0,.896),(.047,.876),(.064,.781)],24)
        for i in range(3):
            with assembly((0,.063,.0),yaw=tau*i/3):
                tube("iron",(0,.0,.571),(0,.078,.571),.101,n=9)
                for sign in [-1,1]:
                    box("zinc",(.072*sign,.642,.307),(.034,1.241,.067),tilt=-.414)
                    tube("timber",(.071*sign,.084,.568),(.069*sign,1.201,.089),.042,n=9)
                tube("timber",(0,.049,.571),(0,.913,.214),.058,n=10)
                box("teal",(0,.579,.359),(.278,.123,.161),.017,tilt=-.414)
                tube("brass",(-.151,.571,.36),(.151,.571,.36),.026,n=8)
                tube("zinc",(0,.501,.411),(0,.439,.08),.017)
        turned("teal",[(1.238,.153),(1.258,.254),(1.301,.262),(1.322,.199),(1.36,.202)],28)
        turned("brass",[(1.337,.208),(1.356,.228),(1.397,.229),(1.406,.191)],42)
        for i in range(72):
            with assembly((0,1.371,0),yaw=i*tau/72):
                box("ink",(0,.003,.23),(.006,.034 if i%3==0 else .018,.005),0)


def fork():
    # Local origin at the horizontal trunnion, 1.704 m above the roof tile.
    turned("jade",[(-.304,.172),(-.266,.178),(-.249,.135),(-.217,.197)],32)
    for i in [-1,1]:
        with assembly((i*.165,-.194,.0),yaw=pi*.5):
            panel("teal",[(-.113,0.),(-.084,.233),(-.047,.265),(.042,.265),(.084,.229),(.118,.0)],0,.058)
            tube("zinc",(0,.195,-.096),(0,.195,.093),.073,n=24)
            tube("brass",(0,.195,i*.09),(0,.195,i*.138),.052,n=9)
            bolts(0,.195,.096,.054,7,.007,.011)
    with assembly((-.267,.0,0),yaw=-pi*.5):
        bezel("brass",[(0,.11),(.028,.11),(.028,.126),(0,.126)])
        for i in range(12):
            a=i*tau/12
            box("bone",(.119*cos(a),.119*sin(a),.031),(.013,.006,.007),.001,roll=a)
    tube("brass",(-.204,-.222,.0),(.204,-.222,.0),.034,n=9)
    tube("iron",(0,-.229,.048),(0,-.221,.298),.031)
    ring(0,-.221,.276,.098,.011,"brass")
    for a in [.0,pi/3,-pi/3]:box("jade",(0,-.221,.276),(.19,.014,.034),.003,roll=a)


def glass():
    # Optical path is -Z. The main lens seats behind a milled brass sunshade.
    bezel("brass",[(-.817,.131),(-.819,.161),(-.791,.166),(-.598,.151),(-.572,.121),(-.69,.123)],48,.002)
    tube("glass",(0,0,-.706),(0,0,-.673),.13,n=42)
    for z in [-.818,-.796,-.606,-.544,-.509]:
        r=.164 if z<-.7 else .147 if z<-.57 else .116
        bezel("ink",[(z-.005,r-.006),(z+.004,r-.006),(z+.004,r+.004),(z-.005,r+.004)],36)
    for z0,z1,r0,r1,mat in [(-.672,-.536,.137,.116,"brass"),(-.55,.173,.112,.094,"marine"),
                              (.167,.262,.091,.074,"brass"),(.257,.513,.068,.041,"zinc"),
                              (.478,.591,.054,.044,"ink"),(.58,.656,.043,.062,"rubber")]:
        tube(mat,(0,0,z0),(0,0,z1),r0,r1,n=32,bevel=.004)
    for z,r in [(-.46,.121),(-.372,.124),(-.037,.112),(.133,.113),(.212,.099),(.509,.066)]:
        tube("brass",(0,0,z),(0,0,z+.024),r,n=32,bevel=.003)
    tube("glass",(0,0,.641),(0,0,.658),.044,n=24)
    tube("brass",(-.143,.0,.327),(.143,.0,.327),.018)
    for s in [-1,1]:
        tube("iron",(s*.125,0,.327),(s*.161,.0,.327),.052,n=24)
        for i in range(19):
            a=tau*i/19
            tube("brass",(s*.121,.052*cos(a),.327+.052*sin(a)),
                 (s*.162,.052*cos(a),.327+.052*sin(a)),.005,n=6)
        for z in [-.372,.132]:
            box("frame",(.0,.114,z),(.068,.119,.039))
    tube("ink",(0,.173,-.488),(0,.173,.254),.036,n=23)
    tube("brass",(0,.173,-.514),(0,.173,-.413),.046,n=19,bevel=.005)
    tube("jade",(0,.173,.18),(0,.173,.273),.04,.028,n=19)
