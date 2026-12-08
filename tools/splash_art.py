#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Walkstation's start-up drawing: a W of a keyboard, a koto, a marimba and two mallets, headphones on their cable.
Drawn here with Pillow (and numpy for the cable's curve), 240 x 170, one bit a pixel; app/splash_art.h is its
run-length form (each row a count, then the x and length of each run of ink), which pages.c app_splash draws.

    python3 tools/splash_art.py            # writes art.png and preview.png in the current folder
"""
from PIL import Image, ImageDraw
import math
W,H=240,170
S=4                                  # supersample
im=Image.new('L',(W*S,H*S),0); d=ImageDraw.Draw(im)
LW=2*S
def T(cx,cy,ang):
    c,s=math.cos(ang),math.sin(ang)
    return lambda u,v:((cx+u*c-v*s)*S,(cy+u*s+v*c)*S)
def line(t,a,b,w=LW): d.line([t(*a),t(*b)],fill=255,width=w)
def poly(t,pts,w=LW):
    p=[t(*q) for q in pts]; d.line(p+[p[0]],fill=255,width=w,joint='curve')
def rrect(t,L,Wd,r=3):
    a=L/2; b=Wd/2
    pts=[(-a+r,-b),(a-r,-b),(a,-b+r),(a,b-r),(a-r,b),(-a+r,b),(-a,b-r),(-a,-b+r)]
    poly(t,pts)
def circ(t,u,v,r,w=LW):
    x,y=t(u,v); d.ellipse([x-r*S,y-r*S,x+r*S,y+r*S],outline=255,width=w)
# the four strokes of a W: tops at y=14, bottoms at y=128
tops=[(20,14),(88,14),(152,14)]; bots=[(52,128),(120,128)]
def stroke(p,q):
    cx,cy=(p[0]+q[0])/2,(p[1]+q[1])/2
    L=math.hypot(q[0]-p[0],q[1]-p[1])-20; ang=math.atan2(q[1]-p[1],q[0]-p[0])
    return T(cx,cy,ang),L
# 1: a keyboard (left stroke, down)
t,L=stroke(tops[0],bots[0]); rrect(t,L,24)
n=9
for i in range(1,n): 
    u=-L/2+i*L/n; line(t,(u,-12),(u,12),S)
for i in (1,2,4,5,6,8):
    u=-L/2+i*L/n; d.polygon([t(u-3,-12),t(u+3,-12),t(u+3,2),t(u-3,2)],fill=255)
# 2: a koto (up): a long plank, strings, bridges
t,L=stroke(bots[0],tops[1]); rrect(t,L,20,5)
for k in range(-2,3): line(t,(-L/2+5,k*4),(L/2-5,k*4),S)
for k in range(-2,3):
    u=-L/2+24+(k+2)*15
    d.polygon([t(u-3,k*4+4),t(u,k*4-4),t(u+3,k*4+4)],fill=255)
# 3: a marimba (down): bars across the stroke, longer at the top
t,L=stroke(tops[1],bots[1])
line(t,(-L/2,-4),(L/2,-2),S); line(t,(-L/2,4),(L/2,2),S)
m=8
for i in range(m):
    u=-L/2+6+i*(L-12)/(m-1); hw=13-i*0.8
    poly(t,[(u-4.5,-hw),(u+4.5,-hw),(u+4.5,hw),(u-4.5,hw)])
# 4: two mallets (up), heads at the top right
t,L=stroke(bots[1],tops[2])
for off,ext in ((-6,0),(7,-14)):
    line(t,(-L/2,off),(L/2-8+ext,off))
    circ(t,L/2+ext,off,8)
    x,y=t(L/2+ext,off); d.ellipse([x-3*S,y-3*S,x+3*S,y+3*S],fill=255)
# headphones at the right, their cable running back along the foot
I=T(0,0,0)
cx,cy=204,84
d.arc([(cx-24)*S,(cy-30)*S,(cx+24)*S,(cy+18)*S],start=180,end=360,fill=255,width=LW)
for sx in (-1,1):
    x=cx+sx*24
    d.rounded_rectangle([(x-7)*S,(cy-8)*S,(x+7)*S,(cy+16)*S],radius=5*S,outline=255,width=LW)
    d.line([((x-sx*2))*S,(cy-3)*S,(x-sx*2)*S,(cy+11)*S],fill=255,width=S)
# the cable: from the left cup down, looping, along the foot to the keyboard's foot
pts=[]
import numpy as np
P=[(cx-24,cy+16),(cx-26,112),(cx-2,148),(cx-40,160),(150,142),(120,158),(86,150),(56,160),(36,150),(50,134)]
def cr(P,n=24):
    out=[]
    Q=[P[0]]+P+[P[-1]]
    for i in range(1,len(Q)-2):
        p0,p1,p2,p3=[np.array(q,float) for q in Q[i-1:i+3]]
        for k in range(n):
            s=k/n
            out.append(tuple(0.5*((2*p1)+(-p0+p2)*s+(2*p0-5*p1+4*p2-p3)*s*s+(-p0+3*p1-3*p2+p3)*s**3)))
    out.append(P[-1]); return out
c=cr(P)
d.line([(x*S,y*S) for x,y in c],fill=255,width=LW,joint='curve')
small=im.resize((W,H),Image.LANCZOS).point(lambda v:255 if v>110 else 0).convert('1')
small.save('art.png')
# preview on the splash colours
pv=Image.new('RGB',(240,240),(245,239,222))
px=small.load()
for y in range(H):
    for x in range(W):
        if px[x,y]: pv.putpixel((x,y+4),(159,42,36))
dd=ImageDraw.Draw(pv); dd.rectangle([0,180,239,239],fill=(150,196,224))
pv.resize((480,480),Image.NEAREST).save('preview.png')
print(sum(1 for y in range(H) for x in range(W) if px[x,y]))
