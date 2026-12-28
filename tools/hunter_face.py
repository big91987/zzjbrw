"""The hunter's head. Sculpt in mm around the Head pivot, +Z towards camera."""
import numpy as np


def curve(y, profile):
    """Cubic ring profiles, with one common tangent on either side of a knot."""
    h, *columns = np.array(profile, float).T
    i = np.clip(np.searchsorted(h, y) - 1, 0, len(h) - 2)
    span = h[i + 1] - h[i]
    t = np.clip((y - h[i]) / span, 0., 1.)
    for a in columns:
        slope = np.gradient(a, h)
        yield (a[i] + (a[i + 1] - a[i]) * t*t*(3 - 2*t)
               + span*t*(1-t) * ((1-t)*slope[i] - t*slope[i+1]))


# Height, half-width, front and back of the jaw, cheekbones and cranium.
SKULL = [
    (-68, .2, 86, 85), (-65, 11.5, 94, 70), (-60, 20.4, 99, 47),
    (-51, 33.7, 102, 16), (-38, 50.1, 104, -24), (-29, 58.6, 105, -48),
    (-9, 66.8, 106, -79), (16, 74.9, 106, -95), (38, 78, 105, -101),
    (61, 78.5, 109, -103), (86, 76, 108, -101), (113, 71, 95, -91),
    (134, 60, 74, -71), (151, 38, 46, -45), (161, .2, 2, 1)]


def features(x, y):
    # A short bridge, a sharply turned nose tip and very little lip projection.
    def plane(X, Y, w, h):
        return np.exp(-(((abs(x)-X)/w)**2 + ((y-Y)/h)**2))
    tip = np.exp(-(x/7.2)**2 - ((y+2.6)/np.where(y>-2.6, 15., 5.4))**2)
    return (10.7*tip + 10.2*plane(0, 13, 7.1, 24) + 2.4*plane(7, -4, 3.9, 3)
            + 3.3*plane(0, -22, 18, 3.4) + 3.6*plane(0, -28, 15, 4.2)
            + 3.7*plane(44, 11, 19, 16) - 3.6*plane(32, 38, 23, 14)
            + 2.5*plane(30, 58, 25, 9) - 1.7*plane(54, -12, 10, 14)
            - 1.46*plane(23, -24, 6, 5) - 2.9*plane(0, -36, 15, 5.5))


def depth(x, y):
    width, front, rear = curve(y, SKULL)
    c = np.maximum(.0, 1.-(x/width)**2)
    return front + .5*(front-rear)*(c**.39 - 1.) + features(x, y)


def face_normals(normals, relative):
    # Project the lids, moving lip margins and brow onto a common lighting
    # surface. Keep the sculpted silhouette but relax the short bridge and
    # nostrils so a grazing key light cannot paint a black triangle here.
    x, y, z = relative.T * 1000.
    mask = (abs(x)<63.) & (y>-47.) & (y<70.) & (z>53.)
    x, y = x[mask], y[mask]
    def planar(px, py):
        nose = np.exp(-(px/21.)**2-((py-2.)/21.)**2)
        return depth(px,py) - (.43+.373*nose)*features(px,py)
    dx = planar(x-.5, y) - planar(x+.5, y)
    dy = planar(x, y-.5) - planar(x, y+.5)
    n = np.column_stack((dx, dy, np.ones_like(x)))
    fade = np.clip((63.-abs(x))/6.,0.,1.)*np.clip((y+47.)/9.,0.,1.)
    n = (1.-fade[:,None])*normals[mask]+fade[:,None]*n
    normals[mask] = n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)


def grid(columns, rows):
    return np.meshgrid(np.linspace(0., 1., columns+1), np.linspace(0., 1., rows+1))


