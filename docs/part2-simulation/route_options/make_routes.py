import math, sys, os, json
OUT=sys.argv[1]
# Walls at scan height, from turtlebot3_house/model.sdf: (cx, cy, yaw, length, thickness)
W=[(-0.050,3.100,-1.5708,4.500,0.15),(2.300,5.216,1.5708,0.268,0.15),(2.300,2.516,1.5708,3.333,0.15),(7.122,-0.175,0,0.906,0.15),(5.297,-0.175,0,0.944,0.15),(1.969,-0.175,0,0.813,0.15),(-2.231,-0.175,0,5.787,0.15),(5.078,5.269,0,5.000,0.15),(1.250,5.269,0,2.750,0.15),(-0.056,5.275,0,0.162,0.15),(-2.556,5.275,0,4.838,0.15),(-6.200,5.275,0,2.750,0.15),(-7.500,1.997,1.5708,2.294,0.15),(-7.500,4.247,1.5708,2.206,0.15),(-7.500,-1.785,1.5708,4.431,0.15),(-7.500,0.715,1.5708,0.569,0.15),(-6.325,-3.925,0,2.500,0.15),(-5.152,-1.496,1.5708,5.000,0.15),(1.125,0.925,0,2.500,0.15),(2.300,0.927,1.5708,0.147,0.15),(2.300,-0.148,1.5708,0.203,0.15),(3.600,-0.175,0,2.750,0.15),(4.900,-2.725,1.5708,5.250,0.15),(6.200,-5.275,0,2.750,0.15),(7.500,-5.054,1.5708,0.591,0.15),(7.500,-2.429,1.5708,4.659,0.15),(7.500,0.502,1.5708,1.503,0.15),(7.500,3.252,1.5708,3.997,0.15),(-7.167,0.925,0,0.816,0.15),(-5.467,0.925,0,0.784,0.15),(-5.150,1.479,1.5708,1.258,0.15),(-5.150,4.937,1.5708,0.826,0.15)]
def wrect(c):
    cx,cy,yaw,L,T=c
    if abs(math.sin(yaw))>0.5: return (cx-T/2,cx+T/2,cy-L/2,cy+L/2)
    return (cx-L/2,cx+L/2,cy-T/2,cy+T/2)
WR=[wrect(c) for c in W]
# Furniture footprints (model.sdf). Marble table: legs at +-0.68, +-0.38; trash cans and mailbox: mesh, size estimated
F=[('bookshelf',(-7.00,-6.08,4.80,5.20)),('bookshelf_0',(4.26,5.18,4.78,5.19)),('bookshelf_1',(5.18,6.10,4.78,5.19)),
   ('cabinet',(-5.70,-5.23,-1.82,-1.33)),('cabinet_0',(-5.70,-5.23,-2.31,-1.82)),('cabinet_1',(-7.43,-6.94,1.00,1.47)),
   ('cafe_table',(5.90,6.82,-3.65,-2.74)),('cafe_table_0',(5.90,6.82,-2.73,-1.82)),('table',(-3.41,-1.91,2.02,2.82)),
   ('table_marble',(4.18,5.58,2.53,3.33)),('mailbox',(0.68,1.08,-0.78,-0.38))]
C=[('trash_can',1.88,1.91,0.30),('trash_can_0',-4.69,4.89,0.30)]
def clear(x,y):
    d=9
    for (x0,x1,y0,y1) in WR+[f[1] for f in F]:
        dx=max(x0-x,0,x-x1); dy=max(y0-y,0,y-y1); d=min(d,math.hypot(dx,dy))
    for _,cx,cy,r in C: d=min(d,math.hypot(x-cx,y-cy)-r)
    return d
