"""Run python Eclipse/tools/portico.py [PhasmaCook.exe]. Metres, Y up, no OBJ axis conversion."""
from collections import defaultdict
from math import sin, cos, pi, tau
from pathlib import Path
import json, random, subprocess, sys, tempfile
import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[1]
obj = root/'Assets/Objects/portico'
tex = root/'Assets/Textures/portico'
for d in obj,tex:
    d.mkdir(exist_ok=True, parents=True)
rng = random.Random(26)
noise = np.random.default_rng(26)
y,x = np.indices((1024,1024))/1024*tau
warp = sum(np.asarray(Image.fromarray(noise.normal(size=(k,k)).astype('f')).resize((1024,1024)))/k
           for k in (4,8,16,32,64,128,256))
v = np.abs(np.sin(x+2*y+warp*5+sin(.4)*np.cos(3*x-y)))
stone = .91+.16*warp-.23*np.exp(-v*12)-.18*np.exp(-v*100)+noise.normal(0,.019,v.shape)
Image.fromarray(np.uint8(255*np.clip(stone,0,1))).convert('RGB').save(tex/'calcite.png')

# base colour, metalness, roughness
mats = dict(ivory=([.88,.8,.68],0,.38), tile=([.71,.66,.57],0,.18),
            basalt=([.065,.09,.11],.18,.24), cliff=([.155,.14,.13],0,.83),
            bronze=([.42,.19,.075],.82,.33), patina=([.06,.155,.15],.66,.35),
            gold=([.96,.57,.17],.9,.2), water=([.024,.095,.113],.42,.065),
            fire=([1,.6,.16],.3,.24), lumen=([1,.55,.12],.4,.22))
faces = defaultdict(list)
part = 'Hall'
def quad(m,*p):
    faces[part,m].append(p)

