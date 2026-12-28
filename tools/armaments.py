"""Original fictional field weapons. Sight heights are measured from the grip."""
from mesh_parts import assembly,box,cos,finish,loft,pi,sin,tau,tube,turned


def grip(mat="leather"):
    cheek("gunmetal",[(-.053,.015),(.025,.021),(.044,.001),
                       (.039,-.028),(-.029,-.027)],-.018,.018,.002)
    rings=[(-.129,.021,.043,.032),(-.121,.021,.042,.034),(-.097,.0195,.033,.029),
           (-.076,.02,.024,.028),(-.039,.019,.012,.024),(-.026,.02,.010,.028),
           (-.015,.022,.011,.031),(-.003,.021,.012,.031)]
    rounded(mat,rings,28)
    rounded("rubber",[(-.135,.019,.045,.032),(-.131,.022,.044,.034),
                      (-.125,.022,.043,.034),(-.123,.021,.043,.033)])
    for s in [-1,1]:
        cheek("ebony",[(.002,-.029),(.022,-.029),(.055,-.114),(.033,-.117)],
              .015*s,.0206*s,.001)
        screw(.0201,-.044,.017,s)
        screw(.0201,-.106,.039,s)
    for i in range(6):
        y=-.042-i*.0144
        box("rubber",(0,y,-.011+.00338*i),(.021,.004,.009),.0009,tilt=.23)
    guard(-.014,-.074,.034,"gunmetal")


def screw(x,y,z,s):
    tube("nickel",(x*s,y,z),((x+.0025)*s,y,z),.0047,n=12,bevel=.0006)
    box("charcoal",((x+.0026)*s,y,z),(.001,.0012,.006),.0002,roll=.2)


def bore(z,y,r=.016,mat="gunmetal"):
    with assembly((0,y,z)):
        turned(mat,[(.026,r),(.0012,r),(0,r*.915),(0,r*.714),(.001,r*.661),(.026,r*.661)],40)
        turned("black",[(.001,r*.665),(.001,r*.625),(.023,r*.625),(.023,r*.666)],32)
        tube("black",(0,0,.008),(0,0,.0089),r*.664,n=32)


def blade(near,far,h,deck):
    for side in [-1,1]:
        box("gunmetal",(.013*side,(deck+h)*.5-.001,near),(.011,h-deck+.001,.021),.0013)
        tube("paint",(.0119*side,h-.004,near+.009),(.0119*side,h-.004,near+.011),.00165,n=10)
    box("rubber",(0,(h+deck)*.5,far),(.006,h-deck,.015),.0011)
    box("bead",(0,h-.0027,far+.0079),(.0035,.005,.002),.0007)


def cheek(mat,contour,x0,x1,b=.0011):
    """Sculpt a side plate from the visible longitudinal contour."""
    loft(mat,[[(x,y,z) for z,y in contour] for x in (x0,x1)],bevel=b)


def conduit(mat,points,r,n=10):
    for a,b in zip(points,points[1:]):tube(mat,a,b,r,n=n)


def rounded(mat,rows,n=36):
    loft(mat,[[(rx*cos(j*tau/n),y,z+rz*sin(j*tau/n)) for j in range(n)]
              for y,rx,z,rz in rows],True)


def knurl(mat,x,y,z,r,length,count=13):
    for i in range(count):
        a=tau*i/count
        u,v=r*cos(a),r*sin(a)
        tube(mat,(x+u,y+v,z),(x+u,y+v,z+length),.00091,n=6)


def guard(right,left,low,trim):
    # The guard is a continuous forged loop, with a swept and relieved bow.
    mid=(right+left)*.5
    rz=(right-left)*.533
    rings=[]
    for j in range(33):
        a=-.163+(pi+.326)*j/32.
        y=.0008-low*sin(a)
        z=mid+rz*cos(a)
        width=.0054+.0023*abs(cos(a))
        depth=.00243+.00054*cos(a*4)
        rings.append([(s*width,y+v*depth*sin(a),z-v*depth*cos(a))
                       for s,v in [(-1,-1),(1,-1),(1,1),(-1,1)]])
    loft(trim,rings,bevel=.00054)
    sweep=[(mid-.016,.009),(mid-.003,.006),(mid-.002,-.004),
           (mid-.001,-.014),(mid+.005,-.021),(mid+.013,-.024),
           (mid+.008,-.026),(mid+.0,-.023),(mid-.006,-.018),
           (mid-.011,-.011)]
    cheek("nickel",sweep,-.004,.004,.00085)