SPAWN=(-2.0,-0.5)
ROOMS=[('NW room',-6.3,2.4),('SW room',-6.3,-0.9),('Main room',-3.9,0.6),('North room',1.15,3.55),('East room',4.4,0.95),('SE room',6.15,-1.0),('Courtyard (outside)',-1.0,-2.6)]
DOORS=[(1.11,-0.175,'entrance'),(6.22,-0.175,'SE door'),(2.3,4.63,'N door'),(-6.31,0.925,'SW door'),(-5.15,3.31,'opening')]
OPT={
'A':dict(title='A - Room by room, out and back',
 note='Depth-first: enter each room through its door, cross it to the far end, come back the same way. Every doorway is passed twice.',
 pts=[SPAWN,(-0.5,-1.1),(1.3,-1.1),(1.25,0.4),(-1.0,0.45),(-4.3,0.5),(-4.3,3.3),(-6.3,3.3),(-6.3,4.25),(-6.3,1.6),(-6.3,-0.4),(-6.3,-3.3),(-6.3,1.6),(-6.3,3.3),(-4.3,3.3),(-4.0,4.3),(-1.0,4.3),(-1.0,0.45),(3.5,0.45),(3.5,4.4),(1.2,4.6),(1.2,2.8),(0.6,1.6),(1.2,2.8),(1.2,4.6),(3.5,4.4),(6.6,4.2),(6.6,1.5),(6.2,0.4),(6.2,-0.8),(5.4,-1.2),(5.4,-4.6),(6.5,-4.6),(5.4,-4.6),(5.4,-1.2),(6.2,-0.8),(6.2,0.4),(1.25,0.4),(1.3,-1.1),(-0.5,-1.1),SPAWN],pauses=[]),
'B':dict(title='B - Wall following (about 0.6 m from the walls)',
 note='Each room is driven around its walls, so every wall is seen from close and from several places. Longest, but the most complete.',
 pts=[SPAWN,(-0.5,-1.0),(1.3,-1.0),(1.25,0.45),(2.95,0.5),(6.2,0.5),(6.2,-0.8),(5.55,-0.9),(5.55,-4.6),(6.8,-4.6),(5.55,-4.6),(5.55,-0.9),(6.2,-0.8),(6.2,0.5),(6.85,0.6),(6.85,4.2),(2.95,4.2),(2.95,4.6),(1.7,4.6),(0.6,4.6),(0.6,1.6),(1.2,1.55),(1.2,3.0),(1.7,3.0),(1.7,4.6),(2.95,4.6),(2.95,0.5),(-0.6,0.5),(-4.45,0.5),(-4.45,3.3),(-5.8,3.3),(-5.8,4.2),(-6.8,4.2),(-6.6,1.8),(-6.3,1.6),(-6.3,0.3),(-6.8,-0.3),(-6.8,-3.3),(-6.1,-3.3),(-6.2,-0.3),(-6.3,0.3),(-6.3,1.6),(-5.8,1.75),(-5.8,3.3),(-4.45,3.3),(-4.45,4.45),(-0.7,4.5),(-0.7,0.5),(1.25,0.45),(1.3,-1.0),(-0.5,-1.0),SPAWN],pauses=[]),
'C':dict(title='C - Loops around the tables, with pauses',
 note='The only true loops in this house are around the two tables. The robot circles each table, leaves, and comes back to close the loop from the other side. It pauses 3 s at the loop points (P).',
 pts=[SPAWN,(-0.5,-1.1),(1.3,-1.1),(1.25,0.4),(-0.6,0.45),(-1.0,1.2),(-4.2,1.2),(-4.2,3.6),(-1.0,3.6),(-1.0,1.2),(-4.2,1.2),(-4.3,3.3),(-6.3,3.3),(-6.3,4.25),(-6.3,1.6),(-6.3,-3.3),(-6.3,1.6),(-6.3,3.3),(-4.2,3.6),(-1.0,3.6),(-1.0,1.2),(-0.6,0.45),(1.25,0.4),(2.9,0.5),(3.4,1.6),(6.6,1.6),(6.6,4.2),(3.4,4.2),(3.4,1.6),(3.4,4.2),(1.2,4.6),(1.2,2.8),(0.6,1.6),(1.2,2.8),(1.2,4.6),(3.4,4.2),(6.6,4.2),(6.6,1.6),(6.2,0.4),(6.2,-0.8),(5.4,-1.2),(5.4,-4.6),(6.5,-4.6),(5.4,-4.6),(5.4,-1.2),(6.2,-0.8),(6.2,0.4),(3.4,1.6),(2.9,0.5),(1.25,0.4),(1.3,-1.1),(-0.5,-1.1),SPAWN],
 pauses=[(-4.2,1.2),(-1.0,3.6),(3.4,1.6),(6.6,4.2),(1.25,0.4)]),
'D':dict(title='D - Viewpoints: drive the centre lines, stop and look',
 note='Shortest. The robot drives the middle of each room and stops 3 s at a few viewpoints (P), chosen so every wall is within 3.5 m of at least two of them. Fewest overlapping scans.',
 pts=[SPAWN,(-0.5,-1.0),(1.3,-1.0),(1.25,0.4),(-0.6,0.45),(-2.6,1.2),(-4.3,1.5),(-4.3,3.3),(-6.3,3.3),(-6.3,-3.0),(-6.3,3.3),(-2.6,4.0),(-1.0,3.6),(-1.0,1.2),(-0.6,0.45),(1.25,0.4),(2.9,0.5),(3.6,1.2),(6.5,1.4),(6.5,4.2),(3.5,4.3),(1.2,4.6),(1.2,2.2),(1.2,4.6),(3.5,4.3),(3.5,1.2),(6.2,0.4),(6.2,-0.8),(5.4,-1.5),(5.4,-4.4),(5.4,-1.5),(6.2,-0.8),(6.2,0.4),(2.9,0.5),(1.25,0.4),(1.3,-1.0),(-0.5,-1.0),SPAWN],
 pauses=[(-0.5,-1.0),(-2.6,1.2),(-6.3,3.3),(-6.3,-3.0),(-2.6,4.0),(3.6,1.2),(6.5,4.2),(1.2,2.2),(5.4,-1.5),(5.4,-4.4)]),
}

