"""Retrofitted highway jeep and four-rotor surveyor, scaled to their hit volumes."""

from math import sin, cos, pi, tau

from architecture import cable, pipe
from mesh_parts import assembly, box, finish, loft, plate, tube


def jeep():
    plate("olive",[
       (.431,.88,-1.91,2.221,.42),(.982,1.053,-2.229,2.37,.34),
       (1.32,.956,-1.684,2.23,.332)],.056)
    box("ink",(0,.445,0),(1.474,.364,3.754),.117)
    for z in [-1.38,1.443]:
        tube("iron",(-1.182,.49,z),(1.182,.49,z),.124,n=16)
    # Canted armored glass, hood louvers, centre divider and wipers.
    plate("lens",[(1.318,.87,-.947,1.339,.176),(1.891,.75,-.62,1.13,.169)],.034)
    plate("paint",[(1.866,.832,-.682,1.206,.164),(1.937,.809,-.666,1.191,.164)],.027)
    with assembly((0,1.586,-.794),tilt=.499):
        for x in [-.689,0,.689]:
            box("iron",(x,0,-.036),(.076,.746,.079),.011)
        for y in [-.296,.291]:
            box("iron",(0,y,-.033),(1.52,.061,.072))
        for side in [-1,1]:
            tube("steel",(side*.465,-.312,-.086),(side*.242,-.091,-.086),.013,n=8)
            box("rubber",(side*.33,-.087,-.091),(.493,.026,.038),.004,roll=.178*side)
    for side in [-1,1]:
        x=side*.842
        for z in [-.662,.173,.98]:
            box("iron",(x,1.607,z),(.106,.593,.079),roll=.172*side)
        for k in range(3):
            box("iron",(x-side*.026*k,1.464+.156*k,.172),(.119,.066,1.688),.018)
        for j in range(7):
            box("bore",(side*.426,1.333,-1.626+.091*j),(.472,.045,.036),.006,tilt=.191)
        box("oxide",(side*.985,1.029,.049),(.157,.687,1.592),.059)
        box("trim",(side*1.063,.855,.049),(.022,.082,1.59))
        box("iron",(side*1.064,1.273,.528),(.066,.072,.253),.017)
        for dz in [-.58,-.351,.588]:
            for y in [.736,1.296]:
                tube("steel",(x,y,dz),(side*1.088,y,dz),.032,n=6)
        pipe([(side*.845,1.397,-.623),(side*1.161,1.304,-.737),(side*1.173,1.666,-.697)],.031,"steel")
        box("iron",(side*1.173,1.653,-.687),(.199,.286,.093),.028,yaw=side*.377)
        box("lens",(side*1.205,1.653,-.633),(.169,.229,.016),yaw=side*.377)
        pipe([(side*.776,.434,-.787),(side*1.248,.431,-.832),(side*1.268,.459,.752),
              (side*.726,.514,.946)],.046,"iron")
        for j in range(8):
            box("steel",(side*1.097,.451,-.636+j*.178),(.353,.047,.076))
        for z in [-1.367,1.436]:
            box("paint",(side*1.084,1.134,z),(.492,.136,1.262),.037)
            box("trim",(side*1.335,1.093,z),(.034,.077,1.026))
        # Caged lenses, a radiator slit, a split bull bar and tow hooks.
        for d,r,mat in [(-2.114,.198,"iron"),(-2.173,.169,"steel"),(-2.215,.141,"lamp")]:
            tube(mat,(side*.674,.965,d+.17),(side*.674,.965,d),r,n=18)
        for dy in [-.076,.0,.076]:
            box("iron",(side*.674,.967+dy,-2.235),(.31,.019,.048),0)
        for dx in [-.191,.191]:
            tube("steel",(side*.663+dx,.591,-2.493),(side*.663+dx,1.236,-2.307),.032,n=10)
        x=side*.796
        pipe([(x,.941,1.941),(x*.938,1.196,1.984),(x*.938,2.007,1.984),(x,2.163,2.106)],.084,"iron")
        tube("bore",(x,2.102,2.07),(x,2.206,2.155),.072,n=12)
        for k in range(5):
            y=1.419+.077*k
            tube("steel",(x*.938,y,1.984),(x*.938,y+.024,1.984),.096,n=10)
        for j in range(2):
            box("light" if j==0 else "oxide",(side*(.681-.186*j),.786,2.342),(.133,.118,.122),.018)
        x=side*.446
        pipe([(x-.082,.63,-2.28),(x-.081,.459,-2.461),(x+.082,.46,-2.46),(x+.081,.639,-2.273)],.027,"oxide")
        tube("iron",(x,.669,-2.411),(x,1.317,-2.324),.068,n=10)
    box("bore",(0,.967,-2.219),(1.133,.537,.117))
    for j in range(11):
        box("steel",((j-5)*.085,.977,-2.271),(.047,.433,.072))
    for y,r,z in [(.65,.103,-2.437),(.804,.057,-2.457),(1.231,.041,-2.326)]:
        tube("iron",(-1.169,y,z),(1.169,y,z),r,n=12)
    cable((-.791,.639,-2.437),(.657,.654,-2.434),.157,.031,"steel")
    # Live axle spare, tie-downs and the receiver whip.
    for depth,r,mat in [(2.493,.453,"rubber"),(2.564,.268,"iron"),(2.619,.164,"oxide")]:
        tube(mat,(0,.896,2.193),(0,.896,depth),r,n=22,bevel=.019)
    tube("iron",(-.649,1.366,1.497),(-.773,2.715,1.829),.023,.011,n=9)
    finish("Base")
    for s in [-1,1]:
        for z in [-1.38,1.443]:
            for m,x,r in [("rubber",1.229,.487),("iron",1.253,.341),
                          ("steel",1.266,.285),("bore",1.28,.214),("oxide",1.327,.124)]:
                tube(m,(s*(.793 if m=="rubber" else 1.205),.49,z),(s*x,.49,z),r,n=24,bevel=.018)
            for i in range(20):
                a=i*pi/10
                for d in [-1,1]:
                    box("rubber",(s*1.016+d*.099,.49+.488*cos(a),z+.488*sin(a)),(.207,.061,.106),.012,tilt=a,yaw=d*.194)
                if i%2==0:
                    y=.49+.162*cos(a)
                    w=z+.162*sin(a)
                    tube("steel",(s*1.242,y,w),(s*1.327,y,w),.021,n=6)
            finish("Tyre"+str(int(s>0)*2+int(z>0)),(s*1.029,.49,z))
    tube("iron",(0,0,0),(0,.403,0),.51,.369,n=22)
    tube("steel",(0,.131,0),(0,.213,0),.526,n=22)
    plate("olive",[(.24,.497,-.529,.574,.14),(.563,.407,-.492,.451,.129)],.034)
    box("oxide",(-.557,.392,.043),(.307,.339,.683),.032)
    box("iron",(-.557,.55,.043),(.348,.078,.707))
    tube("iron",(0,.31,-.087),(0,.31,-2.32),.117,n=21)
    tube("steel",(0,.31,-.361),(0,.31,-.931),.164,n=21)
    for i in range(6):
        tube("oxide" if i==2 else "iron",(0,.31,-.927-.133*i),(0,.31,-1.031-.133*i),.136,n=16)
    tube("steel",(0,.31,-2.116),(0,.31,-2.336),.148,n=18)
    tube("bore",(0,.31,-2.332),(0,.31,-2.347),.094,n=18)
    box("iron",(.231,.675,-.289),(.243,.204,.377))
    box("light",(.231,.675,-.477),(.193,.144,.019))
    finish("Turret")


