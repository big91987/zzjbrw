"""The picture palace on the south lane. Front is local +Z, stage is at -Z."""

from math import cos, sin, pi, tau
from random import Random

from backstage import auditorium_wall, service_lane
from architecture import drain, facade, pipe, transom
from fittings import anglepoise, bolts, books, ring
from letterpress import frame, notice, page
from lodging import curtain
from mesh_parts import assembly, beam, box, fabric, panel, plate, tube
from residence import table
from streets import pavement


def drum(x, y, z, r, sound=False):
    """Pressed reel with rolled edges, spoke holes and brass arbor."""
    with assembly((x,y,z)):
        tube("ink",(0,0,-.057),(0,0,.0),r,n=48)
        for dz in [0.,.075]:
            tube("brass",(0,0,dz),(0,0,dz+.031),r,n=48,bevel=.008)
        for i in range(6):
            u,v=cos(i*pi/3+.174)*r*.618,sin(i*pi/3+.174)*r*.618
            tube("ink",(u,v,.102),(u,v,.109),r*.202,n=20)
        tube("ink",(0,0,.092),(0,0,.137),r*.237,n=22)
        tube("zinc",(0,0,.135),(0,0,.146),r*.101,n=12)
        ring(0,0,.106,r*.934,r*.018,"brass")
        if not sound:
            bolts(0,0,.112,r*.341,6,.036,.023)


def entrance():
    # Wide arc, individual fins and recessed strings of marquee bulbs.
    for i in range(30):
        a=(i-14.5)*.037
        with assembly((10.8*sin(a),0,-.52+10.8*cos(a)),yaw=a):
            box("plaster",(0,3.308,-.053),(.423,.491,.32),.013)
            for height in [3.02,3.604]:
                box("jade",(0,height,0),(.429,.098,.541))
                box("brass",(0,height-.01,.281),(.421,.056,.042),.004)
            box("jade",(0,3.304,.129),(.057,.514,.072),.004)
            if i not in (5,6,7,13,17,27):
                tube("light",(0,3.31,.155),(0,3.31,.223),.044,.055,n=12,bevel=.021)
            box("zinc",(0,3.089,-1.23),(.451,.113,2.31))
    for side in [-1,1]:
        for x in [2.712,5.116,6.026]:
            box("slate",(side*x,1.696,8.194),(.407,3.422,.434),.043)
            box("chipped",(side*x,5.445,8.134),(.386,4.293,.264))
            for j in [-1,0,1]:
                box("plaster",(side*x+j*.106,5.533-.058*abs(j),8.287),(.069,4.354-.116*abs(j),.126),.03)
        for y in [1.126,2.411,2.537]:
            box("brass",(side*5.543,y,8.349),(1.347,.056,.034))
        # Entry paired doors, one side permanently propped, the other boarded.
        for j in [-1,1]:
            with assembly((side*3.916+j*1.018,0,8.063),yaw=(1.552*j if side==-1 else 0)):
                with assembly((-j*.507,0,0)):
                    for k in [-1,1]:
                        box("jade",(k*.461,1.296,0),(.102,2.578,.087))
                    box("jade",(0,.479,0),(.971,.918,.106))
                    box("jade",(0,2.54,0),(.957,.118,.08))
                    box("pane",(0,1.702,0),(.866,1.60,.029))
                    box("brass",(0,1.106,.063),(.978,.092,.082))
                    box("brass",(0,1.106,-.063),(.978,.092,.082))
                    for k in [-1,1]:
                        box("brass",(0,.48+k*.287,.066),(.673,.029,.025))
        transom(side*3.916,2.814,8.063,2.194,.435,4,"jade","pane")
        for k in range(2):
            tube("brass",(side*(4.228-1.73*k),4.768,8.203),(side*(4.17-1.70*k),3.611,9.482+.523*k),.036,n=10)
        # Horizontal louvres reflect the colours of the glazed tile.
        for i in range(8):
            box("teal",(side*3.926,4.286+i*.326,8.143),(2.147,.148,.259),.016,tilt=.297)
        for y in [4.102,7.04]:
            box("brass",(side*3.926,y,8.24),(2.164,.054,.081))
        with assembly((1.899*side,1.643,8.113)):
            frame(11 if side==1 else 8,.893,"brass")
        # A scratched ticket bay in front of the entrance.
        with assembly((side*.998,0,8.83),yaw=side*pi*.25):
            transom(0,1.812,0,.916,1.445,1,"brass","pane")
    plate("jade",[(.031,1.343,7.98,9.184,.634),(1.152,1.343,7.98,9.184,.634)],.026)
    plate("timber",[(1.126,1.431,7.99,9.261,.666),(1.192,1.431,7.99,9.261,.666)],.013)
    plate("jade",[(2.521,1.343,7.99,9.185,.634),(3.006,1.343,7.99,9.185,.634)],.018)
    transom(0,2.073,9.169,1.399,1.047,2,"brass","pane")
    for side in [-1,1]:
        tube("brass",(side*.646,1.175,9.191),(side*.646,2.561,9.191),.067)
        box("brass",(side*.616,.564,9.196),(.035,.865,.048))
    for i in range(3):
        box("brass",(0,.33+i*.184,9.187),(1.222-i*.216,.061,.041))
    box("ink",(0,1.212,9.016),(.552,.035,.451))
    for i in range(3):
        with assembly((-.049+.096*i,1.243,9.077),tilt=-pi*.5,roll=.13*i):
            page(14,.098,.139,.002)
    for k in range(7):
        h=9.884-abs(k-3)*.782
        box("plaster",((k-3)*.676,(h+3.598)*.5,7.853),(.682,h-3.598,.713),.024)
        box("jade",((k-3)*.676,(h+3.66)*.5,8.246),(.28,h-3.713,.166),.032)
        box("brass",((k-3)*.676,(h+3.733)*.5,8.339),(.079,h-3.883,.056),.008)
        box("zinc",((k-3)*.676,h,7.853),(.697,.107,.884))
    drum(0,6.322,8.437,1.332)
    for side in [-1,1]:
        for i,w in enumerate([3.649,2.879,1.939]):
            box("brass",(side*(w*.5+.864),5.968-.267*i,8.411),(w,.163,.088),.024)
    # Emergency repairs across the east entrance.
    for y,a in [(1.44,.256),(1.916,-.196),(.861,.105)]:
        box("plank",(3.93,y,8.356),(2.597,.182,.088),.006,roll=a)
        for side in [-1,1]:
            u=3.93+1.107*side
            tube("ink",(u,y+1.107*side*sin(a),8.381),(u,y+1.107*side*sin(a),8.426),.028,n=8)


