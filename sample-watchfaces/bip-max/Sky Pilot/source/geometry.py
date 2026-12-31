"""Sky Pilot (Bip Max, 432 x 514): every position of the dial, shared by the layout guide for GPT Image (guide.py) and the pictures (art.py)."""
import math
SW, SH, RAD = 432, 514, 106
CX, CY = 216, 257                                                      # the hands' pivot
LEFT, RIGHT, LOW = (120, 238), (312, 238), (216, 378)                  # steps dial, battery dial, weekday dial
SUB, RSUB = (120, 299), 21                                             # the little AM / PM circle that hangs under the steps dial
RL, RLOW, OCT = 56, 65, (50, 60, 20)                                   # outer radii; octagon half width, half height, corner cut
ARC = (-13, 133, 49, 64)                                               # the white weekday band on the weekday dial's rim: from, to (degrees), inner, outer radius
WEEK = [0, 20, 40, 60, 80, 100, 120]                                   # where SU MO TU WE TH FR SA sit on it
DATE, HEART = (324, 352, 52, 36), (104, 352, 82, 36)                   # windows: centre x, centre y, width, height
def edge(deg, inset):                                                  # the point on the rounded screen outline (inset px inside) in the direction of a clock angle
    a = math.radians(deg); dx, dy = math.sin(a), -math.cos(a); lo, hi = 0, 400
    hw, hh, r = SW / 2 - inset, SH / 2 - inset, RAD - inset
    def outside(t):
        qx, qy = abs(dx * t) - (hw - r), abs(dy * t) - (hh - r)
        return math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - r > 0
    for _ in range(40):
        m = (lo + hi) / 2; lo, hi = (lo, m) if outside(m) else (m, hi)
    return CX + dx * lo, CY + dy * lo, dx, dy