def surveyor():
    plate("paint",[(-.199,.353,-.574,.667,.134),(.136,.547,-.681,.782,.241),
                   (.323,.342,-.418,.515,.129)],.047)
    box("oxide",(0,.316,-.011),(.286,.077,.816),.026)
    # Recessed photographic turret and rangefinder.
    for z,r,mat in [(-.589,.332,"iron"),(-.722,.271,"steel"),(-.76,.233,"bore"),
                    (-.785,.19,"lens"),(-.81,.127,"light"),(-.823,.069,"lamp")]:
        tube(mat,(0,-.187,z+.263),(0,-.187,z),r,n=28,bevel=.016)
    for s in [-1,1]:
        tube("ink",(s*.369,-.197,-.423),(s*.516,-.197,-.423),.139,n=12)
        for k in range(7):
            box("bore",(s*.499,.143,-.316+k*.105),(.079,.113,.069),.008,roll=s*.324)
        for t in [-1,1]:
            x,z=s*1.148,t*.817
            for y in [-.046,.085]:
                tube("steel",(.394*s,y,.243*t),(x,.034+y,z),.062,.032,n=12)
            tube("oxide",(x,-.154,z),(x,.163,z),.142,.117,n=18,bevel=.018)
            for k in range(4):
                tube("iron",(x,-.128+k*.048,z),(x,-.109+k*.048,z),.149,n=16)
            tube("light" if t>0 else "lamp",(x,-.163,z),(x,-.202,z),.077,n=16)
            for j in range(24):
                a,b=j*pi/12,(j+1)*pi/12
                for y in [.083,.197]:
                    tube("ink",(x+.539*cos(a),y,z+.539*sin(a)),(x+.539*cos(b),y,z+.539*sin(b)),.019,n=7)
                if j%6==0:
                    v,w=x+.538*cos(a),z+.538*sin(a)
                    tube("steel",(x,-.074,z),(v,.083,w),.016,n=7)
                    tube("iron",(v,.073,w),(v,.209,w),.029,n=8)
        pipe([(s*.399,-.144,-.362),(s*.629,-.643,-.232),(s*.629,-.643,.334),(s*.385,-.151,.48)],.035,"iron")
        tube("rubber",(s*.629,-.643,-.482),(s*.629,-.643,.498),.051,n=10)
    finish("Base")
    for s in [-1,1]:
        for t in [-1,1]:
            x,z=s*1.148,t*.817
            with assembly((x,.136,z)):
                tube("steel",(0,-.052,0),(0,.108,0),.102,.053,n=16)
                for k in range(3):
                    with assembly((0,0,0),yaw=k*tau/3):
                        loft("ink",[[(u,dy,dx) for dy,dx in [(-.016,-w),(.013,-w),(.021,w),(-.012,w)]] for u,w in
                             [(.079,.036),(.274,.067),(.493,.041)]],True)
                        box("trim",(.46,.008,0),(.034,.037,.087))
            finish("Rotor"+str(int(s>0)*2+int(t>0)),(x,.136,z))
