"""Small, marker-anchored landmarks that leave the real room visible."""

from functools import lru_cache
from math import cos, sin, tau
from random import Random

import numpy as np
import pygame


@lru_cache(maxsize=3)
def _decor(course):
    rng = Random(190 + len(course.perches))
    faces = []

    def add(vertices, color):
        faces.append((len(vertices), color, vertices))

    def rock(x, y, scale, palette):
        a = (x-scale, y-scale*.5, .002)
        b = (x+scale*.73, y-scale*.56, .002)
        c = (x+scale, y+scale*.27, .002)
        d = (x-scale*.48, y+scale*.66, .002)
        e = (x-scale*.21, y+scale*.02, scale*.71)
        for points, color in zip(((a,b,e),(b,c,e),(c,d,e),(d,a,e)), palette):
            add(points,color)

    def bloom(x, y, h, palette):
        add(((x-.0015,y,.002),(x+.0015,y,.002),(x+.002,y,h)),palette[0])
        add(((x,y,h*.39),(x-.008,y,h*.56),(x+.002,y,h*.62)),palette[1])
        for j in range(5):
            a=tau*j/5
            ax,ay=cos(a)*.005,sin(a)*.005
            add(((x,y,h),(x+ax-ay*.62,y+ay+ax*.62,h+.002),
                (x+ax+ay*.62,y+ay-ax*.62,h+.003)),palette[2+j%2])

    def pine(x,y,height):
        add(((x-.003,y,.001),(x+.003,y,.001),(x+.004,y,height*.32),(x-.003,y,height*.32)),(126,83,59))
        for offset,radius in ((.18,.22),(.42,.18),(.62,.14)):
            z=height*offset
            corners=[(x+cos(a*tau/4)*height*radius,y+sin(a*tau/4)*height*radius,z) for a in range(4)]
            top=(x-height*.04,y,height*(offset+.37))
            for i,c in enumerate(((36,105,89),(52,140,106),(73,162,116),(42,126,107))):
                add((corners[i],corners[(i+1)%4],top),c)

    if course.key == "river":
        points=[(.127 + .054*sin(y*9+.3),y) for y in np.linspace(-.32,.31,15)]
        for i, ((x,y),(u,v)) in enumerate(zip(points,points[1:])):
            # Keep the printed square visible as the stream curves past it.
            if -.113<y<.113:
                x=max(x,.132)
            if -.113<v<.113:
                u=max(u,.132)
            add(((x-.023,y,.001),(x+.023,y,.001),(u+.023,v,.001),(u-.023,v,.001)),
                ((54,129,143),(65,147,156),(69,151,156))[i%3])
            add(((x-.023,y,.002),(x-.018,y,.002),(u-.016,v,.002),(u-.023,v,.002)),(138,191,178))
    for i in range(45):
        x,y=rng.uniform(-.302,.302),rng.uniform(-.285,.278)
        if abs(x)<.102 and abs(y)<.102 or any((x-a)**2+(y-b)**2 < .037**2 for a,b in (*course.perches,course.home,*course.boosts)):
            continue
        if course.key=="cedar" and i%5==0 and (abs(x)>.19 or y>.18):
            pine(x,y,rng.uniform(.039,.069))
        elif course.key=="ridge" and i%3==0:
            rock(x,y,rng.uniform(.007,.017),((181,110,82),(138,82,78),(210,142,104),(154,96,83)))
        elif course.key=="river" and i%4==0:
            rock(x,y,rng.uniform(.006,.012),((138,160,149),(93,124,123),(161,182,166),(109,145,138)))
        else:
            palette = {"cedar": ((65,127,89),(88,164,101),(255,210,115),(239,173,115)),
                       "river": ((66,125,109),(86,153,119),(196,229,206),(117,199,184)),
                       "ridge": ((118,108,71),(151,120,82),(235,156,102),(252,205,133))}[course.key]
            bloom(x,y,rng.uniform(.009,.020),palette)
    vertices = np.asarray([v for _,_,face in faces for v in face])
    return vertices, [(size,color) for size,color,_ in faces]


def draw_scenery(surface, project, course):
    vertices, faces = _decor(course)
    pixels = project(vertices)
    start = 0
    for size,color in faces:
        polygon=pixels[start:start+size]
        start+=size
        if np.isfinite(polygon).all() and np.max(np.abs(polygon))<32000:
            pygame.draw.polygon(surface,color,polygon.tolist())