def sidearm():
    # Inherited cavalry iron. The walnut grip swells at the heel, then
    # returns into the curved back strap under the thumb.
    grip_rows=[(-.123,.015,.044,.026),(-.121,.021,.042,.034),
               (-.111,.023,.039,.035),(-.094,.022,.03,.031),
               (-.072,.022,.021,.029),(-.048,.021,.014,.027),
               (-.025,.02,.012,.031),(-.014,.019,.013,.035),(.003,.013,.009,.031)]
    rounded("wood",grip_rows)
    rounded("black",[(-.125,.02,.043,.035),(-.121,.022,.043,.036),
            (-.118,.022,.042,.036)])
    rounded("brass",[(-.119,.022,.042,.036),(-.1177,.0222,.042,.0362)])
    for side in [-1,1]:
        line=[(0,h,z+side*(rz-.001)) for h,rx,z,rz in grip_rows]
        conduit("gunmetal",line,.00457,14)
        # Raised chequered side inserts. An old brass cartouche is pinned
        # to the timber at the bottom of each grip scale.
        outer=[(-.006,-.024),(.022,-.026),(.037,-.065),(.047,-.085),
               (.036,-.094),(.016,-.088),(.003,-.062)]
        cheek("brass",outer,.014*side,.0214*side,.0008)
        inner=[(.02+(z-.02)*.887,-.061+(y+.061)*.943) for z,y in outer]
        cheek("ebony",inner,.016*side,.02196*side,.00075)
        screw(.0213,-.05,.013,side)
        for metal,x,r in [("black",.0219,.011),("brass",.0227,.00986),("wood",.023,.0078)]:
            tube(metal,(side*.017,-.101,.038),(side*x,-.101,.038),r,n=26)
        for j in range(2):
            z=.039+j*.003
            conduit("brass",[(side*.0233,-.105,z-.006),(side*.0233,-.101,z),
                              (side*.0233,-.097,z-.006)],.00088,6)
    # Two sculpted side faces, chamfered frame, hammer with a thumb pad.
    cheek("gunmetal",[(-.081,.037),(-.058,.015),(.003,.021),(.012,.057),
          (.012,.069),(.031,.068),(.043,.047),(.043,.016),(.055,-.003),
          (.047,-.018),(.028,-.028),(-.018,-.018),(-.024,-.009),(-.069,-.007),
          (-.091,.008),(-.097,.03)],-.021,.021,.0036)
    cheek("gunmetal",[(-.231,.019),(-.1,.017),(-.082,-.005),
          (-.058,-.005),(-.067,.019),(-.069,.054),(-.091,.061),(-.215,.042)],-.0176,.0176,.0032)
    cheek("gunmetal",[(.029,.041),(.042,.06),(.064,.068),(.065,.062),
         (.049,.054),(.043,.031)],-.008,.008,.0013)
    for k in range(9):
        box("nickel",(0,.057+.00141*k,.043+.0024*k),(.019,.0026,.0017),.00042,tilt=-.512)
    guard(-.018,-.078,.038,"gunmetal")
    for s in [-1,1]:
        cheek("blued",[(.009,.054),(.028,.061),(.041,.035),(.04,.012),
                       (.027,-.004),(-.012,-.012),(-.047,-.007),(.009,.007)],.019*s,.0231*s,.0016)
        screw(.023,.034,.022,s)
        screw(.0215,-.003,-.014,s)
        tube("gunmetal",(.018*s,.017,.019),(.026*s,.017,.019),.009,n=14)
        box("nickel",(.026*s,.016,.019),(.005,.013,.017),.0021,tilt=.249)
        for u in range(5):
            box("gunmetal",(.0287*s,.012+.002*u,.019),(.001,.0009,.011),.0002)
    # Top strap, ventilated sight rib, faceted barrel and an exposed
    # under-lug. All align with the first-person sight plane.
    tube("blued",(0,.047,-.247),(0,.047,-.065),.019,n=12,bevel=.0008)
    for z,r,w in [(-.245,.0204,.029),(-.109,.0204,.021),(-.081,.022,.012)]:
        tube("gunmetal",(0,.047,z),(0,.047,z+w),r,n=32,bevel=.0014)
    tube("black",(0,.014,-.211),(0,.014,-.074),.0081,n=24)
    tube("nickel",(0,.014,-.214),(0,.014,-.187),.0083,n=22,bevel=.001)
    knurl("gunmetal",0,.014,-.214,.0082,.022,20)
    for s in [-1,1]:
        box("gunmetal",(.014*s,.018,-.149),(.007,.015,.11),.002)
        box("black",(.0174*s,.018,-.157),(.002,.006,.081),.001)
        box("nickel",(.0183*s,.019,-.159),(.0012,.0022,.078),.00043)
        tube("brass",(.012*s,.015,-.084),(.019*s,.015,-.084),.004,n=10)
        for i in range(4):
            box("black",(.019*s,.046,-.224+i*.009),(.003,.008,.004),.0009,tilt=-.361)
    box("gunmetal",(0,.067,-.028),(.033,.009,.118),.0026)
    box("gunmetal",(0,.07,-.155),(.016,.005,.174),.0008)
    for j in range(7):
        box("nickel",(0,.0668,-.093-.022*j),(.016,.006,.007),.00074,tilt=.416)
    for p in [-.253,-.247]:
        tube("nickel",(0,.047,p),(0,.047,p+.0026),.0204,n=32)
    bore(-.259,.047,.0202,"blued")
    blade(.014,-.231,.0825,.069)
    finish("revolver")
    # The moving part has its own local origin. Swept flutes pick up a
    # narrow highlight as the cylinder swings out and indexes.
    rings=[]
    for z,d in [(-.037,0),(-.033,0),(-.028,.0021),(-.025,.0033),
                (.009,.0033),(.014,.0025),(.018,0),(.037,0)]:
        ring=[]
        for j in range(96):
            a=tau*j/96
            r=.0347-d*(.5+.5*cos(6.*a+pi))**2
            ring.append((r*sin(a),r*cos(a),z))
        rings.append(ring)
    loft("blued",rings,True,.00042)
    for z,r,w,metal in [(-.038,.0342,.002,"gunmetal"),(.019,.03486,.0011,"black"),
            (.021,.03494,.0012,"nickel"),(.035,.0352,.003,"gunmetal")]:
        tube(metal,(0,0,z),(0,0,z+w),r,n=64,bevel=.0004)
    for i in range(6):
        a=i*pi/3.
        x,y=.0214*sin(a),.0214*cos(a)
        tube("black",(x,y,-.037),(x,y,-.0385),.0092,n=18)
        tube("brass",(x,y,.037),(x,y,.039),.009,n=18)
        tube("nickel",(x,y,.039),(x,y,.0396),.0033,n=10)
        box("black",(.03472*sin(a),.03472*cos(a),.028),(.0091,.0012,.0054),.00032,roll=-a)
    tube("nickel",(0,0,.036),(0,0,.042),.009,n=13,bevel=.001)
    finish("Cylinder")


