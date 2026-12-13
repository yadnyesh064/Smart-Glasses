"""Parametric, 3D-printable parts for the smart-glasses v1 prototype.

Run:  python3 cad/generate_models.py      (needs: trimesh numpy manifold3d)
Writes STL files (millimetres) into cad/stl/.

IMPORTANT: dimensions are FIRST-DRAFT. Measure your actual XIAO ESP32S3 Sense,
OLED, amplifier, battery and lens with calipers and edit the PARAMETERS below
before printing. Print a test fit-piece first.

Axes: x = left/right (+x = wearer's right), y = front(+)/back(-), z = up.
"""
import os
import numpy as np
import trimesh
from trimesh.creation import box, cylinder

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stl")
os.makedirs(OUT, exist_ok=True)

# ---------------- PARAMETERS (mm) ----------------
FRAME_W, FRAME_H, FRAME_T = 132.0, 44.0, 6.0     # front frame width/height/thickness
LENS_W, LENS_H = 46.0, 36.0                       # lens opening size
LENS_GAP = 18.0                                   # bridge width between openings
WALL = 2.0
# right temple (electronics)
XIAO_L, XIAO_W, XIAO_T = 24.0, 19.0, 16.0         # cavity for XIAO Sense stack (check!)
AMP_L, AMP_W = 20.0, 20.0                         # MAX98357A breakout footprint (check!)
# left temple (battery 502030 = 5 x 20 x 30 mm)
BAT_L, BAT_W, BAT_T = 32.0, 22.0, 7.0
ARM_LEN = 85.0
# optics pod
POD_L, POD_SEC = 34.0, 17.0                         # optics pod length / square section
LENS_D = 12.0                                     # eyepiece lens diameter
OLED_W, OLED_H, OLED_T = 15.6, 13.2, 4.0          # 0.49" OLED board pocket
BS = 13.0                                         # beam splitter plate size (square)
POD_CX = 60.0 - POD_L / 2                        # OLED end of the pod butts the right housing inner wall (x = 60)
POD_CZ = 0.0                                     # on the eye line, same height as the electronics
POD_CY = -3.0 - POD_SEC / 2                      # front face touches the frame back face
BS_T = 1.4                                        # slot thickness for plate


def T(x=0, y=0, z=0):
    m = np.eye(4); m[:3, 3] = [x, y, z]; return m


def R(angle, axis):
    return trimesh.transformations.rotation_matrix(np.radians(angle), axis)


def mv(mesh, x=0, y=0, z=0):
    mesh = mesh.copy(); mesh.apply_transform(T(x, y, z)); return mesh


def bx(w, d, h, x=0, y=0, z=0):
    """Box with size (x=w, y=d, z=h) centred at (x, y, z)."""
    return mv(box(extents=[w, d, h]), x, y, z)


def cyl(r, length, axis="z", x=0, y=0, z=0, sections=48):
    c = cylinder(radius=r, height=length, sections=sections)
    if axis == "x":
        c.apply_transform(R(90, [0, 1, 0]))
    elif axis == "y":
        c.apply_transform(R(90, [1, 0, 0]))
    return mv(c, x, y, z)


def diff(a, *bs):
    return trimesh.boolean.difference([a, *bs], engine="manifold")


def union(*ms):
    return trimesh.boolean.union(list(ms), engine="manifold")


def rounded_slot(w, h, thick, r=8, x=0, z=0):
    """Rounded-rectangle prism through y (for lens openings)."""
    core = bx(w - 2 * r, thick * 3, h, x, 0, z)
    core2 = bx(w, thick * 3, h - 2 * r, x, 0, z)
    parts = [core, core2]
    for sx in (-1, 1):
        for sz in (-1, 1):
            parts.append(cyl(r, thick * 3, "y", x + sx * (w / 2 - r), 0, z + sz * (h / 2 - r)))
    return union(*parts)


def save(mesh, name):
    mesh.export(os.path.join(OUT, name))
    print(f"{name:28s} watertight={mesh.is_watertight} volume={mesh.volume/1000:.1f} cm3 "
          f"size={np.round(mesh.extents,1)}")


# ---------------- 1. FRONT FRAME ----------------
def front_frame():
    body = bx(FRAME_W, FRAME_T, FRAME_H)
    cx = LENS_GAP / 2 + LENS_W / 2
    holes = [rounded_slot(LENS_W, LENS_H, FRAME_T, 9, sx * cx, 0) for sx in (-1, 1)]
    f = diff(body, *holes)
    return f


