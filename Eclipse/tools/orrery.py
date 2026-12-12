"""Run python Eclipse/tools/orrery.py [PhasmaCook.exe]. Metres, PE Y-up."""
from collections import defaultdict
from math import cos, sin, tau, hypot
from pathlib import Path
import json
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
cook = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root.parents[1]/'PhasmaEngine/build-ninja-physics/Release/PhasmaCook.exe'
out = root/'Assets/Objects/orrery'
out.mkdir(parents=True, exist_ok=True)
materials = {
    'bronze': ([.46,.205,.078], .81,.34),
    'gold': ([.98,.59,.19], .82,.25),
    'night': ([.022,.052,.065], .55,.31),
    'ivory': ([.68,.56,.42], .12,.46),
    'fire': ([1,.56,.13], .36,.27),
}
parts = defaultdict(list)

def circle(n, phase=0):
    return [phase+tau*i/n for i in range(n)]

def polar(r,a):
    return r*cos(a), r*sin(a)

# Sweep a counterclockwise radial/depth section; split the normals at each
# profile break, interpolate around the bearing. Horizontal maps Z to Y.
def band(mat,r,w,d,z=0,b=.015,n=192,center=(0,0),arc=None,h=False):
    l,u = r-w/2,r+w/2
    f,t = z-d/2,z+d/2
    b = min(b,w*.35,d*.35)
    assert l>0 and b>0
    profile = [(l+b,f),(u-b,f),(u,f+b),(u,t-b),(u-b,t),(l+b,t),(l,t-b),(l,f+b)]
    start,span = arc if arc else (0,tau)
    angles = [start+span*i/n for i in range(n+1)]
    def axes(x,y,z):
        return (x,z,-y) if h else (x,y,z)
    def point(p,a):
        x,y = polar(p[0],a)
        return axes(x+center[0],y+center[1],p[1])
    faces = parts[mat]
    for p,q in zip(profile,profile[1:]+profile[:1]):
        dr,dz = q[1]-p[1],p[0]-q[0]
        length = hypot(dr,dz)
        def pair(a):
            normal = axes(*polar(dr/length,a),dz/length)
            return [(point(v,a),normal) for v in (p,q)]
        prev = pair(start)
        for a in angles[1:]:
            curr = pair(a)
            faces.append([prev[0],curr[0],curr[1],prev[1]])
            prev = curr
    if arc:
        for a,s in ((start,-1),(start+span,1)):
            normal = axes(-s*sin(a),s*cos(a),0)
            faces.append([(point(p,a),normal) for p in profile[:: -s]])

def marks(mat,r,width,depth,z,count,length,phase=0):
    for a in circle(count,phase):
        band(mat,r,width,depth,z,.009,1,arc=(a-length/r/2,length/r))

def wheel(r,a,size,z):
    c = polar(r,a)
    for m,ratio,w,d in [('bronze',.83,.19,.15),('gold',.69,.09,.19),
                        ('gold',.24,.21,.23),('fire',.115,.2,.26)]:
        band(m,size*ratio,size*w,d,z,.012,40,c)
    for angle in circle(8,a):
        band('gold',.49*size,.38*size,.12,z,.012,2,c,(angle-.09,.18))
    for angle in circle(24,a):
        band('bronze',.95*size,.14*size,.11,z,.008,1,c,(angle-.065,.13))