def stock(mat,solid):
    if solid:
        # Rounded comb, slender wrist and a worn butt pad. The stitched
        # leather cheek riser is pulled around the stock by two brass tabs.
        rows=[]
        for z,x,y,h in [(.016,.017,.037,.023),(.043,.023,.033,.031),
                  (.095,.021,.018,.023),(.119,.021,.015,.028),(.146,.023,.009,.038),
                  (.173,.026,.006,.045),(.241,.027,-.002,.056),
                  (.293,.026,-.011,.062),(.312,.023,-.014,.064)]:
            rows.append([(x*cos(tau*j/28),y+h*sin(tau*j/28),z) for j in range(28)])
        loft(mat,rows,True)
        with assembly((0,-.013,.312),tilt=-.069):
            tube("rubber",(0,-.05,0),(0,.042,0),.017,n=22)
            for m,z,r in [("brass",-.004,.024),("black",.0,.025),("rubber",.008,.0245),("charcoal",.018,.0227)]:
                loft(m,[[(r*cos(j*tau/32),.064*sin(j*tau/32),z+d) for j in range(32)]
                     for d in (-.003,.006)],True,.001)
            for j in range(10):
                box("black",(0,-.047+.01*j,.024),(.035,.003,.003),.0008)
        # Leather lacing follows the oval cross-section.
        rows=[]
        for i in range(8):
            f=i/7.
            angle0=-.667-.219*f
            arcs=[angle0+(pi-2*angle0)*k/28 for k in range(29)]
            rows.append([((.0295+d)*cos(a),.006-.014*f+(.051+.013*f+d)*sin(a),.178+.109*f)
                         for d,angles in [(0,arcs),(-.004,reversed(arcs))] for a in angles])
        loft("hide",rows,True,.0006)
        for side in [-1,1]:
            for i in range(15):
                f=i/15.
                box("seam",(side*.0252,-.015-.023*f,.181+.106*f),(.003,.002,.0041),.0003,tilt=.193)
            for z in [.19,.269]:
                y=-.011-(z-.184)*.146
                tube("brass",(side*.021,y,z),(side*.029,y,z),.004,n=10)
        tube("gunmetal",(0,-.054,.26),(0,-.08,.26),.0057,n=9)
        with assembly((0,-.078,.26),yaw=pi*.5):
            turned("brass",[(-.002,.009),(.002,.009),(.002,.006),(-.002,.006)],18)
    else:
        # Open triangulated shoulder stock, pinned strut and comb.
        tube("blued",(0,.043,.03),(0,.043,.274),.016,n=24,bevel=.0016)
        for z in [.057,.086,.172,.249]:
            tube("gunmetal",(0,.043,z),(0,.043,z+.009),.019,n=20,bevel=.001)
        for j in range(8):
            z=.091+.0071*j
            tube("black",(0,.043,z),(0,.043,z+.0046),.0167,n=20)
        contour=[(.126,.016),(.161,.052),(.287,.054),(.309,.033),
                 (.305,-.019),(.277,-.019),(.271,.009),(.193,.003),(.161,-.012)]
        cheek(mat,contour,-.023,.023,.0033)
        for s in [-1,1]:
            conduit("gunmetal",[(s*.014,.008,.14),(s*.016,-.055,.271),
                       (s*.019,-.048,.299),(s*.018,.021,.297)],.0075,10)
            for z in [.176,.26,.289]:screw(.022,.031,z,s)
            cheek("rubber",[(.203,.021),(.245,.021),(.25,.038),(.202,.038)],.022*s,.024*s,.0007)
        box("rubber",(0,-.003,.31),(.054,.124,.024),.006,tilt=-.082)
        for j in range(11):
            box("gunmetal",(0,-.046+.0087*j,.323+.00071*j),(.043,.004,.004),.0015)
        box("leather",(0,.052,.219),(.052,.016,.137),.006)


