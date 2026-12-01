"""Layered title landscapes and an animated flock."""

from functools import lru_cache
from math import cos, pi, sin
from random import Random

import numpy as np
import pygame


WIDTH, HEIGHT = 1280, 720
PALETTES = {
    "cedar": ((14, 43, 52), (57, 116, 118), (229, 179, 126),
              (122, 151, 143), (56, 106, 103), (32, 77, 77), (20, 60, 58),
              (15, 45, 45), (101, 161, 150), (245, 200, 143)),
    "river": ((26, 42, 68), (92, 134, 150), (213, 217, 174),
              (139, 162, 158), (61, 120, 128), (28, 87, 102), (18, 66, 83),
              (12, 47, 60), (120, 194, 188), (255, 226, 167)),
    "ridge": ((55, 37, 61), (144, 77, 84), (245, 175, 107),
              (187, 120, 113), (129, 76, 86), (89, 54, 70), (66, 42, 62),
              (39, 34, 51), (148, 106, 104), (255, 189, 111)),
}


def _mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def _ridge(canvas, points, color, facet, valley=HEIGHT):
    pygame.draw.polygon(canvas, color, [*points, (WIDTH, valley), (0, valley)])
    for i in range(1, len(points) - 1, 2):
        x, y = points[i]
        pygame.draw.polygon(canvas, _mix(color, facet, .38 + .19*(i % 3)),
                            [(x, y), points[i + 1], (x + 34, valley)])


