"""Rail-mounted welding head. Y=0 is the beam bearing; local -X is inboard."""
from math import pi
from architecture import cable, pipe
from fittings import bolts
from mesh_parts import assembly, box, tube
from town_materials import save


def bridge():
    for s in [-1,1]:
        z=s*.337
        box("ochre",(0,.166,z),(8.594,.373,.104))
        for y in [-.018,.351]:box("hazard",(0,y,z),(8.889,.071,.208))
        for i in range(15):
            box("oxide",((i-7)*.579,.177,z),(.052,.389,.172))
            for y in [.059,.267]:
                tube("zinc",((i-7)*.579,y,z-.11),((i-7)*.579,y,z+.11),.029,n=6)
        x=s*4.257
        box("jade",(x,.132,0),(.578,.208,1.713),.038)
        for z in [-.658,.658]:
            tube("iron",(x-.216,.119,z),(x+.213,.119,z),.168,n=22,bevel=.014)
            tube("zinc",(x-.24,.119,z),(x+.241,.119,z),.089,n=12)
        cable((x,.199,.327),(x*.609,.319,.311),.637,.021,"ink")
        box("teal",(x,.369,.0),(.684,.266,.694),.046)
        for i in range(8):
            box("iron",(x,.336,(i-3.5)*.064),(.7,.116,.022),.003)
    for i in range(9):box("frame",((i-4)*.871,.301,0),(.064,.095,.672))
    tube("rubber",(-3.932,.329,-.476),(3.987,.329,-.476),.032,n=12)
    save("welding_bridge")


def trolley():
    box("frame",(0,-.131,0),(.919,.209,.979),.05)
    for s in [-1,1]:
        for x in [-.276,.276]:
            tube("iron",(x,.112,s*.314),(x,.112,s*.507),.104,n=16)
            tube("zinc",(x,.112,s*.424),(x,.112,s*.587),.061,n=12)
        box("teal",(0,.064,.518*s),(.859,.384,.096),.037)
        with assembly((0,.012,.558*s),yaw=pi if s<0 else 0):
            box("hazard",(0,0,.0),(.603,.192,.044))
            for x in [-.174,0,.174]:
                box("ink",(x,0,.024),(.077,.206,.013),.002,roll=-.371)
    tube("jade",(0,-.157,0),(0,-.813,0),.277,.211,n=26,bevel=.013)
    for i in range(5):
        y=-.289-.071*i
        tube("frame",(0,y,.0),(0,y-.029,0),.288,n=22)
    tube("ink",(0,-.673,0),(0,-.907,0),.221,n=27)
    pipe([(.354,.091,.0),(.348,-.327,.033),(.369,-.577,.119),(.177,-.682,.113)],.031,"brass")
    box("jade",(-.346,-.273,.354),(.196,.32,.21),.026)
    tube("redlight",(-.346,-.437,.351),(-.346,-.512,.351),.059,n=12)
    save("welding_carriage")


def slider():
    tube("zinc",(0,.63,0),(0,.0,0),.186,n=28)
    tube("iron",(0,.103,0),(0,-.017,0),.201,n=28,bevel=.01)
    tube("brass",(0,.094,0),(0,.052,0),.207,n=28)
    save("welding_ram")


def torch():
    # Articulation from the last ram to the replaceable contact tip.
    tube("jade",(0,.08,0),(0,-.097,0),.139,.157,n=26)
    tube("iron",(0,-.112,-.139),(0,-.112,.139),.116,n=22)
    for s in [-1,1]:
        with assembly((0,-.113,s*.138),yaw=pi if s<0 else 0):
            tube("brass",(0,.0,.0),(0,.0,.028),.082,n=18)
            bolts(0,0,.03,.054,6,.009)
    tube("ochre",(-.08,-.136,0),(-.316,-.219,0),.104,.083,n=23)
    pipe([(.077,.0,.074),(.048,-.181,.138),(-.211,-.248,.138),(-.281,-.26,.064)],.018,"rubber")
    pipe([(-.041,.0,-.038),(-.147,-.074,-.126),(-.301,-.147,-.1),(-.309,-.154,.0)],.014,"brass")
    for mat,a,b,r in [("iron",-.045,-.194,.071),("brass",-.161,-.215,.084),
                       ("ink",-.218,-.295,.072),("zinc",-.28,-.347,.047),("brass",-.341,-.403,.028)]:
        tube(mat,(-.318,a,.0),(-.318,b,.0),r,n=24,bevel=.004)
    tube("iron",(-.318,-.402,.0),(-.318,-.442,.0),.008,n=11)
    save("welding_torch")


def build():
    bridge()
    trolley()
    slider()
    torch()
