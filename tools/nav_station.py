"""Cockpit equipment on the last outbound flight to Bobu."""
from math import cos, pi, sin, tau

from airlift import BRIDGE
from architecture import cable, pipe
from fittings import ring
from letterpress import notice
from mesh_parts import assembly, box, fabric, loft, panel, tube


def bucket():
    # Fabric seat and headrest, outlines compressed by the two shoulder belts.
    tube("iron",(0,0,0),(0,.312,0),.105,n=18)
    for s in [-1,1]:
        box("ink",(s*.22,.021,0),(.072,.061,.926),.014)
        box("iron",(s*.223,.243,0),(.082,.417,.532),.034)
    box("ink",(0,.377,0),(.672,.14,.725),.04)
    box("wine",(0,.48,0),(.606,.141,.681),.047)
    for j in range(6):
        box("wine",(0,.537,-.269+j*.107),(.532,.071,.116),.033)
    with assembly((0,.458,.247),tilt=.173):
        shell=[]
        for y,w,h in [(0,.336,.137),(.17,.358,.14),(.79,.364,.109),(.88,.313,.106),(1.,.26,.093)]:
            shell.append([(k*w,y,m*h) for k,m in [(-1.,-.99),(-.953,-.581),(-.71,.138),(.71,.138),(.953,-.581),(1.,-.99),(1.104,-.831),(.994,.12),(.833,.72),(-.833,.72),(-.994,.12),(-1.104,-.831)]])
        loft("iron",shell)
        box("wine",(0,.529,-.069),(.573,.947,.146),.041)
        for j in range(7):
            box("wine",(0,.14+.123*j,-.154),(.529,.137,.065),.029)
        for s in [-1,1]:
            tube("zinc",(s*.163,.791,.036),(s*.163,1.173,.036),.026)
            box("ink",(s*.314,.254,-.189),(.102,.079,.388),.029)
            box("wine",(s*.323,.31,-.236),(.121,.063,.432),.027)
            tube("zinc",(s*.308,.166,-.014),(s*.308,.266,-.096),.037)
        box("wine",(0,1.14,-.014),(.462,.262,.219),.074)
        for side in [-1,1]:
            # Loose belt on the empty seat, hanging down behind it.
            def strap(u,v):
                angle=pi*max(.0,min(1.,(v-.361)/.213))
                y=1.017-max(.0,.361-v)*2.1-max(.0,v-.574)*1.737+.132*sin(angle)
                return (side*(.166+.053*sin(5.51*v+side)+.065*(u-.5)),y,-.067-.206*cos(angle))
            fabric("quilt",3,28,strap)
            x,y,z=strap(.5,1.)
            box("brass",(x,y-.018,z+.005),(.094,.121,.023),.005)
            box("ink",(x,y-.028,z+.019),(.061,.039,.009),.002)
        box("ink",(0,.552,.069),(.361,.292,.023),.009)
        for y in [.467,.53,.593,.656]:
            box("iron",(0,y,.092),(.286,.021,.036),.003)


def gauge(x,y,r,angle,horizon=False):
    def disk(material,z,rad):
        tube(material,(x,y,z-.013),(x,y,z),rad,n=26,bevel=.003)
    disk("zinc",.027,r+.014)
    disk("ink",.038,r)
    if horizon:
        panel("blue",[(x+r*.83*cos(i*pi/20),y+r*.83*sin(i*pi/20)) for i in range(21)],.042,.004)
        panel("timber",[(x-r*.83*cos(i*pi/20),y-r*.83*sin(i*pi/20)) for i in range(21)],.042,.004)
        box("ochre",(x,y,.049),(r*1.412,.007,.006),.001)
        for j in [-3,-2,-1,1,2,3]:
            box("paper",(x,y+j*.012,.05),(r*.44,.002,.005),.0)
    else:
        for j in range(22):
            a=j/21.*5.017-2.51
            tick= .209 if j%3==0 else .116
            box("stripe" if j>=19 else "filament",(x+r*.8*sin(a),y+r*.8*cos(a),.041),
                (.0039,tick*r,.005),.0,roll=-a)
        box("paper",(x+.269*r*sin(angle),y+.269*r*cos(angle),.047),(.005,r*.829,.009),.001,roll=-angle)
        disk("brass",.051,.011)
    for direction in [-1,1]:
        for vertical in [-1,1]:
            tube("zinc",(x+direction*.913*r,y+vertical*.918*r,.0),
                 (x+direction*.913*r,y+vertical*.918*r,.032),.008,n=7)