def _pine(canvas, x, y, height, color):
    x, y, h = int(x), int(y), int(height)
    pygame.draw.line(canvas, color, (x, y-h), (x, y+2), max(1, h//16))
    for part, span in ((.43, .16), (.63, .22), (.84, .29), (1, .35)):
        y0 = int(y - h + part*h)
        pygame.draw.polygon(canvas, color, [(x, y0-h*.36), (x-span*h, y0), (x-.12*h, y0-2),
                                          (x+span*h, y0)])


@lru_cache(maxsize=3)
def landscape(key):
    top, middle, horizon, far, hills, ridge, near, pine, water, sun = PALETTES[key]
    rng = Random(381 + len(key) * 7)
    sky = pygame.Surface((WIDTH, HEIGHT))
    y = np.arange(HEIGHT)
    grad = np.stack([np.interp(y, [0, 220, 400, HEIGHT-1], [a, b, c, c])
                     for a, b, c in zip(top, middle, horizon)], axis=1)
    px = np.arange(WIDTH)[:, None]
    py = np.arange(HEIGHT)[None, :]
    sun_x, sun_y = (965, 214) if key != "river" else (870, 188)
    distance = np.sqrt(((px-sun_x)/370)**2 + ((py-sun_y)/210)**2)
    halo = np.maximum(0, 1-distance)**2 * .51
    noise = np.random.default_rng(42).normal(0, .92, (WIDTH, HEIGHT, 1))
    pixels = grad[None,:,:] + (np.array(sun)-grad[None,:,:]) * halo[:,:,None] + noise
    pygame.surfarray.blit_array(sky, np.clip(pixels, 0, 255).astype(np.uint8))
    pygame.draw.circle(sky, _mix(sun, (255, 244, 193), .26), (sun_x, sun_y), 55)
    pygame.draw.circle(sky, _mix(sun, (255, 244, 193), .47), (sun_x, sun_y), 51, 1)

    clouds = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    for x, yy, w in [(70,155,290),(390,188,220),(734,146,198),(985,127,147),(1010,277,247),(582,249,195)]:
        color = (*_mix(sun, horizon, .4), 32 if yy<200 else 51)
        pygame.draw.polygon(clouds,color,[(x,yy),(x+w*.18,yy-10),(x+w*.42,yy-13),
                                         (x+w*.55,yy-5),(x+w,yy+2),(x+w*.53,yy+5)])
        pygame.draw.line(clouds,(*sun,25),(x+w*.15,yy+9),(x+w*.83,yy+7),2)
    sky.blit(clouds,(0,0))

    _ridge(sky, [(0,335),(90,284),(161,304),(268,251),(344,306),(463,280),(564,319),
                 (655,251),(705,269),(774,213),(847,269),(925,304),(1003,274),(1082,230),
                 (1186,275),(1280,231)], far, _mix(far, top, .36), 470)
    _ridge(sky, [(0,352),(102,348),(157,306),(216,326),(316,297),(433,402),(519,394),
                 (629,334),(683,356),(780,315),(865,363),(937,336),(1030,365),(1166,287),
                 (1240,322),(1280,304)], hills, _mix(hills, top, .25), 535)
    for yy in (374, 395, 410):
        mist = pygame.Surface((WIDTH, 15),pygame.SRCALPHA)
        for row in range(15):
            alpha=max(0,18-int(abs(row-7)*2))
            pygame.draw.line(mist,(*horizon,alpha),(0,row),(WIDTH,row))
        sky.blit(mist,(0,yy))
    _ridge(sky, [(0,374),(93,390),(164,432),(236,441),(329,405),(421,438),(529,451),
                  (646,412),(783,445),(870,428),(974,367),(1058,398),(1145,387),(1280,350)],
           ridge, _mix(ridge, top, .28))
    _ridge(sky, [(0,433),(151,458),(295,541),(416,532),(520,508),(688,494),(793,519),
                 (904,485),(1020,456),(1173,461),(1280,424)], near, pine)

    if key == "ridge":
        river = [(847,420,5),(796,464,14),(860,491,22),(923,525,34),(939,573,48),
                 (856,626,58),(752,719,78)]
    else:
        river = [(848,422,4),(832,447,9),(781,470,14),(746,491,20),(788,520,28),
                 (857,553,41),(867,587,57),(787,637,74),(619,720,112)]
    pygame.draw.polygon(sky,water,[(x-w,yy) for x,yy,w in river] +
                        [(x+w,yy) for x,yy,w in reversed(river)])
    for index,(x,yy,w) in enumerate(river[2:]):
        pygame.draw.line(sky,_mix(water,horizon,.42),(x - w*.58,yy+2),(x+w*.66,yy+2),1+index//3)
    for i in range(142):
        x = rng.randint(0,WIDTH)
        if 490<x<960:
            continue
        yy = rng.randint(442,668)
        h = rng.randint(15,50) + int((yy-440)*.17)
        _pine(sky,x,yy,h,_mix(near,pine,.25+(yy-440)/315))
    for x, yy, h in [(136,689,147),(51,649,177),(1209,647,176),(1241,703,229),(1141,663,130)]:
        _pine(sky,x,yy,h,pine)

    shade = pygame.Surface((WIDTH,HEIGHT),pygame.SRCALPHA)
    for x in range(WIDTH):
        opacity = int(183 * max(0, (825-x)/825)**1.5)
        pygame.draw.line(shade,(7,19,23,opacity),(x,0),(x,HEIGHT))
    sky.blit(shade,(0,0))
    return sky


@lru_cache(maxsize=9)
def _framed(key, size):
    width,height=size
    scale=max(width/WIDTH,height/HEIGHT)
    drawn=pygame.transform.smoothscale(landscape(key),(round(WIDTH*scale),round(HEIGHT*scale)))
    return drawn, scale, ((width-drawn.get_width())/2,(height-drawn.get_height())/2)


@lru_cache(maxsize=18)
def thumbnail(key, size):
    art = landscape(key)
    area = pygame.Rect(472, 0, 742, min(340, round(742*size[1]/size[0])))
    area.centery = 235
    return pygame.transform.smoothscale(art.subsurface(area), size)


def _silhouette(surface, x, y, s, flap, tint):
    # Two jointed wings, with the far wing lighter against the sky.
    down = flap*s*.64
    back = (x-s*.89,y+s*.13)
    shoulder = (x-s*.08,y-s*.1)
    lead = (x+s*.82,y-s*.07)
    pygame.draw.polygon(surface,_mix(tint,(140,136,111),.25),
                        [shoulder,(x-s*.68,y-s*.46-down),(x-s*1.38,y-s*.53-down*1.7),
                         (x-s*.75,y-s*.27-down),(x-s*.32,y+s*.11)])
    pygame.draw.polygon(surface,tint,[back,(x-s*.35,y-s*.09),lead,(x+s*.45,y+s*.10),(x-s*.42,y+s*.19)])
    pygame.draw.polygon(surface,tint,[shoulder,(x-s*.42,y+s*.23+down),(x-s*1.12,y+s*.26+down*1.8),
                                      (x-s*.65,y+s*.39+down),(x+s*.03,y+s*.10)])


def draw_title(surface, key, seconds):
    background, scale, offset = _framed(key, surface.get_size())
    surface.blit(background,offset)
    for i in range(8):
        pace = 22 + (i%3) * 10
        x = 665 + (seconds*pace + i*89) % 720
        y = 182 + (i*31)%175 + sin(seconds*.38+i*1.63)*24
        size = (9 + (i*7)%27)*scale
        _silhouette(surface,x*scale+offset[0], y*scale+offset[1],size,
                    sin(seconds*(5.8+i%2)+i), (28,47,50) if i%2 else (33,57,56))