def stage():
    box("plank",(0,.217,-6.833),(11.916,.374,1.801))
    for j in range(2):
        box("timber",(0,.082+j*.17,-5.491-j*.245),(4.189,.156,.261))
    for side in [-1,1]:
        for j in range(3):
            box("brass",(side*(4.407+j*.489),3.257,-7.201+j*.39),(.124,5.971,.242))
            box("ink",(side*(4.653+j*.435),3.257,-7.151+j*.39),(.469,5.974,.377))
        # Slotted baffles on the side walls.
        for z in [-4.144,-1.871,.402,2.675]:
            box("timber",(side*5.986,2.893,z),(.141,5.664,.231))
            for k in [-1,0,1]:
                box("brass",(side*5.903,2.88,z+k*.069),(.052,5.651,.028),.003)
            box("brass",(side*5.831,2.536,z),(.241,.095,.41))
            tube("light",(side*5.801,2.574,z),(side*5.801,3.114,z),.105,.176)
            tube("brass",(side*5.801,3.11,z),(side*5.801,3.167,z),.186)
        for y in [.19,1.214,5.661,5.953,6.319]:
            if side>0 and y<2.4:
                box("timber",(5.979,y,-2.774),(.194,.143,6.813))
                box("timber",(5.979,y,3.046),(.194,.143,.811))
            else:
                box("timber",(side*5.979,y,-1.374),(.194,.143,9.674))
        for i in range(3):
            if side>0 and i==2:
                box("wine",(5.972,4.387,1.561),(.095,1.872,1.972),.041)
                continue
            box("wine",(side*5.972,3.367,-2.985+i*2.273),(.095,4.223,1.972),.044)
        box("ink",(side*5.112,.998,-6.133),(.579,1.212,.511))
        for y,r in [(.827,.219),(1.202,.101)]:
            tube("rubber",(side*5.112,y,-5.899),(side*5.112,y,-5.867),r,n=24)
            ring(side*5.112,y,-5.869,r+.009,.012,"zinc")
    box("ink",(0,3.433,-7.414),(8.991,4.999,.178))
    curtain(0,6.302,-6.823,9.293,"wine",.128,5.706)
    def fringe(u,v):
        return (11.82*(u-.5),6.569-v*(.634+.216*sin(pi*3*u)**2),-6.687+.072*cos(u*48*pi))
    fabric("wine",147,5,fringe)
    box("brass",(0,6.512,-6.589),(11.717,.121,.141))


def seats():
    rng=Random(843)
    for row in range(5):
        z=-3.881+row*1.289
        for side in [-1,1]:
            for i in range(6):
                x=side*(1.116+i*.632)
                if row==3 and side==1 and i==5:continue
                broken=row==2 and i==1 and side==-1
                with assembly((x,0,z),yaw=-.041*side+.011*sin(i)):
                    tint="wine" if rng.random()<.86 else "frame"
                    for dx in [-.294,.294]:
                        box("ink",(dx,.336,0),(.047,.639,.268),.011,tilt=-.128)
                        box("timber",(dx,.664,-.076),(.073,.063,.58),.027)
                        box("brass",(dx,.101,0),(.079,.06,.451),.009)
                    with assembly((0,.487,.162),tilt=-.805 if broken else -.168):
                        box("timber",(0,.269,.036),(.539,.637,.098),.045)
                        box(tint,(0,.281,-.05),(.522,.619,.136),.061)
                        box("brass",(0,.489,.092),(.136,.045,.018),.004)
                    if not broken:
                        with assembly((0,.411,.095),tilt=1.109 if rng.random()<.234 else .027):
                            box("ink",(0,-.027,-.227),(.549,.068,.481),.017)
                            box(tint,(0,.033,-.227),(.563,.111,.461),.042)
    # A former screening left a few ticket stubs.
    for i in range(9):
        with assembly((rng.uniform(-.88,.88),.064,rng.uniform(-4.866,2.578)),tilt=-pi/2,roll=rng.random()*tau):
            page(14,.116,.154,.002)