def scattergun():
    stock("wood",True)
    finish("ShotgunStock")
    grip()
    receiver=[(-.198,.009),(-.198,.056),(-.181,.067),(.018,.067),(.045,.045),
              (.054,.023),(.041,.006),(.02,-.004),(-.171,-.004)]
    cheek("blued",receiver,-.026,.026,.0038)
    tube("gunmetal",(0,.05,.018),(0,.05,-.695),.016,n=36)
    tube("blued",(0,.009,-.164),(0,.009,-.642),.013,n=24)
    for s in [-1,1]:
        conduit("nickel",[(s*.014,.006,-.161),(s*.014,.006,-.442)],.0023,7)
    for z in [-.542,-.612]:
        for y,r in [(.009,.016),(.05,.019)]:
            tube("gunmetal",(0,y,z),(0,y,z+.016),r,n=24,bevel=.0014)
        box("gunmetal",(0,.027,z+.008),(.027,.027,.017),.0028)
        for s in [-1,1]:screw(.013,.029,z+.007,s)
    for z in [-.649,-.68]:
        tube("blued",(0,.05,z),(0,.05,z+.018),.018,n=24,bevel=.0013)
    bore(-.716,.05,.0196)
    knurl("gunmetal",0,.05,-.712,.0198,.01,21)
    # Blued ventilated shroud with two rows of recessed louvers.
    with assembly((0,.05,0)):
        turned("blued",[(-.503,.022),(-.504,.019),(-.497,.017),(-.182,.0167),(-.179,.022)],36)
    for s in (-1,1):
        for j in range(11):
            z=-.228-.024*j
            box("black",(.0218*s,.051,z),(.0021,.008,.015),.0009,tilt=-.287)
            box("gunmetal",(.02254*s,.055,z-.002),(.0022,.002,.015),.0004,tilt=-.287)
        for i in range(4):screw(.0242,.016,-.175+i*.062,s)
    box("blued",(0,.07,-.323),(.011,.009,.627),.0012)
    for i in range(17):box("gunmetal",(0,.065,-.053-.035*i),(.018,.009,.014),.001)
    cheek("black",[(-.14,.024),(-.139,.055),(-.034,.055),(-.022,.042),(-.042,.023)],.024,.027)
    box("nickel",(.027,.041,-.092),(.003,.022,.068),.001)
    tube("gunmetal",(.027,.046,-.063),(.049,.046,-.063),.006,n=14)
    tube("black",(.043,.046,-.063),(.053,.046,-.063),.009,n=16,bevel=.001)
    box("leather",(-.027,.034,-.081),(.009,.054,.162),.0031)
    for i in range(5):
        z=-.019-.031*i
        tube("red",(-.039,.012,z),(-.039,.062,z),.012,n=20)
        tube("brass",(-.039,.062,z),(-.039,.072,z),.0127,n=18)
        tube("brass",(-.039,.07,z),(-.039,.073,z),.0137,n=18,bevel=.00079)
        tube("leather",(-.039,.026,z),(-.039,.042,z),.0138,n=18)
        tube("nickel",(-.039,.073,z),(-.039,.0735,z),.0052,n=12)
        tube("charcoal",(-.039,.0735,z),(-.039,.074,z),.002,n=10)
        tube("paint",(-.039,.049,z),(-.039,.051,z),.0122,n=18)
    for i in range(7):
        box("gunmetal",(0,.033+i*.003,.048),(.045,.0016,.0019),.0004,tilt=.1)
    tube("black",(0,.059,.022),(0,.059,.044),.0049,n=12)
    blade(.012,-.641,.091,.073)
    finish("shotgun")
    rings=[]
    for i in range(48):
        f=i/47
        r=.029-(.0021 if i%3==1 else 0.)-.006*abs(2*f-1.)**5
        rings.append([(r*cos(tau*j/24),-.001+(r+.0012)*sin(tau*j/24),-.197-.229*f) for j in range(24)])
    loft("wood",rings,True,.00045)
    for z in [-.199,-.422]:
        tube("blued",(0,-.001,z),(0,-.001,z-.011),.026,n=24,bevel=.002)
    finish("Pump")


def rail(z1,z2,y):
    box("black",(0,y,(z1+z2)*.5),(.025,.011,abs(z1-z2)),.002)
    count=int(abs(z2-z1)/.012)
    for i in range(count):
        z=z1+(z2-z1)*(i+.5)/count
        box("gunmetal",(0,y+.006,z),(.034,.005,.007),.0013)