# ---------------- 2. RIGHT TEMPLE (electronics) ----------------
def right_temple():
    hl = XIAO_L + AMP_L + 6        # housing length (y)
    hw = XIAO_T + 2 * WALL         # housing thickness (x)
    hh = max(XIAO_W, AMP_W) + 2 * WALL
    shell = bx(hw, hl, hh, 0, 0, 0)
    arm = bx(6, ARM_LEN, 10, 0, -hl / 2 - ARM_LEN / 2 + 1, -hh / 2 + 5)
    t = union(shell, arm)
    # inner cavity open to outer side (+x) so a lid can close it
    cav = bx(hw - WALL, hl - 2 * WALL, hh - 2 * WALL, WALL / 2 + 0.01, 0, 0)
    side_open = bx(WALL + 0.5, hl - 2 * WALL, hh - 2 * WALL, hw / 2, 0, 0)
    t = diff(t, cav, side_open)
    # camera window on the front face (centered on XIAO camera, +y)
    t = diff(t, cyl(4.5, 10, "y", 0, hl / 2, 2))
    # record-LED hole
    t = diff(t, cyl(1.6, 10, "y", 0, hl / 2, hh / 2 - 4))
    # button hole on top
    t = diff(t, cyl(3.1, 10, "z", 0, -hl / 2 + 10, hh / 2))
    # USB-C slot on rear face of housing (charging) - low
    t = diff(t, bx(10, 12, 4, 0, -hl / 2, -hh / 2 + 6))
    # speaker grille near rear on inner side (-x)
    for i in range(5):
        t = diff(t, cyl(0.8, 6, "x", -hw / 2, -hl / 2 + 6 + i * 2.6, 0))
    # lid screw posts (4)
    for sy in (-1, 1):
        for sz in (-1, 1):
            post = cyl(2.0, hw - WALL - 1, "x", -0.5, sy * (hl / 2 - 3.5), sz * (hh / 2 - 3.5))
            t = union(t, post)
            t = diff(t, cyl(0.7, hw, "x", -0.5, sy * (hl / 2 - 3.5), sz * (hh / 2 - 3.5)))
    return t


def right_lid():
    hl = XIAO_L + AMP_L + 6
    hh = max(XIAO_W, AMP_W) + 2 * WALL
    lid = bx(1.6, hl - 0.4, hh - 0.4)
    for sy in (-1, 1):
        for sz in (-1, 1):
            lid = diff(lid, cyl(1.1, 5, "x", 0, sy * (hl / 2 - 3.5), sz * (hh / 2 - 3.5)))
    return lid


# ---------------- 3. LEFT TEMPLE (battery) ----------------
def left_temple():
    hl = BAT_L + 2 * WALL + 2
    hw = BAT_T + 2 * WALL
    hh = BAT_W + 2 * WALL
    shell = bx(hw, hl, hh)
    arm = bx(6, ARM_LEN, 10, 0, -hl / 2 - ARM_LEN / 2 + 1, -hh / 2 + 5)
    t = union(shell, arm)
    cav = bx(hw - WALL, hl - 2 * WALL, hh - 2 * WALL, -WALL / 2 - 0.01, 0, 0)
    side_open = bx(WALL + 0.5, hl - 2 * WALL, hh - 2 * WALL, -hw / 2, 0, 0)
    t = diff(t, cav, side_open)
    # cable channel: slot at front top for battery lead
    t = diff(t, bx(4, 6, 3, 0, hl / 2, hh / 2 - 4))
    # cable exit hole up through top front to run along the frame
    return t


def left_lid():
    hl = BAT_L + 2 * WALL + 2
    hh = BAT_W + 2 * WALL
    return bx(1.6, hl - 0.4, hh - 0.4)


# ---------------- 4. OPTICS POD ----------------
def optics_pod():
    """Tube along x. OLED at +x (temple side), eyepiece lens in the tube,
    45-degree beam-splitter slot at -x (nose side). Image is reflected toward -y (eye)."""
    L = POD_L
    sec = POD_SEC
    body = bx(L, sec, sec)
    bore = cyl(LENS_D / 2 + 0.15, L + 2, "x", 0, 0, 0)
    t = diff(body, bore)
    # OLED pocket at +x end
    t = diff(t, bx(OLED_T, OLED_W, OLED_H, L / 2 - OLED_T / 2 + 0.01, 0, 0))
    # lens seat (slightly larger ring) in middle
    t = diff(t, cyl(LENS_D / 2 + 0.6, 2.0, "x", 3, 0, 0))
    # beam splitter window: open front (+y) and back (-y) at nose end
    wx = -L / 2 + BS / 2 + 1.0
    t = diff(t, bx(BS, sec + 2, BS - 2, wx, 0, 0))
    # 45 degree slot for plate: plate normal in x-y plane at 45 deg
    plate_slot = bx(BS_T, BS * 1.5, BS + 0.4, wx, 0, 0)
    plate_slot.apply_transform(T(-wx, 0, 0)); plate_slot.apply_transform(R(45, [0, 0, 1])); plate_slot.apply_transform(T(wx, 0, 0))
    # slot sides need material to hold plate; add walls around window then cut slot
    walls = [bx(BS + 2, 2, BS + 2, wx, sec / 2 - 1, 0), bx(BS + 2, 2, BS + 2, wx, -sec / 2 + 1, 0)]
    t = union(t, *[diff(w, bx(BS - 2, 4, BS - 2, wx, w.centroid[1], 0)) for w in walls])
    t = diff(t, plate_slot)
    # (glue to frame back face and to the right housing inner wall; add pilot holes if you prefer screws)
    return t


def light_trap_cap():
    """Matte-black cap closing the nose end of the pod. Stops the display light that passes
    straight through the beam splitter. It must NOT sit in front of the splitter (that blocks the view)."""
    return bx(2.0, POD_SEC, POD_SEC)


if __name__ == "__main__":
    parts = {
        "front_frame.stl": front_frame(),
        "temple_right_electronics.stl": right_temple(),
        "temple_right_lid.stl": right_lid(),
        "temple_left_battery.stl": left_temple(),
        "temple_left_lid.stl": left_lid(),
        "optics_pod.stl": optics_pod(),
        "light_trap_cap.stl": light_trap_cap(),
    }
    for n, m in parts.items():
        save(m, n)