# ---- D.1 and D.2: smooth versions (corners rounded into arcs, robot keeps driving through them)
SE_LOOP=[(5.45,-1.4),(5.45,-4.2),(7.12,-4.2),(7.12,-1.4),(5.45,-1.4)]   # around both cafe tables
OPT['D1']=dict(title='D.1 - D plus a smooth loop around the SE room tables',
 note='Route D, but the SE room is entered and the two cafe tables are circled once, with rounded corners; all gentle corners are driven without stopping.',
 base=[SPAWN,(-0.5,-1.0),(1.3,-1.0),(1.25,0.4),(-0.6,0.45),(-2.6,1.2),(-4.3,1.5),(-4.3,3.3),(-6.3,3.3),(-6.3,-3.0),(-6.3,3.3),(-2.6,4.0),(-1.0,3.6),(-1.0,1.2),(-0.6,0.45),(1.25,0.4),(2.9,0.5),(3.6,1.2),(6.5,1.4),(6.5,4.2),(3.5,4.3),(1.2,4.6),(1.2,2.2),(1.2,4.6),(3.5,4.3),(3.5,1.2),(6.2,0.4),(6.2,-0.8)]+SE_LOOP+[(6.2,-0.8),(6.2,0.4),(2.9,0.5),(1.25,0.4),(1.3,-1.0),(-0.5,-1.0),SPAWN],
 pauses=[(-0.5,-1.0),(-2.6,1.2),(-6.3,3.3),(-6.3,-3.0),(-2.6,4.0),(3.6,1.2),(6.5,4.2),(1.2,2.2),(5.45,-1.4)])
OPT['D2']=dict(title='D.2 - D optimised with the best of A, B and C',
 note='Slow (0.15 m/s) and smooth; loops only around tables in wide rooms (C); deep straight out-and-back in the narrow rooms (A, lesson from B); pauses where loops close (C, D).',
 base=[SPAWN,(-0.5,-1.0),(1.3,-1.0),(1.25,0.4),(-0.6,0.45),(-1.0,1.2),(-4.2,1.2),(-4.2,3.6),(-1.0,3.6),(-1.0,1.2),(-4.2,1.2),(-4.3,3.3),(-6.3,3.3),(-6.3,4.25),(-6.3,-3.3),(-6.3,3.3),(-4.2,3.6),(-1.0,3.6),(-1.0,1.2),(-0.6,0.45),(1.25,0.4),(2.9,0.5),(3.4,1.6),(6.6,1.6),(6.6,4.2),(3.4,4.2),(3.4,1.6),(3.4,4.2),(2.9,4.6),(1.2,4.6),(0.9,1.7),(1.2,4.6),(2.9,4.6),(3.4,4.2),(6.6,4.2),(6.6,1.6),(6.2,0.4),(6.2,-0.8)]+SE_LOOP+[(6.2,-0.8),(6.2,0.4),(2.9,0.5),(1.25,0.4),(1.3,-1.0),(-0.5,-1.0),SPAWN],
 pauses=[(-0.5,-1.0),(-4.2,1.2),(-6.3,3.3),(-6.3,-3.3),(-1.0,3.6),(1.25,0.4),(3.4,1.6),(6.6,4.2),(0.9,1.7),(5.45,-1.4)])