def sight(z,height,base,rounds=False):
    box("charcoal",(0,base+.008,z),(.064,.016,.087),.0032)
    for s in [-1,1]:
        screw(.03,base+.01,z,s)
        box("black",(.028*s,base+.012,z),(.005,.014,.08),.0007)
    if rounds:
        with assembly((0,height,z)):
            turned("blued",[(-.028,.029),(-.028,.034),(-.024,.038),
                            (.023,.038),(.028,.033),(.028,.028),(.015,.026),(-.021,.026)],56)
            turned("nickel",[(.019,.026),(.019,.028),(.021,.028),(.021,.026)],48)
            turned("black",[(-.016,.026),(-.016,.029),(.016,.029),(.016,.026)],48)
            for j in range(28):
                a=tau*j/28
                box("rubber",(.038*cos(a),.038*sin(a),.004),(.0027,.0054,.024),.0007,roll=a)
            tube("optic",(0,0,-.019),(0,0,-.0192),.026,n=48)
            tube("black",(0,.033,0),(0,.043,0),.011,n=18)
            tube("brass",(0,.043,0),(0,.045,0),.008,n=18)
    else:
        # Chamfered upper corners, separate lens carrier and a thin
        # sacrificial hood leave an uninterrupted centre sight picture.
        for s in [-1,1]:
            for w,d,m in [(.033,.043,"gunmetal"),(.029,.03,"blued")]:
                with assembly((0,height,z)):
                    cheek(m,[(-d*.5,-.024),(-d*.5,.016),(-d*.24,.022),
                          (d*.33,.022),(d*.5,.013),(d*.5,-.024)],(w-.003)*s,(w+.003)*s,.0006)
                    box(m,(s*(w-.005),.023,0),(.006,.018,d*.93),.0015,roll=s*.733)
        box("blued",(0,height+.028,z),(.05,.007,.043),.0015)
        box("charcoal",(0,height-.024,z),(.071,.009,.043),.0015)
        box("optic",(0,height,z-.008),(.055,.046,.0004),0)
        for j in [-1,1]:
            for i in range(3):
                box("paint",(j*(.016+i*.003),height+.028,z+.0217),(.001,.0026,.001),0)
    for s in [-1,1]:
        tube("black",(s*.033,height-.008,z),(s*.044,height-.008,z),.0118,n=18)
        tube("nickel",(s*.044,height-.008,z),(s*.045,height-.008,z),.0094,n=18)
        for k in range(16):
            a=k*tau/16
            box("gunmetal",(.041*s,height-.008+.0115*sin(a),z+.0115*cos(a)),(.007,.0015,.0022),.0004,tilt=-a)
        screw(.044,height-.008,z,s)
        box("bead",(.021*s,height,z-.009),(.01,.0011,.0015),.0003)
    box("bead",(0,height-.018,z-.009),(.0011,.009,.002),.00024)


