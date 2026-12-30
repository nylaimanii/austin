"""Austin's body, the vacuum and the living room, for the physics.

x and y are the floor, z is up, meters. he faces +x. the sizes here match web/austin.js and web/room.js: change one, change the other.
six tentacles walk, the front two start out holding the vacuum and stay on it. each tentacle is a few short stiff pieces.
"""
import numpy as np

STAND = .200                       # how high the middle of his head is when he stands
RING, DROP = .082, -.055           # where the tentacles leave the head
LEGS = {"l1": 67.5, "l2": 112.5, "l3": 157.5, "r1": -67.5, "r2": -112.5, "r3": -157.5}
SEG = [(.11, -.022), (.098, -.103), (.115, 0.)]        # out, up. thigh, shin, and the part that lies on the floor
GRIP = (.300, .098, .160)          # where a tentacle holds the handle, seen from the middle of his head
NOZZLE = (.075, .115)              # half length and half width of the part that cleans
VAC = (.50, 0., .036)              # middle of the vacuum's foot when he starts

# the furniture. (kind, x, y, sizes)
COUCH = (0.05, 1.12, .82, .30)     # x, y, half width, half depth
TABLE = (.42, .20, .235)           # x, y, radius
LAMP = (1.42, .82, .10)
CONSOLE = (-1.25, 1.22, .34, .19)   # the little record player cabinet
PLANT = (-.78, .42)                # where the plant starts. the only thing he can knock over
PLANT_R = .075
AREA = (-1.5, 1.5, -1.15, .75)     # the floor he has to clean

LEG_BODIES = [f"{k}_{p}" for k in LEGS for p in ("a", "b", "c")]
ARM_BODIES = [f"{s}_{p}" for s in ("lh", "rh") for p in ("a", "b")]
BODIES = ["head"] + LEG_BODIES + ARM_BODIES + ["vac", "plant"]


