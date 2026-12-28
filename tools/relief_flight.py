"""The relief flight was carrying stretcher patients and dry medical stores."""
from math import cos,pi,sin,tau
from random import Random

from architecture import cable, pipe
from letterpress import box_label, notice
from mesh_parts import assembly, box, fabric, loft, panel, tube
from airlift import DECK

rng=Random(524231)

def chest(stock="jade",cross=True):
    box(stock,(0,.253,0),(1.204,.476,.808),.031)
    box("ink",(0,.471,0),(1.231,.053,.834),.014)
    box(stock,(0,.536,0),(1.238,.103,.837),.023)
    for sign in (-1,1):
        x=.463*sign
        box("iron",(x,.302,0),(.063,.578,.857),.011)
        box("brass",(x,.427,.437),(.081,.124,.031),.012)
        box("zinc",(x,.44,.462),(.052,.074,.029),.007)
        for y in [.089,.515]:
            for z in [-.366,.366]:box("iron",(.573*sign,y,z),(.103,.158,.117),.017)
        pipe([(.608*sign,.293,-.117),(.668*sign,.177,-.109),(.668*sign,.177,.109),(.608*sign,.293,.117)],.02,"zinc")
        box("frame",(.618*sign,.314,0),(.048,.054,.283),.008)
    for j in range(7):
        box("iron",(-.369+j*.123,.601,0),(.047,.035,.662),.009)
    if cross:
        box("milk",(0,.267,.406),(.384,.338,.019),.011)
        box("stripe",(0,.265,.419),(.244,.082,.011),.002)
        box("stripe",(0,.265,.421),(.081,.243,.012),.002)
    else:
        box_label(12,.0,.239,.413,.298,.199)
    box("paper",(.318,.281,.409),(.126,.177,.012),.001,roll=-.087)
    box_label(13,.318,.281,.417,.117,.137)


def pallet(x,z,angle,high=True):
    with assembly((x,DECK+.027,z),yaw=angle):
        for left in [-.53,0,.53]:
            box("timber",(left,.064,0),(.147,.133,1.937))
        for j in range(9):
            box("plank",(.0,.139,-.861+j*.214),(1.445,.046,.197))
        for d in [0,1]:
            for j in range(2 if high else 1):
                with assembly((.016*j,.154+.614*j,(d-.5)*.956),yaw=rng.uniform(-.028,.034)):
                    chest("jade" if d!=j else "timber",d==1)
        # Ratcheted cargo straps, not blocking the centre aisle.
        h=1.398 if high else .794
        for side in (-1,1):
            x=.33*side
            box("ochre",(x,h+.002,0),(.057,.026,1.892),.003)
            for sign in [-1,1]:
                box("ochre",(x,h*.51,.946*sign),(.057,h,.021),.002)
                box("rubber",(x,h*.636,.963*sign),(.085,.173,.034),.005)
                box("zinc",(x,h*.636,.988*sign),(.077,.057,.017),.002)
            for j in range(3):
                v=.869-.872*j
                box("quilt",(.661*side,h*.55,v),(.04,h-.144,.054),.003)
                box("quilt",(.0,h-.029,v),(1.339,.041,.052),.006)


def litter():
    # Canvas flexes between the two aluminium poles, straps sag between them.
    for s in [-1,1]:
        tube("zinc",(-.072,.0,.362*s),(2.374,.0,.362*s),.027)
        for a in [-.083,2.203]:
            tube("rubber",(a,.0,.362*s),(a+.16,.0,.362*s),.038,n=12)
        for u in [.158,2.063]:
            pipe([(u,.0,.366*s),(u-.089,-.159,.226*s),(u+.132,-.159,.209*s),(u+.183,-.02,.358*s)],.018,"iron")
    fabric("quilt",28,9,lambda u,v:(.131+u*2.051,-.132*sin(v*pi)*(.769+.134*sin(9*u)),(v-.5)*.73))
    for x in [.71,1.586]:
        fabric("ink",2,16,lambda u,v:(x+u*.083,-.061*sin(pi*v)+.021,(v-.5)*.76))
        box("brass",(x+.04,-.024,-.047),(.109,.033,.119),.011)
    box("cloth",(.384,.011,.0),(.334,.174,.524),.048,roll=-.136)
    box("cloth",(.379,.104,-.021),(.323,.066,.465),.027,roll=-.136)