def fillet(pts,pauses,r=0.45,step=math.radians(15)):
    out=[pts[0]]; P=set(pauses)|{(1.3,-1.0)}   # sharp corner kept next to the mailbox
    for i in range(1,len(pts)-1):
        a,b,c=pts[i-1],pts[i],pts[i+1]
        u=(b[0]-a[0],b[1]-a[1]); v=(c[0]-b[0],c[1]-b[1]); lu=math.hypot(*u); lv=math.hypot(*v)
        ang=math.atan2(v[1],v[0])-math.atan2(u[1],u[0]); ang=(ang+math.pi)%(2*math.pi)-math.pi
        if b in P or abs(ang)<math.radians(10) or abs(ang)>math.radians(135) or lu<1e-6 or lv<1e-6:
            out.append(b); continue
        tdist=min(r*math.tan(abs(ang)/2),0.45*lu,0.45*lv); rr=tdist/math.tan(abs(ang)/2)
        ux,uy=u[0]/lu,u[1]/lu; vx,vy=v[0]/lv,v[1]/lv
        p0=(b[0]-ux*tdist,b[1]-uy*tdist); s=1 if ang>0 else -1
        cx,cy=p0[0]-s*uy*rr,p0[1]+s*ux*rr; a0=math.atan2(p0[1]-cy,p0[0]-cx)
        n=max(2,int(abs(ang)/step)+1)
        for j in range(n+1):
            th=a0+s*abs(ang)*j/n; out.append((round(cx+rr*math.cos(th),3),round(cy+rr*math.sin(th),3)))
    out.append(pts[-1]); return out
for k in ('D1','D2'):
    OPT[k]['pts']=fillet(OPT[k]['base'],OPT[k]['pauses'])
# ---- check and measure each option
report={}
for k,o in OPT.items():
    p=o['pts']; L=0; worst=(9,None); turns=0
    for (x0,y0),(x1,y1) in zip(p,p[1:]):
        seg=math.hypot(x1-x0,y1-y0); L+=seg; n=max(2,int(seg/0.02))
        for i in range(n+1):
            x=x0+(x1-x0)*i/n; y=y0+(y1-y0)*i/n; c=clear(x,y)
            if c<worst[0]: worst=(c,(round(x,2),round(y,2)))
    hd=[math.atan2(y1-y0,x1-x0) for (x0,y0),(x1,y1) in zip(p,p[1:]) if math.hypot(x1-x0,y1-y0)>1e-6]
    turn=sum(abs((b-a+math.pi)%(2*math.pi)-math.pi) for a,b in zip(hd,hd[1:]))
    t=L/0.15+turn/0.5+3*len(o['pauses'])
    bad=[]
    for (x0,y0),(x1,y1) in zip(p,p[1:]):
        n=max(2,int(math.hypot(x1-x0,y1-y0)/0.02)); m=min(clear(x0+(x1-x0)*i/n,y0+(y1-y0)*i/n) for i in range(n+1))
        if m<0.19: bad.append(((x0,y0),(x1,y1),round(m,2)))
    print(k,'too close:',bad)
    report[k]=dict(waypoints=len(p)-1,length_m=round(L,1),turning_deg=round(math.degrees(turn)),min_clearance_m=round(worst[0],2),at=worst[1],minutes_at_0p15=round(t/60,1),pauses=len(o['pauses']))