class Surface:
    def __init__(self):
        self.patches = []
        self.triangles = []
        self.poses = {}
        self.count = 0

    def patch(self, x, y, z, colour, uv=None, weight=1., poses=None, flip=False):
        rows, cols = x.shape
        v = np.arange(rows*cols).reshape(x.shape)[:-1, :-1].ravel() + self.count
        indices = v[:, None] + [0, 1, cols, cols, 1, cols+1]
        tri = indices.reshape(-1, 3)
        self.triangles.append(tri[:, ::-1] if flip else tri)
        self.count += x.size
        xyz = np.stack((x, y, z), -1)
        if uv is None:
            uv = np.stack((x, y), -1)*.002 + .5
        for name, delta in (poses or {}).items():
            self.poses.setdefault(name, []).append((self.count-x.size, self.count, delta.reshape(-1, 3)))
        self.patches.append(np.column_stack((
            xyz.reshape(-1, 3), uv.reshape(-1, 2), np.broadcast_to(colour, xyz.shape).reshape(-1, 3),
            np.broadcast_to(weight, x.shape).ravel())))

    def arrays(self, pivot, ids):
        data = np.concatenate(self.patches)
        bones = np.tile([ids["Head"], ids["Neck"], ids["Chest"], 0], (len(data), 1))
        weights = np.zeros_like(bones, dtype=float)
        weights[:, 0] = data[:, 8]
        # The open collar moves with the chest. Only the upper neck turns
        # with the head when the torso and gaze point different ways.
        chest = np.clip((-data[:, 1]-72.)/133., 0., 1.)
        weights[:, 2] = chest*chest*(3.-2.*chest)*(1.-weights[:, 0])
        weights[:, 1] = 1. - weights[:, 0] - weights[:, 2]
        morphs = {}
        for name, patches in self.poses.items():
            shift = np.zeros((self.count, 3))
            for start, end, delta in patches:
                shift[start:end] = delta*.001
            morphs[name] = shift
        return (pivot + data[:, :3]*.001, data[:, 3:5], np.concatenate(self.triangles),
                bones, weights, data[:, 5:8], morphs)


