"""Model a local grey-backed gull, 1.49 m span, with folding flight feathers."""
from math import cos, sin, tau, pi
from pathlib import Path

from mesh_parts import assembly, bake_rubbing, bpy, finish, loft, palette, tube
from mathutils import Vector, noise

palette(snow="e9e5dc",down="c4c6c6",mantle="848e97",pearl="969fa6",slate="636a74",
        primary="2d3139",beak="e6a72e",tip="b34222",web="c47b52",iris="fee499",eye="17191e")


def shape(stock,stations,n=22):
    if len(stations)>3:
        # Cardinal contours preserve the brow and the curve of the chest.
        control=[Vector(p) for p in stations]
        stations=[]
        for j in range(len(control)-1):
            a,b=control[j],control[j+1]
            v=(b-control[max(0,j-1)])*.47
            w=(control[min(j+2,len(control)-1)]-a)*.47
            for t in (0.,.333,.667):
                stations.append(a+(b-a)*t*t*(3-2*t)+v*t*(1-t)**2-w*(1-t)*t*t)
        stations.append(control[-1])
    loft(stock,[[(w*cos(i*tau/n),y+h*sin(i*tau/n),z) for i in range(n)]
                for z,y,w,h in stations],True)


def body():
    shape("snow",[(-.221,.234,.019,.024),(-.196,.234,.064,.077),(-.158,.243,.082,.106),(-.109,.221,.098,.11),
                  (-.046,.196,.109,.108),(.029,.187,.105,.098),(.133,.182,.083,.076),
                  (.216,.166,.058,.047),(.27,.159,.045,.009)])
    shape("mantle",[(-.099,.269,.051,.023),(-.018,.255,.099,.05),(.082,.229,.095,.059),
                    (.173,.2,.076,.051),(.28,.173,.035,.014)])
    for i in range(9):
        x=(i-4)*.015
        with assembly((x,.172+.009*cos(i*1.482),.146),yaw=x*2.633,tilt=.146):
            shape("snow" if i%3 else "down",[(.0,.004,.013,.005),(.131,.0,.021,.008),
                    (.179,-.004,.014,.003),(.191,-.004,.002,.001)],8)
    finish("Body")
    shape("snow",[(-.263,.345,.021,.029),(-.249,.348,.047,.051),(-.211,.349,.067,.074),
         (-.156,.349,.077,.078),(-.109,.321,.072,.091),(-.086,.283,.069,.083),(-.055,.245,.061,.067)])
    shape("beak",[(-.346,.321,.002,.004),(-.337,.341,.009,.016),(-.31,.35,.021,.017),
            (-.277,.348,.026,.02),(-.233,.348,.036,.023)],11)
    shape("web",[(-.334,.325,.004,.001),(-.309,.327,.019,.012),(-.282,.326,.022,.008),
            (-.243,.325,.029,.013)],11)
    for s in [-1,1]:
        with assembly((s*.064,.364,-.204),yaw=pi*.5*s):
            shape("web",[(-.006,.0,.014,.012),(.005,0.,.012,.011)],11)
            shape("iris",[(.005,.0,.01,.01),(.008,.0,.009,.009)],11)
            shape("eye",[(.007,.0,.006,.006),(.009,.0,.005,.005)],12)
            tube("snow",(.002,.003,.009),(.002,.003,.01),.0014,n=7)
        tube("tip",(.019*s,.326,-.301),(.02*s,.326,-.307),.005,n=8)
        tube("slate",(.024*s,.354,-.27),(.023*s,.353,-.281),.003,n=6)
    finish("Head",(0.,.26,-.112))
    for s in [-1,1]:
        x=s*.049
        tube("web",(x,.131,-.012),(x,.082,.012),.012,.008,n=8)
        tube("web",(x,.088,.013),(x,.019,-.006),.009,.006,n=8)
        loft("web",[[(x+.012,y,.004),(x+.042,y,-.052),(x,y,-.077),(x-.037,y,-.058),(x-.009,y,.003)] for y in [.002,.007]])
        for n in range(-1,2):
            tube("web",(x,.012,.0),(x+.041*n,.007,-.081+.018*abs(n)),.008,.004,n=7)
        tube("web",(x,.058,.005),(x,.052,.005),.011,n=9)
    finish("Feet",(0.,.113,.0))