def box(m,x,y,z,w,h,d,a=0,floor=False):
    # Rotate about Z for relief work, or Y for pavement.
    c,s = cos(a),sin(a)
    def pt(i,j,k):
        u,v,t=i*w/2,j*h/2,k*d/2
        if floor:
            return x+c*u-s*t,y+v,z+s*u+c*t
        return x+c*u-s*v,y+s*u+c*v,z+t
    p = [pt(i,j,k) for k in (-1,1) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    for ids in ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
        quad(m,*(p[i] for i in ids))

def arc(m,x,y,z,r,w,start=0,end=tau,floor=False,n=144):
    def pair(a):
        return [(x+q*cos(a),y,z+q*sin(a)) if floor else (x+q*cos(a),y+q*sin(a),z)
                for q in (r-w/2,r+w/2)]
    u,v=pair(start)
    for i in range(1,n+1):
        a,b=pair(start+(end-start)*i/n)
        quad(m,*( (u,a,b,v) if floor else (u,v,b,a) ))
        u,v=a,b

def column(x,z,h,r):
    box('ivory',x,.23,z,2.7*r,.46,2.7*r)
    # Turned plinth, torus mouldings, fluted shaft, echinus.
    profile=[(.46,1.3),(.57,1.34),(.68,1.31),(.74,1.15),(.81,1.19),(.9,1.19),
             (.98,1.04),(1.05,1),(h*.38,.98),(h-1.42,.82),(h-1.36,.91),
             (h-1.24,.91),(h-1.17,.83),(h-.98,.85),(h-.93,.97),
             (h-.84,.99),(h-.69,1.19),(h-.45,1.27)]
    last=None
    for j,(level,radius) in enumerate(profile):
        ring=[]
        for i in range(80):
            a=tau*i/80
            q=r*(radius-([0,.052,.071,.052][i%4] if 7<=j<=9 else 0))
            ring.append((x+q*cos(a),level,z+q*sin(a)))
        if last:
            for i in range(80):
                quad('gold' if j in (5,11,15) else 'ivory',last[i-1],ring[i-1],ring[i],last[i])
        last=ring
    box('ivory',x,h-.225,z,2.72*r,.45,2.72*r)

# Gate relief: concentric split solar seal with radial teeth and corner bosses.
for s,part in ((-1,'doorL'),(1,'doorR')):
    box('bronze',s*2.5,0,0,5,9.96,.38)
    box('patina',s*2.5,0,.2,4.55,9.52,.04)
    for inset,w in ((.13,.14),(.32,.036),(.66,.079)):
        for t in (-1,1):
            box('gold',s*(2.5+t*(2.5-inset)),0,.25,w,10-2*inset,.13)
            box('gold',s*2.5,t*(5-inset),.25,5-2*inset,w,.13)
    for j in range(28):
        for u in (.49,4.51):
            box('bronze',s*u,(j-13.5)*.323,.265,.19,.19,.11,pi/4)
    start=-s*pi/2
    for r,w,m in ((3.97,.08,'gold'),(3.54,.56,'bronze'),(3.76,.04,'gold'),(3.28,.04,'gold'),
                  (3.09,.025,'fire'),(1.59,.18,'bronze'),(1.46,.04,'gold'),(1.33,.16,'fire'),(.65,1.29,'basalt')):
        arc(m,0,0,.35+r*.008,r,w,start,start+pi)
    for i in range(60):
        a=start+pi*(i+.5)/60
        for r,l,w,m in ((3.54,.35 if i%5==0 else .17,.045,'gold'),
                        (2.27,1.38 if i%2 else .85,.062 if i%2 else .12,'gold' if i%2 else 'bronze')):
            box(m,r*cos(a),r*sin(a),.345,l,w,.11,a)
    for t in (-1,1):
        for r,w in ((.52,.05),(.39,.14),(.16,.3)):
            arc('gold' if r>.2 else 'fire',s*3.59,t*3.57,.32+r*.02,r,w,n=36)

part='Hall'
box('basalt',0,-2,42,12,3.4,24)
box('basalt',0,5,54.3,12,10,.6)
for i in range(6):
    z=32+4*i
    box('basalt',0,10.45,z,12,.9,3.54)
    for s in (-1,1):
        box('ivory',s*5.45,5,z,.9,10,3.48)
        box('basalt',s*5.45,2,z,.86,4,4)
        column(s*4.22,z,9.48,.55)
        box('fire',s*4.94,2,z+1.5,.14,3,.07)
        box('gold',s*3.2,9.55,z,.13,.2,3.6)
    box('ivory',0,9.74,z,10,.52,1.6)
    for t in (-1,1):
        box('gold',0,9.52,z+t*.73,10,.14,.075)
for s in (-1,1):
    box('ivory',s*7.9,5,29.58,5.8,10,.36)
    column(s*6.28,31.42,10,.84)
    box('fire',s*4.98,5,30.48,.055,9.97,.05)
box('ivory',0,10.66,29.3,21.6,1.32,5)
box('gold',0,10.3,29.3,21.9,.14,5.2)

part='Paving'
box('basalt',0,-1.3,6,44,2,48)
for z in range(-17,54,2):
    extent=22 if z<30 else 5
    for x in range(1-extent,extent,2):
        if abs(z)<12 and 10<abs(x)<16:
            continue
        box('basalt' if abs(x)>=extent-1 else 'tile',x,-.26,z,1.986,.52,1.986)
for s in (-1,1):
    box('water',13*s,-.157,0,6,.22,24)
    for x in (10,16):
        box('ivory',x*s,.047,0,.32,.094,24.5)
        box('gold',x*s,.1,0,.065,.016,24.5)
    for z in (-12,12):
        box('ivory',13*s,.047,z,5.68,.094,.36)
    for x,w,m in ((2.35,.46,'basalt'),(2.15,.04,'gold'),(2.55,.04,'gold'),(2.35,.03,'lumen')):
        box(m,s*x,.004 if m=='basalt' else .012,32,w,.008,44)
for z,R in ((0,9.85),(20,6),(42,2)):
    for r,w,m in ((.93,.115,'basalt'),(.99,.008,'gold'),(.88,.009,'gold'),(.81,.006,'lumen'),(.56,.012,'gold'),(.27,.045,'basalt')):
        arc(m,0,.02 if m=='basalt' else .024,z,R*r,R*w,floor=True)
    for i in range(120):
        a=tau*i/120
        box('gold',.932*R*cos(a),.028,z+.932*R*sin(a),(.081 if i%5==0 else .036)*R,.009,.009*R,a,True)
        if i%5==0:
            box('bronze',.54*R*cos(a),.035,z+.54*R*sin(a),.46*R if i%10==0 else .26*R,.009,.014*R,a,True)

part='Stoa'
for s in (-1,1):
    for i in range(10):
        z=-15+4.6*i
        column(19*s,z,13,.95)
        if i%2==0:
            for y,w,h,m in ((.42,1.3,.84,'basalt'),(.91,1.5,.14,'gold'),(1.31,1,.67,'bronze'),(1.7,1.28,.18,'gold'),(1.87,.79,.19,'fire')):
                box(m,s*17,y,z,w,h,w)
    for y,w,h,m in ((13.34,2.78,.68,'ivory'),(13.76,3,.16,'gold'),(14.25,2.84,.82,'basalt'),
                    (14.76,3.21,.2,'ivory'),(14.95,3.4,.18,'gold'),(15.21,3.6,.34,'ivory')):
        box(m,s*19,y,5.7,w,h,44.4)
    for i in range(48):
        for dx in (-.16,0,.16):
            box('ivory',s*19,14.25,-15.92+.92*i+dx,3.02,.79,.105)
    for i in range(12):
        box('ivory',s*21.35,.41,-16+4*i,1,.82,3.97)
        box('gold',s*21.35,.87,-16+4*i,1.1,.1,3.97)

part='Crags'
for y,w,h,m in ((-2,45,1,'ivory'),(-2.66,45.4,.32,'bronze'),(-3.12,46,.6,'ivory'),(-7,42,7.3,'basalt')):
    box(m,0,y,6,w,h,w+4)
box('cliff',0,-20,6,36,30,40)
for i in range(110):
    a=tau*i/110
    scale=max(abs(cos(a)),abs(sin(a)))
    x,z=19*cos(a)/scale,6+21*sin(a)/scale
    top=rng.uniform(-7,-3.6)
    prev=None
    for level in (top,-10,-17,-24,-35):
        ring=[]
        for j in range(7):
            angle=a+j*tau/7
            radius=rng.uniform(2,4.4)
            ring.append((x+radius*cos(angle),level,z+radius*sin(angle)))
        if prev:
            for j in range(7):
                quad('cliff',ring[j-1],prev[j-1],prev[j],ring[j])
        else:
            for j in range(7):
                quad('cliff',ring[j],ring[j-1],(x,top+.15,z),ring[j])
        prev=ring
for s in (-1,1):
    for i in range(10):
        z=-15+4.6*i
        box('ivory',s*21,-6.8,z,2.8,6.8,2)
        box('bronze',s*21,-4,z,3.1,.35,2.4)

def write_mesh(path,quads):
    p=np.asarray(quads)
    n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    length=np.linalg.norm(n,axis=1)
    assert np.all(length>1e-8)
    n/=length[:,None]
    axis=np.abs(n).argmax(axis=1)
    rows=np.arange(len(p))
    uv=np.stack([p[rows,:,(axis+j)%3] for j in (1,2)],axis=-1)/4
    with path.open('w') as f:
        f.write('o mesh\n')
        np.savetxt(f,p.reshape(-1,3),'v %.6f %.6f %.6f')
        np.savetxt(f,uv.reshape(-1,2),'vt %.6f %.6f')
        np.savetxt(f,n,'vn %.6f %.6f %.6f')
        for i in range(len(p)):
            a,b,c,d=[f'{j}/{j}/{i+1}' for j in range(4*i+1,4*i+5)]
            f.write(f'f {a} {b} {c}\n')
            if not np.array_equal(p[i,0],p[i,3]):
                f.write(f'f {a} {c} {d}\n')

cook=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root.parents[1]/'PhasmaEngine/build-ninja-physics/Release/PhasmaCook.exe'
nodes=[]
with tempfile.TemporaryDirectory() as tmp:
    batch=Path(tmp)/'batch.txt'
    with batch.open('w') as manifest:
        for (part,m),quads in faces.items():
            name='Portico_'+part+'_'+m
            src=Path(tmp)/(name+'.obj')
            dest=obj/(name+'.pemesh')
            write_mesh(src,quads)
            print(src,dest,sep='\t',file=manifest)
            color,metal,rough=mats[m]
            node=dict(name=name,mesh='portico/'+dest.name,color=color,metal=metal,rough=rough)
            if m in ('ivory','tile','cliff','basalt'):
                node.update(texture='portico/calcite.png')
            if part.startswith('door'):
                node.update(motion=part,pos=[0,5,30])
            if m=='fire':
                node.update(emission=[5,2,.34])
            if m=='lumen':
                node.update(motion='glow',emission=[4,1.9,.34])
            nodes.append(node)
    run=subprocess.run([cook,'--batch',batch],cwd=cook.parent,capture_output=True,text=True)
    log=run.stdout+run.stderr
    for line in log.splitlines():
        if any(t in line.lower() for t in ('warn','error','failed','Batch done')):
            print(line)
    assert not run.returncode and f'{len(nodes)} ok' in log, log[-1000:]
    assert all((root/'Assets/Objects'/n['mesh']).stat().st_size>100 for n in nodes)
(root/'tools/portico.json').write_text(json.dumps(nodes,indent=2))
print(len(nodes),'pieces',sum(1+(q[0]!=q[3]) for group in faces.values() for q in group),'triangles')