# The lip seam is a pair of matching boundary loops in the skull. The
# mandible, lip rims and the inside of the mouth share these same vertices.
def skull(skin, ink):
    base = [1., .641, .47]
    edges = []
    mouth_columns = 18  # Half-width measured along a ring of the skull.
    for upper in (False, True):
        heights = (np.r_[np.linspace(-24., 67., 52), np.linspace(70., 161., 28)]
                   if upper else np.linspace(SKULL[0][0], -24., 27))
        column, y = np.meshgrid(np.arange(-80, 81), heights)
        a = np.pi*column/80.
        a -= .48*np.sin(a)
        c = np.cos(a)
        r = column/mouth_columns
        middle = np.clip(1.-r*r, 0., 1.)**.86
        lip = np.exp(-((y+24.)/9.)**2) * np.clip(2.-abs(r), 0., 1.)
        # Keep the corners joined. Neither the face nor the inside of
        # the mouth is a decal. Even a profile shows the lip projection.
        y = y + lip*(-.87*r*r+.39*r-.58-.21*np.cos(2.*np.pi*r))
        width, front, rear = curve(y, SKULL)
        x = width*np.sin(a)
        z = .5*(front+rear + (front-rear)*np.sign(c)*abs(c)**.78)
        z += np.where(c>0., features(x, y), 0.)
        z += middle*lip*.8
        uv = .5 + np.stack((x, y+np.minimum(0., c)*340.), -1)*.002
        # Deform the whole cheek around the commissure, with a stronger
        # pull on the wearer's left. Jaw opening rotates the chin back.
        corner = np.exp(-((abs(x)-23.)/14.)**2 - ((y+23.)/14.)**2)*np.maximum(c, 0.)
        cheek = np.exp(-((abs(x)-36.)/19.)**2 - ((y+6.)/17.)**2)*np.maximum(c, 0.)
        pull = corner*(.8+.326*np.sign(x))
        hinge = np.clip((-y-13.)/39., 0., 1.) * np.clip((z+30.)/118., 0., 1.)
        aperture = middle*np.exp(-((y+24.)/15.)**2)
        poses = {
            "Smile": np.stack((x*.154*pull, 6.98*pull+3.04*cheek,
                               1.32*cheek-1.35*pull), -1),
            "Press": np.stack((-x*.065*corner, -3.24*corner+.48*middle*lip,
                               .5*corner-.85*lip), -1),
            "JawOpen": np.stack((-.044*x*aperture, -7.6*hinge+aperture*(2.4 if upper else -9.6),
                                 -3.67*hinge-.78*aperture), -1)}
        rest = np.stack((x, y, z), -1)
        skin.patch(x, y, z, base, uv, poses=poses)
        row = 0 if upper else -1
        edges.append({name: value[row, abs(r[row]) <= 1.] for name, value in {"rest": rest, **poses}.items()})

    def lining(layers, colour):
        fade = np.maximum(.0, 1.-np.linspace(-1.,1.,len(edges[0]["rest"]))**2)**.63
        shapes = {}
        for name, bottom in edges[0].items():
            top = edges[1][name]
            rows = []
            for v, inset, lift in layers:
                p = bottom*(1.-v) + top*v
                if name == "rest":
                    p[:, 1] += lift*fade
                    p[:, 2] -= inset*fade
                rows.append(p)
            shapes[name] = np.array(rows)
        ink.patch(*shapes.pop("rest").transpose(2,0,1), colour, poses=shapes)

    # Rolled upper and lower lips, a recessed dental arch and tongue.
    # The light enamel is tucked behind the top lip at rest.
    lining([(0.,-.49,-1.34),(0.,-.74,.0),(.08,.65,.0),(.14,2.9,.0),(.22,5.1,.0),(.35,6.8,.0),
            (.54,8.6,.0),(.72,7.4,.0),(.83,4.9,.0),(.92,1.8,.0),(1.,-.77,.0),(1.,-.44,1.47)],
           np.array([[.201,.067,.043],[.095,.014,.018],[.128,.025,.028],[.12,.019,.022],
                     [.194,.045,.054],[.153,.029,.048],[.037,.004,.014],[.048,.007,.013],
                     [.066,.015,.02],[.092,.019,.021],[.06,.007,.01],[.087,.024,.016]])[:,None,:])
    lining([(.74,5.95,.82),(.81,4.3,.83),(.85,3.65,.86),(.89,2.8,.91)],
           np.array([[.23,.105,.093],[.671,.441,.352],[.58,.38,.29],[.162,.051,.046]])[:,None,:])


def head(skin, ink):
    skull(skin, ink)
    base = np.array([1., .641, .47])
    u, v = grid(76, 45)
    a, y = (2.*u-1.)*np.pi, -207.+214.*v
    width, front, rear = curve(y, [
        (-207, 105, 39, -91), (-161, 96, 30, -96), (-133, 71, 36, -91),
        (-98, 54, 41, -80), (-57, 46, 43, -72), (-28, 46, 44, -64), (7, 49, 48, -63)])
    x = width*np.sin(a)
    z = .5*(front+rear + (front-rear)*np.cos(a))
    # Two oblique muscles run from the mastoid down to the collarbones.
    front = np.maximum(0., np.cos(a))
    tendon = front*np.exp(-((abs(x)-21.-.39*(y+130.))/7.)**2 - ((y+104.)/60.)**2)
    notch = np.exp(-(x/19.)**2 - ((y+159.)/12.)**2)*front
    z += 3.2*tendon - 3.*notch
    follow = np.clip((y+165.)/139., 0., 1.)
    # A warm occlusion wedge underneath the moving chin. Leave a narrow
    # bounce along the jaw and taper it out over the side of the neck.
    shadow = np.clip((y+108.-.68*abs(x))/12.,0.,1.)*front**.7
    shade = .86-.34*shadow-.19*np.exp(-((y+58.)/31.)**2)+.076*tendon-.14*notch
    skin.patch(x, y, z, shade[:,:,None]*base*[1.,.89,.846], np.zeros((*x.shape, 2)),
               follow*follow*(3.-2.*follow))
    # The rolled rim, bowl and lobe of each ear are a single continuous patch.
    for side in (-1., 1.):
        u, r = grid(42, 19)
        a = 2.*np.pi*u
        roll, hue = curve(r, [(0., 2, .59), (.32, 4, .57), (.58, 2.5, .69),
                               (.79, 7, 1.), (.9, 6, .95), (1., -4., .81)])
        y = 13.+28.3*r*np.sin(a)
        spread = 17.*r*np.cos(a) + (y-13.)*.25
        ridge = np.exp(-((r-.51-.084*np.sin(2.*a))/.096)**2)*np.clip((y-7.)/13.,0.,1.)
        hollow = np.exp(-((spread+3.6)/5.1)**2-((y-14.)/8.3)**2)
        roll += 2.8*ridge-3.*hollow
        fold = np.exp(-((r-.68-.056*np.sin(3.*a))/.067)**2)
        hue *= 1.+.19*ridge-.54*hollow-.68*fold
        hue *= 1.-.34*np.clip((r-.91)/.06,0.,1.)
        x = side*(76.+.72*spread + .83*roll)
        z = 3.1-.71*spread+.62*roll
        skin.patch(x, y, z, hue[:, :, None]*base*[1.,.85,.85],
                   np.zeros((*x.shape, 2)), flip=side>0.)