print(json.dumps(report,indent=1))
# ---- draw
S=70; X0,X1,Y0,Y1=-8.5,8.5,-6.2,6.2
def px(x,y): return ((x-X0)*S, (Y1-y)*S)
def svg(opt=None):
    w,h=(X1-X0)*S,(Y1-Y0)*S+ (70 if opt else 40)
    o=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" font-family="DejaVu Sans, Arial, sans-serif"><rect width="100%" height="100%" fill="#ffffff"/>']
    for gx in range(-8,9):
        a,_=px(gx,0); o.append(f'<line x1="{a}" y1="0" x2="{a}" y2="{(Y1-Y0)*S}" stroke="#e6e6e6"/>'); o.append(f'<text x="{a+2}" y="{(Y1-Y0)*S-4}" font-size="11" fill="#888">{gx}</text>')
    for gy in range(-6,7):
        _,b=px(0,gy); o.append(f'<line x1="0" y1="{b}" x2="{w}" y2="{b}" stroke="#e6e6e6"/>'); o.append(f'<text x="3" y="{b-3}" font-size="11" fill="#888">{gy}</text>')
    a,b=px(0,0); o.append(f'<text x="{w-120}" y="{(Y1-Y0)*S-18}" font-size="11" fill="#888">x (m), world frame</text><text x="{w-40}" y="14" font-size="11" fill="#888">y (m)</text>')
    for nm,x,y in ROOMS:
        a,b=px(x,y); o.append(f'<text x="{a}" y="{b}" font-size="15" fill="#9a9a9a" font-weight="bold" text-anchor="middle">{nm}</text>')
    for (x0,x1,y0,y1) in WR:
        a,b=px(x0,y1); o.append(f'<rect x="{a:.1f}" y="{b:.1f}" width="{(x1-x0)*S:.1f}" height="{(y1-y0)*S:.1f}" fill="#2b2b2b"/>')
    for nm,(x0,x1,y0,y1) in F:
        a,b=px(x0,y1); o.append(f'<rect x="{a:.1f}" y="{b:.1f}" width="{(x1-x0)*S:.1f}" height="{(y1-y0)*S:.1f}" fill="#f0a030" fill-opacity="0.85"/>')
        lx,ly,anc={'bookshelf_0':((x0+x1)/2,y0-0.22,'middle'),'bookshelf_1':((x0+x1)/2,y0-0.42,'middle'),'cabinet_1':(x1+0.06,y1-0.05,'start'),'bookshelf':(x1+0.06,y1-0.2,'start')}.get(nm,(x1+0.04,y0-0.17,'start'))
        a,b=px(lx,ly); o.append(f'<text x="{a:.1f}" y="{b:.1f}" font-size="11" fill="#9a5a00" text-anchor="{anc}">{nm}</text>')
    for nm,x,y,r in C:
        a,b=px(x,y); o.append(f'<circle cx="{a}" cy="{b}" r="{r*S}" fill="#f0a030" fill-opacity="0.85"/><text x="{a+r*S+3}" y="{b+4}" font-size="11" fill="#9a5a00">{nm}</text>')
    for x,y,nm in DOORS:
        a,b=px(x,y); o.append(f'<text x="{a}" y="{b+ (14 if y<0 else -6)}" font-size="10" fill="#2a78d6" text-anchor="middle">{nm}</text>')
    a,b=px(*SPAWN); o.append(f'<circle cx="{a}" cy="{b}" r="7" fill="#d62828"/><text x="{a+10}" y="{b+16}" font-size="12" fill="#d62828">spawn / reception (-2.0, -0.5)</text>')
    a,b=px(2,-2); o.append(f'<circle cx="{a}" cy="{b}" r="6" fill="#1baf7a"/><text x="{a+9}" y="{b+4}" font-size="12" fill="#138a5f">open spot (2, -2)</text>')
    if opt:
        pts=' '.join('%.1f,%.1f'%px(x,y) for x,y in opt['pts'])
        o.append(f'<polyline points="{pts}" fill="none" stroke="#2a78d6" stroke-width="3" stroke-linejoin="round" stroke-opacity="0.85"/>')
        for i,(x,y) in enumerate(opt['pts'][1:-1],1):
            a,b=px(x,y); o.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="3.5" fill="#2a78d6"/>')
        for x,y in opt['pauses']:
            a,b=px(x,y); o.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="9" fill="#eb6834"/><text x="{a:.1f}" y="{b+4:.1f}" font-size="10" fill="#fff" text-anchor="middle" font-weight="bold">P</text>')
        r=report[k]
        o.append(f'<text x="10" y="{(Y1-Y0)*S+24}" font-size="17" font-weight="bold" fill="#1b1b1a">{opt["title"]}</text>')
        o.append(f'<text x="10" y="{(Y1-Y0)*S+46}" font-size="12.5" fill="#333">{r["length_m"]} m, {r["waypoints"]} waypoints, about {r["minutes_at_0p15"]} min at 0.15 m/s, closest approach to an obstacle {r["min_clearance_m"]} m</text>')
    else:
        o.append(f'<text x="10" y="{(Y1-Y0)*S+26}" font-size="15" font-weight="bold" fill="#1b1b1a">TurtleBot3 House: walls at LiDAR height, furniture, doors (world coordinates, 1 m grid)</text>')
    o.append('</svg>'); return '\n'.join(o)
open(os.path.join(OUT,'plan.svg'),'w').write(svg())
for k,o in OPT.items(): open(os.path.join(OUT,f'option_{k}.svg'),'w').write(svg(o))
json.dump({k:{**OPT[k],**report[k],'pause_points':OPT[k]['pauses']} for k in OPT},open(os.path.join(OUT,'options.json'),'w'),indent=1)