def rotor(i,r,w):
    # A sandwich of raised gilded lips, oxidized dial, and a divided scale.
    d = .48 if i%2==0 else .30
    band('bronze',r,w,d,b=.052)
    band('night',r,w*.69,d+.012)
    for side in (-1,1):
        band('gold',r+side*w*.411,.055,d+.053,b=.017)
    band('fire',r-w*.235,.034,d+.036)
    if i in (0,2,4,6):
        count = (240,180,120,90)[i//2]
        marks('gold',r+.13*w,.21*w,d+.047,0,count,.034)
        marks('gold',r+.04*w,.43*w,d+.071,0,count//5,.073)
        marks('fire',r+.04*w,.34*w,d+.082,0,count//15,.042)
        marks('bronze',r+w*.54,.13*w,d*.58,0,count//2,.123)
    else:
        marks('gold',r,.94*w,d+.092,0,24,.142)
        marks('fire',r,.45*w,d+.11,0,24,.073)
    if i in (1,3,5):
        for a in circle(4, i*tau/16):
            for side in (-1,1):
                wheel(r,a,.46 if i==1 else .40,side*.30)
    if i==0:
        for a in circle(12):
            c = polar(r,a)
            band('gold',.235,.118,.69,0,.026,32,c)
            band('night',.12,.16,.71,0,.023,24,c)
            band('fire',.085,.134,.739,0,.022,16,c)

def cradle():
    # Curved bronze yoke and double line of gold molding.
    for mat,r,w,d in [('bronze',10.48,.67,1.08),('night',10.48,.42,1.11),
                      ('gold',10.74,.092,1.19),('gold',10.22,.092,1.19),
                      ('fire',10.48,.047,1.14)]:
        band(mat,r,w,d,b=.045,center=(0,12),arc=(-tau/2,tau/2))
    for side in (-1,1):
        x = side*10.93
        for mat,r,w,d in [('bronze',.47,.38,1.62),('gold',.49,.12,1.75),
                          ('night',.24,.35,1.82),('fire',.162,.25,1.88)]:
            band(mat,r,w,d,center=(x,12),n=64,b=.045)
        for mat,r,y,d in [('night',1.25,.25,.5),('gold',1.17,.54,.11),
                          ('ivory',1,.84,.53),('bronze',.86,1.23,.38),
                          ('night',.686,6.1,9.5),('bronze',.82,10.94,.37),
                          ('gold',.91,11.21,.17),('bronze',.79,11.46,.35)]:
            band(mat,r*.51,r*.98,d,y,.05,32,(x,0),h=True)
        for a in circle(16):
            band('bronze',.684,.119,9.29,6.1,.03,3,(x,0),(a-.119,.238),True)
        for y in (1.45,1.65,10.52,10.72):
            band('gold',.72,.103,.096,y,.02,48,(x,0),h=True)
    for mat,r,y,d in [('night',7,.105,.21),('bronze',6.73,.254,.09),
                      ('ivory',6.46,.39,.2),('night',5.99,.56,.16),
                      ('gold',5.67,.66,.067),('night',5.52,.72,.093),
                      ('bronze',2.42,.87,.23),('gold',2.19,1,.065),
                      ('night',2,1.19,.33),('bronze',1.79,1.49,.32)]:
        band(mat,r*.501,r*.998,d,y,.04,h=True)
    for r in (3,3.2,4.87,5.25):
        band('fire' if r==4.87 else 'gold',r,.049,.034,.77,h=True)
    for a in circle(96):
        band('gold',4.36,.74,.03,.77,.008,1,arc=(a-.006,.012),h=True)

nodes = []
batch = []
def export(folder,label,motion='static',**fields):
    for mat,faces in parts.items():
        name = 'Orrery_'+label+'_'+mat
        obj = folder/(name+'.obj')
        with obj.open('w') as stream:
            stream.write('o mesh\nvt 0 0\n')
            ids = {}
            for face in faces:
                indices = []
                for v in face:
                    if v not in ids:
                        ids[v] = len(ids)+1
                        stream.write('v %.6f %.6f %.6f\nvn %.6f %.6f %.6f\n'%(*v[0],*v[1]))
                    indices.append(ids[v])
                for j in range(1,len(indices)-1):
                    stream.write('f '+' '.join(f'{k}/1/{k}' for k in (indices[0],indices[j],indices[j+1]))+'\n')
        target = out/(name+'.pemesh')
        batch.append(f'{obj}\t{target}\n')
        color,metal,rough = materials[mat]
        key = 'glow' if motion=='static' and mat=='fire' else motion
        node = dict(name=name,mesh='orrery/'+target.name,color=color,metal=metal,rough=rough,motion=key,**fields)
        if mat=='fire':
            node['emission'] = [6,2.52,.39]
        nodes.append(node)
    parts.clear()

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for i,(r,w) in enumerate([(9.55,.72),(8.58,.29),(7.67,.69),(6.77,.27),
                                   (5.92,.59),(5.12,.26),(4.33,.58)]):
            rotor(i,r,w)
            export(folder,'Dial'+str(i),'ring',pos=[0,12,0],index=i)
        cradle()
        export(folder,'Yoke')
        for r,w in [(1,.024),(.94,.008),(.89,.004)]:
            band('fire',r,w,.035,b=.001,n=256,h=True)
        export(folder,'Pulse','wave',pos=[0,1.2,0])
        manifest = folder/'batch.txt'
        manifest.write_text(''.join(batch))
        run = subprocess.run([cook,'--batch',manifest],cwd=cook.parent,capture_output=True,text=True)
        log = run.stdout+run.stderr
        print(log)
        assert not run.returncode and f'{len(nodes)} ok' in log
        assert all((root/'Assets/Objects'/node['mesh']).stat().st_size>100 for node in nodes)
        Path(__file__).with_suffix('.json').write_text(json.dumps(nodes,indent=2)+'\n')