def scalp():
    # A fitted hairline follows the skull under the swept locks, receding
    # over the ears. The longer nape covers the crown during a head turn.
    u, v = grid(96, 26)
    a = (2.*u-1.)*np.pi
    low = np.interp(abs(a), [0., .71, 1.15, 1.52, 1.74, 2., 2.49, np.pi],
                    [109., 103., 68., 44., 42., -8., -27., -32.])
    low += 2.5*np.sin(11.*a) + 1.9*np.sin(6.*a)
    y = low + (160.-low)*v
    width, front, rear = curve(y, SKULL)
    x, c = width*np.sin(a), np.cos(a)
    z = .5*(front+rear + (front-rear)*np.sign(c)*abs(c)**.78)
    root = (1.+.13*np.sin(v*np.pi)**.7)*(1.025-.013*np.maximum(c,0.))
    return .001*np.stack((x*root, y+3.*v, z*root), -1)


def stroke(ink, points, colour, side=1., lift=.53, movement=None):
    u, v = grid(38, 3)
    x, y, radius = curve(u, points)
    x = x*side
    y = y + radius*(2.*v-1.)
    z = depth(x, y)+lift
    poses = {}
    if movement:
        for name, (dx, dy) in movement(u, v).items():
            poses[name] = np.stack((dx, dy, depth(x+dx, y+dy)+lift-z), -1)
    ink.patch(x, y, z, colour, flip=side<0., poses=poses)


