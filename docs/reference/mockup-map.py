import json,math
t=json.load(open('/tmp/claude-0/w/wa/package/countries-110m.json'))
sx,sy=t['transform']['scale']; tx,ty=t['transform']['translate']
arcs=[]
for a in t['arcs']:
    x=y=0; pts=[]
    for dx,dy in a: x+=dx;y+=dy; pts.append((x*sx+tx,y*sy+ty))
    arcs.append(pts)
def proj(lon,lat):  # Natural Earth I
    p=math.radians(lat); l=math.radians(lon); p2=p*p; p4=p2*p2
    x=l*(0.8707-0.131979*p2+p4*(-0.013791+p4*(0.003971*p2-0.001529*p4)))
    y=p*(1.007226+p2*(0.015085+p4*(-0.044475+0.028874*p2-0.005916*p4)))
    return x,y
def ring(idx):
    pts=[]
    for i in idx:
        a=arcs[i] if i>=0 else arcs[~i][::-1]
        pts.extend(a if not pts else a[1:])
    return pts
S=150; W=960
out={}; allxy=[]
for g in t['objects']['countries']['geometries']:
    gid=g.get('id')
    if gid in (None,'010'): continue
    polys=g['arcs'] if g['type']=='MultiPolygon' else [g['arcs']] if g['type']=='Polygon' else []
    d=''
    for poly in polys:
        for r in poly:
            pts=[proj(*p) for p in ring(r)]
            xy=[(W/2+x*S, 250-y*S) for x,y in pts]
            allxy+=xy
            d+='M'+'L'.join(f'{x:.1f},{y:.1f}' for x,y in xy)+'Z'
    out[gid]=d
xs=[p[0] for p in allxy]; ys=[p[1] for p in allxy]
print(min(xs),max(xs),min(ys),max(ys), len(json.dumps(out)))
json.dump({'vb':[round(min(xs)),round(min(ys)),round(max(xs)-min(xs)),round(max(ys)-min(ys))],'p':out},open('/tmp/claude-0/build/map.json','w'),separators=(',',':'))