def carbine():
    # Reconditioned border carbine. The sand-coloured fore-end and stock
    # are from a different batch to the worn blue-black cast body.
    stock("webbing",False)
    finish("RifleStock")
    grip()
    contour=[(.047,.045),(.036,.065),(-.235,.065),(-.252,.047),
             (-.249,.011),(-.179,-.009),(-.068,.001),(-.025,-.004),
             (.019,.002),(.041,.014)]
    cheek("blued",contour,-.028,.028,.0033)
    cheek("gunmetal",[(-.174,.008),(.019,.022),(.013,-.011),(-.062,-.014),
                      (-.086,-.028),(-.172,-.023),(-.192,.001)],-.023,.023,.0024)
    tube("blued",(0,.043,-.218),(0,.043,-.591),.014,n=26)
    tube("gunmetal",(0,.021,-.32),(0,.021,-.453),.0071,n=16)
    for z in [-.221,-.399,-.444,-.497,-.522]:
        tube("gunmetal",(0,.043,z),(0,.043,z-.013),.0183,n=20,bevel=.0011)
    for i in range(12):
        z=-.456-.0033*i
        tube("black",(0,.043,z),(0,.043,z-.0015),.015,n=20)
    for s in [-1,1]:
        cheek("webbing",[(-.222,.056),(-.246,.067),(-.379,.064),(-.402,.046),
             (-.388,.0),(-.366,-.014),(-.23,-.014),(-.22,.009)],s*.012,s*.032,.003)
        for i in range(7):
            z=-.24-.021*i
            box("black",(.0321*s,.047,z),(.0019,.009,.015),.001,tilt=.21)
            box("gunmetal",(.033*s,.05,z-.003),(.002,.002,.014),.0006,tilt=.21)
        for i in range(13):
            z=-.24-i*.0116
            box("black",(.032*s,.003,z),(.006,.023,.006),.0013,tilt=.086)
        for z in [-.229,-.374]:
            screw(.032,.023,z,s)
        box("gunmetal",(.032*s,.031,-.298),(.005,.007,.099),.0014)
        for j in range(4):
            box("black",(.0337*s,.02,-.264-.02*j),(.003,.006,.011),.0012)
        cheek("blued",[(-.245,.012),(-.223,.023),(-.191,.023),(-.176,.013),
                       (-.171,.007),(-.202,-.004),(-.244,.001)],s*.021,s*.029,.0017)
        for p in [-.011,-.138,-.203]:screw(.0274,.018,p,s)
        for j in range(2):
            box("gunmetal",(.028*s,.057-.026*j,-.098),(.0038,.0037,.194),.0008)
        tube("gunmetal",(.028*s,.006,.01),(.037*s,.006,.01),.011,n=19)
        box("nickel",(.035*s,.001,-.001),(.009,.008,.034),.0019,tilt=-.427)
        screw(.035,.006,.01,s)
    for s in [-1,1]:
        tube("blued",(s*.013,-.011,-.232),(s*.013,-.011,-.375),.013,n=14)
    box("webbing",(0,-.011,-.307),(.049,.019,.149),.005)
    # Bolt race, sprung cover, extractor port and charging catch.
    cheek("black",[(-.173,.051),(-.041,.052),(-.031,.041),(-.043,.033),(-.175,.033)],
          .026,.031,.0017)
    cheek("nickel",[(-.084,.051),(-.045,.051),(-.034,.041),(-.044,.034),(-.084,.034)],
          .03,.0318,.0007)
    tube("gunmetal",(.029,.043,-.064),(.053,.043,-.064),.006,n=16)
    tube("black",(.048,.043,-.064),(.061,.043,-.064),.0084,n=15,bevel=.001)
    for j in range(3):
        box("black",(-.0284,.044,-.043-j*.048),(.003,.015,.037),.00081)
        box("gunmetal",(-.0296,.044,-.043-j*.048),(.003,.011,.033),.0008)
    # Exposed tabs on the folded dust cover and a worn brass index plate.
    plate=[(-.176,.011),(-.083,.007),(-.072,-.02),(-.092,-.031),(-.173,-.027)]
    cheek("gunmetal",plate,-.028,.028,.0024)
    cheek("brass",[(-.161,.004),(-.101,.004),(-.104,-.016),(-.16,-.017)],-.028,-.029,.00049)
    for j in range(9):
        box("charcoal",(-.0295,-.006,-.151+j*.0054),(.001,.007 if j%4 else .012,.0016),0)
    box("charcoal",(0,.058,.033),(.068,.019,.014),.003)
    for i in range(9):
        box("black",(-.025+.006*i,.057,.041),(.002,.013,.002),.0003)
    rail(-.39,.021,.067)
    sight(-.109,.129,.081)
    # Muzzle shroud, contrasting retaining key and open sight protector.
    tube("blued",(0,.043,-.52),(0,.043,-.59),.024,n=32,bevel=.002)
    for i in range(4):
        z=-.544-i*.013
        for j in range(6):
            with assembly((0,.043,z),roll=j*pi/3):
                box("black",(0,.0236,0),(.015,.0021,.007),.00087)
    bore(-.608,.043,.024,"gunmetal")
    box("blued",(0,.042,-.413),(.034,.048,.026),.003)
    box("blued",(0,.076,-.414),(.009,.039,.009),.001)
    tube("nickel",(0,.081,-.411),(0,.096,-.411),.0024,n=10)
    finish("rifle")
    # Raised corrugations follow the curved magazine jacket down to its shoe.
    def body(t):
        return -.019-.152*t,-.123-.053*t*t
    rows=[]
    for j in range(13):
        y,z=body(j/12)
        rows.append([(x,y,z+d) for x,d in [(-.019,-.042),(-.014,-.05),
                     (.014,-.05),(.019,-.042),(.019,.042),(.014,.047),
                     (-.014,.047),(-.019,.042)]])
    loft("blued",rows,False,.0013)
    for s in [-1,1]:
        for dz in [-.032,-.014,.003,.021,.034]:
            path=[]
            for i in range(9):
                y,z=body(.162+.098*i)
                path.append((.0184*s,y,z+dz))
            conduit("gunmetal",path,.0025,8)
    with assembly((0,-.164,-.173),tilt=-.351):
        box("black",(0,-.002,.002),(.046,.017,.112),.002)
        for i in range(6):
            box("webbing",(0,.004,-.041+i*.016),(.048,.005,.006),.001)
    with assembly((0,-.108,-.145),tilt=-.282):
        box("webbing",(0,.001,.0),(.047,.025,.106),.0026)
        box("leather",(0,-.009,0),(.048,.009,.105),.001)
    finish("Magazine")