def eye(skin, eyes, ink, side):
    # A convex sclera under two independently shaped lid margins.
    # Half closure occludes the iris without changing its diameter.
    def contour(u):
        x = side*(12.3 + 43.9*u)
        # A straighter lash line over a rounded lower lid. Keep the iris
        # partly covered at rest. The third curve closes both margins.
        lower, upper, seam = curve(u, [
            (0., 31.5, 31.5, 31.5), (.14, 27.8, 38.6, 30.5),
            (.34, 25.3, 43.1, 29.1), (.54, 24.9, 45.1, 29.4),
            (.72, 26.5, 46.2, 31.8), (.88, 32.2, 45.8, 36.3),
            (1., 43.2, 43.2, 43.2)])
        return x, lower, upper, seam

    u, v = grid(44, 16)
    x, lower, upper, _ = contour(u)
    y = lower + v*(upper-lower)
    z = depth(x, y)+.47+1.11*np.sin(np.pi*u)*np.sin(np.pi*v)
    uv = .5 + np.stack((x-side*31.53, y-37.45), -1)/64.
    # The shader needs the socket in head space even while the iris tracks.
    eyes.patch(x, y, z, np.stack((u, v, np.full_like(u, side>0.)), -1), uv, flip=side<0.)

    def margin(top, lash):
        u, v = grid(44, 3 if lash else 9)
        x, lower, upper, seam = contour(u)
        start, direction = (upper, 1.) if top else (lower, -1.)
        arc = np.sin(np.pi*u)
        width = (1.01+2.54*arc**.92+3.4*u) if top else (.43+1.86*arc+2.44*u**3)

        def lid(edge):
            if lash:
                y = edge + width*(v-.42)*direction
                z = depth(x, y)+(1.92 if top else 1.48)+1.61*arc
            else:
                y = (1.-v)*edge + v*(start+direction*8.)
                z = depth(x, y)+(1.-v**4)*(1.13+1.48*arc)-.24*v
            return np.stack((x, y, z), -1)

        rest = lid(start)
        # A squint lifts the cheek-facing margin and compresses the
        # inside corner. A blink uses a different, shared closing arc.
        pinch = start - direction*arc*((4.11-3.14*u) if top else 4.23)
        poses = {"Blink": lid(seam if lash else seam-direction*.22)-rest,
                 "Squint": lid(pinch)-rest}
        colour = ([.009,.003,.003] if top else [.041,.011,.006]) if lash else [1.,.641,.47]
        (ink if lash else skin).patch(*rest.transpose(2,0,1), colour, poses=poses,
                                      flip=side*direction<0.)

    for top in (False, True):
        margin(top, False)
        margin(top, True)

    def brow(u, v):
        strength = 1. if side>0 else .47
        return {"Knit": (-side*2.5*(1.-u), -6.54+10.58*u-.61*(1.-v)),
                "BrowUp": (-side*.8*u, (4.2+4.75*np.sin(u*np.pi))*strength)}

    def crease(u, v):
        return {"Blink": (0.*u, -5.7*np.sin(u*np.pi)),
                "Squint": (0.*u, -3.6*np.sin(u*np.pi))}

    stroke(ink, [(0,54.78,43.3,2.12),(.45,56.4,43.8,2.28),(1,60.25,45.58,.0)],
           [.011,.003,.002], side, 2.2)
    stroke(ink, [(0,14.,40.6,.0),(.51,33.,48.6,.69),(1,54.3,49.35,.0)],
           [.151,.056,.022], side, 2.81, crease)
    stroke(ink, [(0,39.,20.6,.01),(.53,49.5,24.3,.64),(1,56.3,33.9,.0)],
           [.315,.106,.063], side, .69)
    # Closely fitted guard hairs and the short furrow follow the brow.
    chestnut = np.array([[.004,.001,.001],[.031,.006,.003],
                         [.031,.006,.003],[.004,.001,.001]])[:,None,:]
    stroke(ink, [(0,8.7,46.85,.22),(.093,13.,49.1,2.73),(.53,36.,55.14,3.39),
                 (.79,49.,58.87,3.03),(.885,54.1,58.99,2.01),(1,61.,57.2,.07)],
           chestnut,side,2.37,brow)
    stroke(ink, [(0,8.5,46.,.08),(.15,8.09,48.2,.59),(1,6.9,52.1,.0)],
           [.134,.046,.017], side, 1.7, brow)
    stroke(ink, [(0,12.3,37.1,.0),(.36,9.3,33.9,.53),(1,6.3,24.4,.0)],
           [.241,.101,.042], side, .95)
    stroke(ink, [(0,2.91,-8.55,.03),(.42,5.69,-5.38,1.04),(.83,7.71,-4.81,.53),
                 (1,9.01,-5.7,.02)], [.077,.017,.009], side, .86)


def portrait(pivot, ids):
    skin, eyes, ink = Surface(), Surface(), Surface()
    head(skin, ink)
    for side in (-1., 1.):
        eye(skin, eyes, ink, side)
    for name, surface in [("Hunter skin", skin), ("Hunter eyes", eyes), ("Hunter ink", ink)]:
        yield name, surface.arrays(pivot, ids)