def wings(s,side):
    # Each wrist and each shoulder is a separate pivot. Layer the rows
    # of primaries, secondaries and coverts instead of stretching one sheet.
    def airfoil(m,sections):
        loft(m,[[(s*x,y+sin(i*tau/12)*h,z+cos(i*tau/12)*d) for i in range(12)]
                for x,y,z,h,d in sections],True)
    airfoil("mantle",[(.043,.246,-.05,.035,.073),(.123,.26,-.037,.041,.1),
                      (.229,.273,-.032,.032,.111),(.339,.291,-.09,.022,.091),(.396,.291,-.13,.016,.059)])
    for i in range(11):
        f=i/11.
        x=.092+.259*f
        z=.168-.157*f
        y=.254+.032*f
        with assembly((s*x,y,-.041-.036*f),yaw=-s*(.068+.33*f)):
            shape("pearl" if i%2 else "mantle",[(0.,0.,.028,.017),(z*.64,-.013,.029,.008),
                  (z,-.032,.021,.005),(z+.018,-.039,.006,.002)],8)
            shape("snow",[(z-.003,-.031,.021,.006),(z+.021,-.04,.004,.002)],8)
    finish("Inner"+side,(.071*s,.251,-.042))
    airfoil("mantle",[(.35,.288,-.106,.021,.073),(.413,.281,-.112,.022,.084),
             (.529,.255,-.056,.013,.099),(.617,.231,-.023,.007,.061)])
    for i in range(10):
        f=i/9
        x=.347+.168*f
        dz=.146+.026*f
        dx=.032+.224*f
        y=.272-.028*f
        def shaft(t,width):
            return (x+dx*t,y-.084*t*t+.016*t,-.117+dz*t+.031*t*t,width*.18,width)
        airfoil("primary" if i>3 else "slate",[shaft(0.,.031),shaft(.49,.043),
                shaft(.879,.022),shaft(1.,.005)])
        if i>3:airfoil("snow",[shaft(.921,.017),shaft(1.01,.004)])
    finish("Tips"+side,(.376*s,.289,-.118))
    # The resting contour encloses the elbow with overlapping slaty tips.
    with assembly((s*.091,.22,-.051),yaw=-s*.117):
        shape("mantle",[(0,.041,.014,.018),(.037,.018,.039,.061),(.118,.009,.041,.063),
          (.199,-.021,.037,.052),(.271,-.021,.023,.039),(.295,-.028,.009,.016)])
        # Short overlapping scapulars cover the wrist, while the
        # darker folded primaries cross in a taper above the white tail.
        for i in range(8):
            f=i/7
            x=.019+.023*sin(pi*f)
            y=.053-.099*f
            with assembly((s*x,y,.0),yaw=-s*(.123+.071*f)):
                length=.339+.054*f
                shape("primary",[(.137,.0,.008,.012),(.251,-.036+.021*f,.014,.017),
                    (length-.005,-.072+.085*f,.007,.011),(length+.014,-.073+.084*f,.001,.002)],10)
                shape("snow",[(length-.011,-.07+.083*f,.009,.006),
                    (length+.015,-.073+.084*f,.003,.004)],8)
        for j in range(3):
            for i in range(8):
                f=(i+.34*sin(j*3.775))*.136
                y=.061-.109*f
                x=.018+.022*sin(pi*f)+.0035*j
                z=.127-.04*j+.009*sin(i*1.416)
                drop=.037-.025*f
                length=.164-.027*j-.024*f
                with assembly((s*x,y,z),yaw=-s*(.153-.075*j)):
                    shape("pearl" if i%3==0 else "mantle",[(0.,.0,.008,.016),
                        (length*.58,-drop*.65,.014,.016),(length,-drop,.006,.01),
                        (length+.009,-drop,.002,.003)],8)
    finish("Fold"+side,(s*.071,.251,-.042))


body()
wings(-1,"L")
wings(1,"R")
# One vertex-painted surface per moving piece. Warm/cool variation and
# ambient contact shadows stay attached to the quills through the wingbeat.
bake_rubbing(.053)
feathers=bpy.data.materials.new("Plumage")
feathers.diffuse_color=(1.,1.,1.,1.)
for obj in bpy.context.scene.objects:
    data=obj.data
    colours=data.color_attributes.active_color
    painted=set()
    for face in data.polygons:
        material=data.materials[face.material_index]
        for k in face.vertices:
            p=data.vertices[k].co
            tone=material.diffuse_color
            tint=noise.noise(Vector((p.x*139.,p.y*35.,p.z*148.)))
            # Shading is assigned once per vertex even at shared face borders.
            if k in painted:continue
            painted.add(k)
            light=(.37+.63*colours.data[k].color[1])*(.895+.112*tint)
            colours.data[k].color=(tone[0]*light,tone[1]*light,tone[2]*light,1.)
        face.material_index=0
        face.use_smooth=True
    data.materials.clear()
    data.materials.append(feathers)
dest=Path(__file__).resolve().parents[1]/"godot/assets/people/harbour_gull.glb"
bpy.ops.export_scene.gltf(filepath=str(dest),export_format="GLB",export_animations=False,export_yup=True,export_vertex_color="ACTIVE")