def induction():
    # Salvaged pulsed rail tool. The shoulder frame still carries its
    # insulating boot and the laced leather pad of the old line crew.
    for s in [-1,1]:
        conduit("blued",[(s*.016,.044,.025),(s*.016,.041,.088),
                (s*.014,.027,.231),(s*.013,.027,.267),(s*.014,-.073,.273),
                (s*.014,-.069,.226),(s*.014,.006,.123),
                (s*.016,.014,.054),(s*.016,.017,.025)],.009,16)
        cheek("gunmetal",[(.103,.029),(.101,-.001),(.18,-.047),(.23,-.064),
                (.222,-.037),(.173,-.015),(.151,.029)],.01*s,.017*s)
        cheek("black",[(.126,.012),(.131,-.004),(.198,-.046),(.191,-.034)],.015*s,.018*s)
        cheek("red",[(.028,.052),(.067,.061),(.096,.039),(.092,.005),
                    (.041,-.001),(.028,.011)],s*.01,s*.026,.0024)
        for z,h,x in [(.056,.036,.026),(.08,.018,.026),(.135,.013,.017),(.196,-.04,.017)]:screw(x,h,z,s)
    with assembly((0,.032,.19),tilt=.099):
        box("leather",(0,.008,0),(.062,.048,.161),.012)
        for z in [-.068,.06]:
            box("hide",(0,.006,z),(.066,.057,.017),.005)
            for s in [-1,1]:
                box("brass",(s*.033,-.003,z),(.003,.009,.018),.0008)
        for i in range(13):
            for s in [-1,1]:box("seam",(.031*s,.013,-.056+.0086*i),(.0016,.0016,.0047),.0002)
    with assembly((0,-.023,.279),tilt=.101):
        box("gunmetal",(0,0,0),(.052,.132,.022),.008)
        box("rubber",(0,.001,.014),(.056,.136,.025),.008)
        for k in range(13):
            box("black",(0,.055-.009*k,.026),(.046,.005,.005),.0015)
    finish("CoilStock")
    grip("leather")
    cheek("blued",[(.047,.053),(.041,.017),(.017,-.006),(-.063,-.009),
            (-.086,-.031),(-.177,-.031),(-.205,.002),(-.274,.004),
            (-.306,.028),(-.306,.064),(-.247,.088),(-.207,.098),
            (-.033,.098),(.028,.082)],-.031,.031,.0033)
    with assembly((0,.058,0)):
        # Floating bus bars, ceramic seats, wound copper sections and
        # two full-length tie rods carry the induction stack.
        tube("black",(0,0,-.261),(0,0,-.682),.024,n=32)
        for s in [-1,1]:
            box("nickel",(.022*s,0,-.474),(.014,.038,.401),.0011)
            box("glow",(0,.024*s,-.472),(.008,.004,.398),.0009)
            for t in [-1,1]:
                tube("blued",(.036*s,.028*t,-.642),(.036*s,.028*t,-.245),.0041,n=14)
        for j in range(5):
            z=-.625+j*.0669
            with assembly((0,0,z)):
                turned("blued",[(0,.026),(0,.037),(.007,.041),(.014,.041),(.016,.033),
                              (.042,.033),(.044,.041),(.052,.041),(.059,.036),(.059,.026)],28)
                for i in range(6):
                    d=.017+.00441*i
                    turned("copper",[(d-.0024,.032),(d-.0024,.036),(d-.0012,.038),
                                   (d+.0013,.038),(d+.0025,.036),(d+.0025,.032)],20)
                turned("glow",[(.004,.039),(.004,.041),(.006,.041),(.006,.039)],24)
                for s in [-1,1]:
                    for t in [-1,1]:
                        box("gunmetal",(.034*s,.027*t,.0295),(.017,.009,.055),.0016,roll=s*t*.679)
        for z,wide in [(-.656,.049),(-.317,.053),(-.284,.056)]:
            with assembly((0,0,z)):
                turned("gunmetal",[(-.002,.024),(-.002,wide-.006),(.004,wide),
                        (.017,wide),(.026,wide-.005),(.026,.024)],12,.001)
                for s in [-1,1]:
                    for t in [-1,1]:
                        tube("nickel",(.036*s,.028*t,-.004),(.036*s,.028*t,.002),.007,n=6,bevel=.0005)
        turned("blued",[(-.705,.021),(-.705,.028),(-.7,.034),(-.682,.034),
                       (-.678,.038),(-.659,.038),(-.65,.033),(-.65,.023)],12,.0007)
        bore(-.704,0,.023)
        for s in [-1,1]:
            for t in [-1,1]:
                box("nickel",(.033*s,.015*t,-.684),(.012,.009,.051),.0018,roll=t*s*.393)
            cheek("red",[(-.656,.012),(-.618,.021),(-.599,.021),(-.586,.009),(-.565,.008),
                    (-.561,-.005),(-.609,-.026),(-.637,-.026),(-.656,-.017)],s*.039,s*.05,.0027)
            screw(.05,.002,-.641,s)
            screw(.05,-.011,-.616,s)
    # Contoured enamel shrouds sandwich a black finned heat exchanger.
    for s in [-1,1]:
        cheek("red",[(.017,.068),(-.016,.089),(-.162,.093),(-.21,.086),(-.247,.064),
               (-.262,.038),(-.234,.022),(-.122,.024),(-.089,.013),
               (-.025,.017),(.018,.036)],.024*s,.044*s,.0041)
        cheek("gunmetal",[(-.143,.074),(-.196,.074),(-.227,.056),(-.217,.037),
                          (-.122,.037)],.042*s,.046*s)
        for j in range(9):
            z=-.141-.0084*j
            box("black",(.0466*s,.054,z),(.004,.025,.0054),.00096,tilt=.412)
        for z,h in [(-.004,.053),(-.111,.08),(-.192,.082),(-.23,.038),(-.091,.027)]:screw(.0431,h,z,s)
        for j in range(2):
            z=-.103-j*.016
            box("paint",(.044*s,.053,z),(.0011,.038,.0073),.0002,tilt=.431)
        # Armoured conduits bend around the front collar.
        for j,mat in enumerate(["black","copper"]):
            trace=[(-.203,.021),(-.229,.011),(-.27,.01),(-.302,.02),(-.318,.041),(-.318,.062),
                 (-.324,.079),(-.347,.094),(-.379,.097),(-.395,.084)]
            conduit(mat,[(s*(.048-j*.011),y+j*.003,z) for z,y in trace],.0047,12)
            for z,h in [(-.236,.012),(-.265,.012),(-.359,.095)]:
                tube("gunmetal",(s*(.048-j*.011),h+j*.003,z),(s*(.048-j*.011),h+j*.003,z+.012),.0071,n=12)
        # Galvanometer with separate bezel, tick marks and a red hand.
        with assembly((.043*s,.055,-.052),yaw=s*pi*.5):
            turned("brass",[(0,.02),(0,.024),(.006,.024),(.008,.021),(.008,.019),(.003,.019)],32)
            tube("paint",(0,0,0),(0,0,.005),.02,n=32)
            for k in range(13):
                a=.36+2.43*k/12
                box("charcoal",(.016*cos(a),.016*sin(a),.0054),(.0034,.0014,.0008),0,roll=a)
            box("red",(.005,.005,.0062),(.017,.0012,.0011),0,roll=.89)
            tube("blued",(0,0,.005),(0,0,.007),.0028,n=12)
        cheek("black",[(-.188,.008),(-.202,-.022),(-.241,-.022),(-.289,.016),
                     (-.286,.022),(-.218,.031)],s*.004,s*.034,.002)
        for j in range(5):box("rubber",(.032*s,.002,-.206-.01*j),(.007,.033,.007),.0015,tilt=.091)
    rail(-.225,-.008,.096)
    sight(-.129,.149,.104,True)
    finish("rail_p")

    # Detachable power cell with a screw collar and a protected sight glass.
    with assembly((0,0,-.136),tilt=-pi*.5):
        turned("gunmetal",[(-.009,.026),(-.019,.036),(-.045,.036),(-.051,.03),
              (-.133,.03),(-.137,.034),(-.151,.034),(-.156,.028),(-.156,.011),(-.009,.011)],28)
        turned("glow",[(-.055,.029),(-.055,.031),(-.126,.031),(-.126,.029)],24)
        for i in range(7):
            a=tau*i/7.
            box("charcoal",(.033*cos(a),.033*sin(a),-.089),(.0064,.022,.097),.002,roll=a)
        for z,m in [(-.039,"brass"),(-.052,"nickel"),(-.129,"brass"),(-.134,"gunmetal")]:
            tube(m,(0,0,z),(0,0,z-.005),.036,n=26,bevel=.0011)
        tube("rubber",(0,0,-.148),(0,0,-.159),.035,n=26,bevel=.002)
        knurl("black",0,0,-.151,.034,.014,24)
    finish("Cell")


def spent():
    # Empty casings only. The axis follows the weapon's local -Z. The origin
    # is at the centre of mass so that the casing can come to rest on its side.
    for name,r,length,hull in [("LongCase",.0063,.049,"brass"),("RedCase",.0107,.067,"red"),
                               ("ShortCase",.0067,.031,"brass")]:
        rear=length*.5
        turned("brass",[(rear,.27*r),(rear,r*1.082),(rear-.002,r*1.082),(rear-.0023,r*.855),
                      (rear-.0037,r*.83),(rear-.004,r),(rear-.011,r),(rear-.011,.81*r)],18)
        tube("nickel",(0,0,rear-.004),(0,0,rear+.0001),r*.446,n=14)
        tube("black",(0,0,rear),(0,0,rear+.0002),r*.127,n=10)
        lip=r*.664 if name=="LongCase" else r
        turned(hull,[(rear-.01,r),(-rear+.01,r),(-rear+.0054,lip),(-rear,lip),
                     (-rear,.867*lip),(-rear+.009,.867*lip),(rear-.007,.865*r)],20)
        tube("black",(0,0,-rear+.006),(0,0,-rear+.008),.875*lip,n=16)
        finish(name)