def stretchers():
    for z in [-5.643,-2.878]:
        for x in [1.439,2.189]:
            for end in [z-.066,z+2.347]:
                tube("iron",(x,DECK,end),(x,3.31,end),.043)
                tube("brass",(x,DECK,end),(x,DECK+.18,end),.077)
        for k in range(2):
            y=1.331+k*.918
            for u in [z+.274,z+1.924]:
                tube("iron",(1.364,y-.187,u),(2.319,y-.187,u),.046)
            with assembly((1.821,y,z),yaw=-pi*.5):
                litter()
    # Two empty oxygen bottles, secured upright.
    for j in range(3):
        x=1.541+.24*j
        tube("marine",(x,DECK,-6.739),(x,2.128,-6.739),.109,n=18,bevel=.016)
        tube("milk",(x,2.128,-6.739),(x,2.212,-6.739),.107,.049,n=18)
        tube("brass",(x,2.212,-6.739),(x,2.312,-6.739),.029,n=14)
        tube("oxide",(x-.053,2.27,-6.739),(x+.088,2.27,-6.739),.028)
    for y in [1.163,1.774]:
        box("iron",(1.789,y,-6.602),(.842,.071,.039))
        box("iron",(2.12,y,-6.843),(.924,.078,.054))
    cable((1.53,2.246,-6.694),(1.594,1.387,-5.656),.611,.022,"ink")


def benches():
    for i in range(5):
        z=-2.841+i*.746
        with assembly((-1.85,DECK,z),yaw=pi*.5):
            for s in [-1,1]:
                tube("zinc",(s*.319,.0,.236),(s*.319,.511,-.32),.031)
                tube("iron",(s*.319,.0,-.32),(s*.319,.511,.243),.026)
                tube("zinc",(s*.319,.519,-.273),(s*.319,1.236,-.42),.027)
            box("ink",(0,.474,.0),(.699,.091,.596),.029)
            box("quilt",(0,.557,.0),(.672,.099,.606),.041)
            for k in range(5):
                box("quilt",(-.248+k*.124,.871,-.316),(.087,.747,.037),.006,tilt=.2)
                box("cloth" if i!=2 else "quilt",(0,.642+k*.122,-.251-.025*k),(.641,.056,.036),.004,tilt=.2)
            tube("iron",(-.348,1.211,-.419),(.348,1.211,-.419),.044)
            fabric("canvas",3,13,lambda u,v:((u-.5)*.08+.25-.376*v,.637+.496*(1.-v)**3,-.34+.632*v))
            box("brass",(-.13,.611,.253),(.107,.046,.131),.007)
    box("iron",(-2.17,2.805,-1.41),(.478,.311,3.892),.037)
    for z in [-2.91,-1.43,-.186]:
        box("frame",(-2.253,2.866,z),(.701,.146,.071),.011)
        cable((-1.934,2.889,z),(-2.138,3.428,z-.716),.217,.022,"ink")


def medical_cargo():
    stretchers()
    benches()
    for x,z,a,k in [(-1.612,-5.518,.021,True),(-1.532,2.148,-.046,True),(-1.562,4.528,.058,False),
                    (1.582,1.847,.034,False),(1.579,4.192,-.029,True)]:
        pallet(x,z,a,k)
    for z in [-6.287,-2.427,1.477,5.382]:
        box("iron",(0,4.827,z),(.628,.207,.626),.042)
        box("filament",(0,4.697,z),(.491,.112,.542),.033)
        for k in range(5):
            tube("ink",(-.279,4.632,z-.224+k*.111),(.279,4.632,z-.224+k*.111),.013,n=6)
    for s in [-1,1]:
        with assembly((2.511*s,2.357,6.316),yaw=-s*pi*.5):
            box("jade",(0,.0,.0),(.882,.988,.134),.028)
            for side in [-1,1]:
                box("iron",(.388*side,0,.094),(.051,.992,.051),.011)
            notice(6 if s<0 else 5,.0,.0,.076,.528,.048*s)