def wheel(x):
    # Control columns with a split yoke, central crest and knurled trim wheels.
    tube("iron",(x,BRIDGE,-11.56),(x,2.09,-11.353),.074,n=14)
    tube("rubber",(x,BRIDGE,-11.56),(x,1.68,-11.51),.128,.084,n=14)
    tube("ink",(x,2.091,-11.419),(x,2.191,-11.247),.074,.052,n=22)
    tube("brass",(x,2.189,-11.263),(x,2.189,-11.203),.071,.057,n=19)
    for s in [-1,1]:
        pipe([(x,2.176,-11.235),(x+s*.18,2.109,-11.245),(x+s*.239,2.16,-11.244),
              (x+s*.207,2.345,-11.187)],.026,"ink")
        tube("rubber",(x+s*.239,2.154,-11.244),(x+s*.201,2.357,-11.186),.042,n=12)
        tube("stripe",(x+s*.201,2.357,-11.186),(x+s*.201,2.367,-11.186),.031,n=11)


def cockpit():
    box("ink",(0,2.189,-12.027),(3.799,.698,.459),.064)
    box("iron",(0,2.544,-11.977),(3.774,.056,.557),.027)
    for side in [-1,1]:
        x=.974*side
        with assembly((x,BRIDGE,-10.679),yaw=.044*side):
            bucket()
        wheel(x)
        with assembly((x,2.261,-11.776),tilt=-.071):
            box("iron",(0,0,0),(1.385,.534,.04),.022)
            for i in range(6):
                gauge(-.563+i*.226,.109,.094,2.3*sin(i*21.8+side),i==2)
                gauge(-.569+i*.226,-.123,.079,1.64*cos(i*4.736+side))
        box("ink",(side*1.799,1.82,-10.413),(.51,.58,2.446),.048)
        for j in range(8):
            z=-11.447+j*.211
            for k in range(3):
                tube("oxide" if k==2 and j%3==0 else "iron",(side*(1.616+.139*k),2.111,z),
                     (side*(1.616+.139*k),2.156,z),.042,n=10)
        # Hook and a folded pressure suit hanging behind the copilot.
        tube("frame",(side*1.628,3.713,-8.521),(side*1.628,3.713,-8.246),.047)
        for i in range(7):
            box("ink",(side*1.721,2.764+i*.097,-8.326),(.489,.046,.09),.01,tilt=.34)
    # Centre radio and landing light panel.
    box("jade",(0,2.193,-11.764),(.574,.643,.202),.023)
    for j in [0,1]:
        box("ink",(0,2.301+.115*j,-11.656),(.51,.088,.037),.009)
        for s in (-1,1):
            x=s*.2
            tube("zinc",(x,2.301+.115*j,-11.633),(x,2.301+.115*j,-11.582),.038,n=16)
        box("filament",(0,2.302+.115*j,-11.633),(.267,.043,.016),.004)
        for i in range(16):
            box("ink",(.0146*(i-7.5),2.306+.115*j,-11.622),(.004,.025 if i%3==0 else .016,.007),.0)
        box("stripe",(.076-.175*j,2.302+.115*j,-11.616),(.009,.047,.009),.001)
    tube("ink",(0,2.094,-11.712),(0,2.094,-11.612),.128,n=24)
    for s in [-1,1]:
        for k in range(3):
            tube("filament" if k==2 else "oxide",(.201*s,2.027+.07*k,-11.68),
                     (.201*s,2.027+.07*k,-11.633),.022,n=12)
    box("jade",(0,1.789,-11.573),(.481,.516,.713),.05)
    for i in range(4):
        x=(i-1.5)*.087
        box("ink",(x,2.038,-11.558),(.052,.041,.452),.014)
        tube("zinc",(x,2.016,-11.547),(x,2.19,-11.416),.013)
        tube("rubber",(x-.037,2.19,-11.416),(x+.037,2.19,-11.416),.041,n=15)
    # Overhead battery switches and grab handles.
    box("iron",(0,3.635,-10.363),(.936,.232,1.822),.077)
    for i in range(6):
        for j in range(7):
            x=(i-2.5)*.112
            z=-11.066+j*.224
            tube("ink",(x,3.481,z),(x,3.533,z),.041,n=9)
            tube("filament" if i in (0,5) else "zinc",(x,3.492,z),(x,3.442,z+.047),.013,n=7)
    for s in [-1,1]:
        pipe([(.429*s,3.609,-11.133),(.446*s,3.397,-11.133),(.473*s,3.391,-9.569),(.436*s,3.61,-9.56)],.034)
    for x in [-.251,.251]:
        box("jade",(x,3.736,-10.388),(.13,.363,1.623),.041)
    for x in [-1.974,1.974]:
        tube("iron",(x,2.322,-11.786),(x*.922,2.739,-11.409),.023)
    notice(9,-1.146,3.064,-8.092,.371,-.183)
    notice(12,1.44,2.964,-8.087,.436,.047)
    cable((1.879,3.616,-8.04),(1.45,3.157,-8.096),.35,.012)


def receiver():
    tube("zinc",(0,0,0),(.0,.0,.18),.018,.011,n=12)
    tube("stripe",(0,0,.119),(.0,.0,.214),.037,.047,n=16,bevel=.006)