def projection():
    # Film room is open to the lobby. Low shelf keeps the sight line to the screen clear.
    table(.562,3.926,3.812,.898,1.044,"timber","jade")
    for i in range(4):
        x=-.72+(i%2)*.457
        y=1.045+.089*(i//2)
        tube("zinc" if i%2==0 else "frame",(x,y,3.951),(x,y+.086,3.951),.207,n=30,bevel=.008)
        tube("brass",(x,y+.083,3.951),(x,y+.091,3.951),.172,n=30)
        with assembly((x,y+.097,3.951),tilt=-pi/2,roll=.143*i):page(14,.11,.153,.002)
    with assembly((2.099,1.044,4.017)):
        anglepoise(0,0,0)
    with assembly((-5.484,0,5.725),yaw=-pi*.5):
        table(0,0,2.414,.614,.858)
        books(-.376,.858,0,["wine","teal","timber"])
        for j in range(3):
            with assembly((.13+j*.261,.869,.0),tilt=-pi*.5,roll=sin(j)*.11):
                page([8,11,14][j],.223,.309,.004)
    for j in range(3):
        with assembly((5.966,1.789,4.451+j*1.312),yaw=-pi*.5):
            frame([5,4,9][j],.892)
    with assembly((-5.989,1.692,5.924),yaw=pi*.5):
        notice(8,0,.14,0,.88,.022)
        notice(11,1.046,-.114,0,.716,-.083)
    for x in [-3.902,0,3.909]:
        tube("brass",(x,6.561,5.723),(x,3.788,5.723),.026,n=10)
        tube("brass",(x,3.789,5.723),(x,3.475,5.723),.082,.432,n=20)
        tube("light",(x,3.476,5.723),(x,3.331,5.723),.398,.319,n=20)
    for side in [-1,1]:
        for x in [2.614,5.298]:
            box("timber",(side*x,1.648,3.486),(.156,3.245,.568))
        box("brass",(side*3.955,3.267,3.525),(2.886,.141,.581))


def picture_house():
    box("mosaic",(0,-.111,5.755),(12.573,.332,4.487))
    box("boards",(0,-.112,-2.335),(12.573,.33,11.698))
    box("brick",(0,3.158,-7.945),(12.69,7.684,.42))
    for side in [-1,1]:
        auditorium_wall(side)
        for j in range(5):
            z=-7.682+j*3.75
            box("brick",(side*6.417,3.448,z),(.391,6.926,.569))
            box("cement",(side*6.417,6.885,z),(.572,.304,.786))
            if j in [1,4]:
                with assembly((side*6.497,0,z-.68),yaw=side*pi/2):
                    drain(0,6.416,0,"zinc")
        pipe([(side*6.417,6.426,-7.961),(side*6.417,6.426,7.912)],.118,"zinc")
        for z in [-5.983,-2.226,1.556,5.381]:
            with assembly((side*6.37,4.464,z),yaw=side*pi/2):
                transom(0,0,0,2.591,1.337,5,"iron","glass")
                if z<0:
                    box("plank",(.144,.029,.166),(2.927,.218,.088),.007,roll=-.238)
    with assembly((0,0,8.109)):
        facade(12.728,7.211,"sand",[(-3.916,2.196,0,3.026),(0,1.919,1.162,2.562),(3.916,2.196,0,3.026)],.392)
    with assembly((0,0,3.521)):
        facade(12.184,6.674,"plaster",[(-3.951,2.684,0,3.249),(0,4.868,.799,2.904),(3.951,2.684,0,3.249)])
    box("plaster",(0,6.692,0),(12.513,.267,15.77))
    for side in [-1,1]:
        box("roof",(side*3.238,7.085,-.418),(6.749,.097,15.12),roll=-side*.168)
        box("slate",(side*6.33,6.983,0),(.55,.203,16.565))
    box("zinc",(0,7.634,-.446),(.546,.141,15.373))
    for z in [-7.781,7.101]:
        panel("brick",[(-6.264,6.668),(6.254,6.668),(0,7.642)],z,.339)
    box("slate",(0,7.294,8.082),(12.921,.187,.759))
    entrance()
    stage()
    projection()
    service_lane()
    pavement(12.99,8.144,2.022,11,"paving")