def xml():
    out, act = [], []
    skin = 'friction="1.3 .02 .002" condim="4" contype="1" conaffinity="2"'
    for k, deg in LEGS.items():
        a = np.radians(deg); c, s = np.cos(a), np.sin(a)
        (x1, z1), (x2, z2), (x3, z3) = SEG
        out.append(f'''<body name="{k}_a" pos="{RING*c:.5f} {RING*s:.5f} {DROP}" euler="0 0 {a:.5f}">
          <joint name="{k}_yaw" axis="0 0 1" range="-.75 .75"/><joint name="{k}_lift" axis="0 1 0" range="-1.0 .8"/>
          <geom type="capsule" fromto="0 0 0 {x1} 0 {z1}" size=".026" mass=".055" {skin}/>
          <body name="{k}_b" pos="{x1} 0 {z1}"><joint name="{k}_bend" axis="0 1 0" range="-.9 .9"/>
            <geom type="capsule" fromto="0 0 0 {x2} 0 {z2}" size=".020" mass=".045" {skin}/>
            <body name="{k}_c" pos="{x2} 0 {z2}"><joint name="{k}_curl" axis="0 1 0" range="-1.2 1.2" stiffness=".5" damping=".03"/>
              <geom type="capsule" fromto="0 0 0 {x3} 0 {z3}" size=".016" mass=".03" {skin}/></body></body></body>''')
        for j, r in (("yaw", .75), ("lift", 1.), ("bend", .9)):
            act.append(f'<position name="{k}_{j}" joint="{k}_{j}" kp="6" ctrlrange="{-r} {r}" forcerange="-2 2"/>')
    ends = []
    for k, y in (("lh", 1), ("rh", -1)):
        a = np.radians(22.5 * y); p = np.array([RING * np.cos(a), RING * np.sin(a), DROP]); g = np.array([GRIP[0], GRIP[1] * y, GRIP[2]])
        e = (g - p) * .5 + np.array([.000, .085 * y, -.050]); f = g - p - e
        v = lambda q: " ".join(f"{i:.5f}" for i in q)
        out.append(f'''<body name="{k}_a" pos="{v(p)}"><joint name="{k}_yaw" axis="0 0 1" range="-.8 .8"/><joint name="{k}_lift" axis="0 1 0" range="-.9 .9"/>
          <geom type="capsule" fromto="0 0 0 {v(e)}" size=".022" mass=".05" contype="0" conaffinity="0"/>
          <body name="{k}_b" pos="{v(e)}"><joint name="{k}_bend" axis="0 1 0" range="-1 1"/>
            <geom type="capsule" fromto="0 0 0 {v(f)}" size=".016" mass=".04" contype="0" conaffinity="0"/><site name="{k}_tip" pos="{v(f)}"/></body></body>''')
        for j, r in (("yaw", .8), ("lift", .9), ("bend", 1.)):
            act.append(f'<position name="{k}_{j}" joint="{k}_{j}" kp="5" ctrlrange="{-r} {r}" forcerange="-2 2"/>')
        ends.append((g[0] - VAC[0], g[1], g[2] + STAND - VAC[2]))
    hx, hy, hz = ends[0]
    cx, cy, cw, cd = COUCH; tx, ty, tr = TABLE; lx, ly, lr = LAMP
    solid = 'contype="2" conaffinity="5"'
    return f'''<mujoco model="austin"><compiler angle="radian" autolimits="true"/>
    <option timestep=".005" integrator="implicitfast" cone="pyramidal" iterations="12" ls_iterations="8"/>
    <default><joint damping=".10" armature=".006"/><geom solref=".012 1"/></default>
    <worldbody><geom name="floor" type="plane" size="6 6 .1" friction="1 .02 .002" {solid}/>
      <geom name="couch" type="box" pos="{cx} {cy} .2" size="{cw} {cd} .2" {solid}/>
      <geom name="table" type="cylinder" pos="{tx} {ty} .11" size="{tr} .11" {solid}/>
      <geom name="lamp" type="cylinder" pos="{lx} {ly} .3" size="{lr} .3" {solid}/>
      <geom name="console" type="box" pos="{CONSOLE[0]} {CONSOLE[1]} .17" size="{CONSOLE[2]} {CONSOLE[3]} .17" {solid}/>
      <body name="head" pos="0 0 {STAND}"><freejoint name="root"/>
        <geom name="head" type="ellipsoid" size=".112 .108 .125" pos="-.010 0 .050" mass=".75" {skin}/>{''.join(out)}</body>
      <body name="vac" pos="{VAC[0]} 0 {VAC[2]}"><freejoint name="vac"/>
        <geom name="vac_foot" type="box" size="{NOZZLE[0]} {NOZZLE[1]} .028" pos="0 0 -.006" mass=".80" friction=".10 .005 .001" priority="1" contype="4" conaffinity="2"/>
        <geom name="vac_pole" type="capsule" fromto="-.03 0 .03 {hx:.4f} 0 {hz:.4f}" size=".018" mass=".14" contype="4" conaffinity="2"/>
        <geom name="vac_bar" type="capsule" fromto="{hx:.4f} {hy} {hz:.4f} {hx:.4f} {-hy} {hz:.4f}" size=".012" mass=".03" contype="0" conaffinity="0"/>
        <site name="hold_l" pos="{hx:.4f} {hy} {hz:.4f}"/><site name="hold_r" pos="{hx:.4f} {-hy} {hz:.4f}"/></body>
      <body name="plant" pos="{PLANT[0]} {PLANT[1]} .07"><freejoint name="plant"/>
        <geom name="pot" type="cylinder" size="{PLANT_R} .07" mass=".28" friction=".9 .01 .001" contype="2" conaffinity="7"/>
        <geom name="stem" type="capsule" fromto="0 0 .07 0 0 .44" size=".025" mass=".16" contype="2" conaffinity="7"/></body>
    </worldbody>
    <equality><connect site1="lh_tip" site2="hold_l" solref=".015 1"/><connect site1="rh_tip" site2="hold_r" solref=".015 1"/></equality>
    <actuator>{''.join(act)}</actuator></mujoco>'''
