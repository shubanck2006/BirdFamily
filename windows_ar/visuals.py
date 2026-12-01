"""Perspective-projected bird, nest, and flight indicators for the webcam view."""

import math

import numpy as np
import pygame


def _ellipse(x, y, z, rx, ry, size=28):
    return [(x + math.cos(2 * math.pi * i / size) * rx,
             y + math.sin(2 * math.pi * i / size) * ry, z) for i in range(size)]


def _ring(surface, project, x, y, radius, color, width=1, z=.002):
    pixels = np.asarray(project(_ellipse(x, y, z, radius, radius)))
    if np.isfinite(pixels).all() and np.max(np.abs(pixels)) < 100000:
        pygame.draw.lines(surface, color, True, pixels.tolist(), width)


def _poly(surface, project, points, color):
    pixels = np.asarray(project(points))
    _paint_polygon(surface, pixels, color)


def _paint_polygon(surface, pixels, color):
    if np.isfinite(pixels).all() and np.max(np.abs(pixels)) < 100000:
        pygame.draw.polygon(surface, color, pixels.tolist())


def _bird(surface, project, xy, heading, size, teal, now):
    x, y = xy
    dx, dy = heading
    magnitude = math.hypot(dx, dy)
    if magnitude < .001:
        dx, dy = 0, 1
    else:
        dx, dy = dx / magnitude, dy / magnitude
    altitude = .069 + math.sin(now * 5 + x * 18) * .008
    body, lit, dark, wing = (
        ((52, 151, 146), (115, 210, 184), (25, 81, 90), (65, 174, 161)) if teal
        else ((241, 165, 58), (255, 218, 124), (171, 89, 45), (255, 184, 77))
    )
    points, faces = [], []

    def face(coords, color):
        first = len(points)
        points.extend((x + (dy * a + dx * b) * size,
                       y + (-dx * a + dy * b) * size,
                       altitude + c * size) for a, b, c in coords)
        faces.append((first, len(points), color))

    _ring(surface, project, x, y, size * .86, (49, 77, 67), 1)
    for sign in (-1, 1):
        tip = .17 + math.sin(now * 14 + x * 28) * .85
        shoulder, tip_outer, tip_inner, rear = ((sign * .32, .19, .12), (sign * 1.64, -.42, tip),
                                                (sign * .91, -.69, tip * .56), (sign * .28, -.56, .05))
        face([shoulder, tip_outer, tip_inner, rear], wing)
        face([shoulder, (sign * 1.25, -.25, tip * .72), tip_outer, tip_inner], lit)
        face([rear, (sign * .55, -.89, .16), (sign * .13, -1.31, .29)], dark)
    tail, nose, crown, belly = (0, -.92, .05), (0, .88, .13), (0, .13, .54), (0, .17, -.33)
    for sign in (-1, 1):
        flank = (sign * .52, -.05, .04)
        face([tail, flank, nose, belly], dark)
        face([tail, crown, nose, flank], body if sign < 0 else lit)

    face([(-.24, .54, .38), (.24, .54, .38), (.28, .89, .61),
          (0, .98, .78), (-.28, .89, .61)], lit)
    face([(-.23, .86, .64), (0, 1.39, .46), (.23, .86, .64)], (255, 189, 81))
    for sign in (-1, 1):
        a = sign * .15
        face([(a-.053, .87, .72), (a+.053, .87, .72),
              (a+.039, .97, .71), (a-.039, .97, .71)], (24, 42, 39))
    pixels = np.asarray(project(points))
    for start, stop, color in faces:
        _paint_polygon(surface, pixels[start:stop], color)


def draw_world(surface, project, *, home, mother, heading, chicks, waiting, returning, target, now,
               wind_rings=(), sparks=()):
    """Draw posed world decor and birds over the original live camera pixels."""
    hx, hy = home
    _poly(surface, project, _ellipse(hx, hy, .003, .056, .050), (137, 90, 59))
    _poly(surface, project, _ellipse(hx, hy, .008, .040, .035), (84, 61, 48))
    for i in range(18):
        angle = i * math.pi / 9
        x, y = hx + math.cos(angle) * .048, hy + math.sin(angle) * .044
        dx, dy = math.sin(angle) * .016, math.cos(angle) * .015
        _poly(surface, project, [(x-dx, y+dy, .012), (x+dx, y-dy, .021),
                                 (x+.007, y-.006, .014)],
              (208, 154, 90) if i % 2 else (173, 110, 63))
    _ring(surface, project, hx, hy, .063, (253, 217, 137), 2)
    if returning:
        _ring(surface, project, hx, hy, .079 + math.sin(now * 8) * .008, (192, 250, 187), 3)
    for (x, y), stays in zip(chicks, waiting):
        if stays:
            _ring(surface, project, x, y, .040 + math.sin(now * 3 + x * 21) * .004, (255, 235, 157), 2)
    if target is not None:
        _ring(surface, project, *target, .023 + (now * .027) % .016, (157, 248, 212), 2)

    for x,y in wind_rings:
        _ring(surface,project,x,y,.034+(now*.022)% .016,(127,233,249),2)
        orbit = [(x+math.cos(now*5+j*math.tau/3)*.037,
                  y+math.sin(now*5+j*math.tau/3)*.037,.016) for j in range(3)]
        for point in project(orbit):
            if np.isfinite(point).all() and np.max(np.abs(point))<32000:
                pygame.draw.circle(surface,(214,249,255),point,3)

    birds = [(mother, heading, .038, True)]
    for xy, stays in zip(chicks, waiting):
        direction = (mother[0] - xy[0], mother[1] - xy[1])
        birds.append((xy, (0., -1.) if stays else direction, .025, False))
    # Nearer birds generally project lower in the camera view.
    positions = project([(xy[0], xy[1], .065) for xy, _, _, _ in birds])
    for i in sorted(range(len(birds)), key=lambda index: positions[index][1]):
        xy, direction, size, teal = birds[i]
        _bird(surface, project, xy, direction, size, teal, now)

    for x,y,age,color in sparks:
        for j,point in enumerate(project([
            (x+math.cos(k*math.tau/8)*(.008+age*.05),
             y+math.sin(k*math.tau/8)*(.008+age*.05), .035+age*.05) for k in range(8)
        ])):
            if np.isfinite(point).all() and np.max(np.abs(point))<32000:
                pygame.draw.circle(surface,color,point,max(1,round(4-age*6-j%2)))
