"""Compile an explicit series plan to editable, self-contained figures. Python 3.10+."""
import base64,copy,hashlib,json,re,shutil,subprocess,sys,unicodedata
from pathlib import Path
import xml.etree.ElementTree as ET
from collections import Counter
from itertools import combinations

SVG='http://www.w3.org/2000/svg'
ET.register_namespace('',SVG)
XL='http://www.w3.org/1999/xlink'
ET.register_namespace('xlink',XL)
Q='{'+SVG+'}'

def need(ok,why):
    if not ok:
        raise ValueError(why)

def load(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def save(p,v):
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def ident(s):
    need(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',s),'unsafe identifier '+s)
    return s

def add(parent,tag,**attrs):
    return ET.SubElement(parent,Q+tag,{k.replace('_','-'):str(v) for k,v in attrs.items()})

def icon(parent,path,prefix,x,y,size):
    if path.suffix.lower() in ('.png','.jpg','.jpeg'):
        kind='png' if path.suffix.lower()=='.png' else 'jpeg'
        img=add(parent,'image',x=x,y=y,width=size,height=size,preserveAspectRatio='xMidYMid meet')
        img.set('{'+XL+'}href','data:image/'+kind+';base64,'+base64.b64encode(path.read_bytes()).decode())
        return
    need(path.suffix.lower()=='.svg','use SVG or permitted raster asset')
    tree=ET.parse(path).getroot()
    need(tree.tag==Q+'svg' and 'viewBox' in tree.attrib,'need SVG namespace and viewBox')
    ids=[e.get('id') for e in tree.iter() if 'id' in e.attrib]
    need(len(ids)==len(set(ids)),'duplicate asset ids')
    for e in tree.iter():
        need(e.tag.split('}')[-1] not in ('script','style','foreignObject','animate','set'),'flatten CSS and remove active content')
        for k,v in list(e.attrib.items()):
            key=k.split('}')[-1]
            need(not key.lower().startswith('on'),'event attribute')
            if key=='id':
                e.set(k,prefix+'-'+v)
            elif key=='href':
                need(v.startswith('#') and v[1:] in ids,'external or broken asset link')
                e.set(k,'#'+prefix+'-'+v[1:])
            elif 'url(' in v:
                for ref in re.findall(r'url\(([^)]+)\)',v):
                    need(ref.startswith('#') and ref[1:] in ids,'unresolved paint')
                e.set(k,v.replace('url(#','url(#'+prefix+'-'))
    tree.attrib.update(x=str(x),y=str(y),width=str(size),height=str(size),preserveAspectRatio='xMidYMid meet')
    parent.append(tree)

def preview(svg,png):
    try:
        import cairosvg
    except (ImportError,OSError):
        cairosvg=None
    if cairosvg:
        cairosvg.svg2png(url=str(svg),write_to=str(png))
        return 'cairosvg'
    if shutil.which('rsvg-convert'):
        subprocess.run(['rsvg-convert','-o',str(png),str(svg)],check=True)
        return 'rsvg-convert'
    if shutil.which('inkscape'):
        subprocess.run(['inkscape',str(svg),'--export-filename='+str(png)],check=True)
        return 'inkscape'
    import resvg_py
    png.write_bytes(resvg_py.svg_to_bytes(svg_string=svg.read_text(encoding='utf8')))
    return 'resvg_py'

def text(parent,s,x,y,size,font,color,weight,space):
    w=sum(1 if unicodedata.east_asian_width(c) in 'WF' else .63 for c in s)*size
    need(w<=space,'label may overflow: '+s)
    add(parent,'text',x=x,y=y,font_family=font,font_size=size,font_weight=weight,
        text_anchor='middle',fill=color).text=s

def build(f,style,mapping,root,out):
    key=ident(f['id'])
    nodes=f['nodes']
    ids=[ident(n['id']) for n in nodes]
    need(len(ids)==len(set(ids)) and len(ids)==f['count']>0,'node count/id mismatch')
    orient=f['direction']
    need(orient in ('LR','RL','TB','BT','manual'),'direction')
    edges=f.get('edges',[[a,b] for a,b in zip(ids,ids[1:])])
    need(len(edges)==f['edge_count'],'edge count')
    need(all(a in ids and b in ids and a!=b for a,b in edges),'edge endpoint')
    need(Counter(n['stage'] for n in nodes)==Counter(f['stage_counts']),'stage count')
    bw,bh=style['box']
    pad,gap=style['padding'],style['gap']
    size=style['icon']
    fs=style['font_size']
    title=f.get('title','')
    top=pad+(style['title_size']+pad if title else 0)
    need(0<size<=bw-12 and size+fs+22<=bh and gap>14 and pad>0,'geometry')
    horiz=orient in ('LR','RL')
    cols,rows=(len(ids),1) if horiz else (1,len(ids))
    W,H=f.get('canvas',[2*pad+cols*bw+(cols-1)*gap,top+pad+rows*bh+(rows-1)*gap])
    pos={}
    for j,n in enumerate(nodes):
        k=len(ids)-1-j if orient in ('RL','BT') else j
        x,y=n['xy'] if orient=='manual' else (pad+(k*(bw+gap) if horiz else 0),top+(0 if horiz else k*(bh+gap)))
        need(0<=x<=W-bw and top<=y<=H-bh,'box outside canvas')
        pos[n['id']]=(x,y)
    for (x,y),(u,v) in combinations(pos.values(),2):
        need(abs(x-u)>=bw or abs(y-v)>=bh,'overlapping nodes')
    svg=ET.Element(Q+'svg',width=str(W),height=str(H),viewBox=f'0 0 {W} {H}')
    add(svg,'title').text=title or key
    add(svg,'rect',width=W,height=H,fill=style['background'])
    if title:
        text(svg,title,W/2,pad+style['title_size'],style['title_size'],style['font'],style['ink'],700,W-pad)
    arrow=add(add(svg,'defs'),'marker',id='tip',markerWidth=8,markerHeight=8,refX=7,refY=4,orient='auto')
    add(arrow,'path',d='M0 1 L7 4 L0 7 Z',fill=style['arrow'])
    for j,(a,b) in enumerate(edges):
        x,y=pos[a]
        u,v=pos[b]
        dx,dy=u-x,v-y
        t=.5/max(abs(dx)/bw,abs(dy)/bh)
        x1,y1=x+bw/2+t*dx,y+bh/2+t*dy
        x2,y2=u+bw/2-t*dx,v+bh/2-t*dy
        need((x1-x2)**2+(y1-y2)**2>(8*style['stroke'])**2,'arrow too short')
        add(svg,'line',id='edge-'+str(j),data_source=a,data_target=b,x1=x1,y1=y1,x2=x2,y2=y2,
            stroke=style['arrow'],stroke_width=style['stroke'],marker_end='url(#tip)')
    ledger=[]
    for n in nodes:
        name=n['id']
        x,y=pos[name]
        stage=n['stage']
        rule=mapping[stage]
        group=add(svg,'g',id='node-'+name,data_stage=stage,data_asset=rule['asset'],data_sha256=rule['sha256'])
        add(group,'rect',x=x,y=y,width=bw,height=bh,rx=style['radius'],fill=rule['fill'],
            stroke=rule['color'],stroke_width=style['stroke'])
        icon(group,root/rule['asset'],'asset-'+name,x+(bw-size)/2,y+(bh-fs-size-10)/2,size)
        text(group,n['label'],x+bw/2,y+bh-14,fs,style['font'],style['ink'],style['weight'],bw-14)
        ledger.append(dict(node=name,stage=stage,label=n['label'],asset=rule['asset'],sha256=rule['sha256'],xy=[x,y]))
    p=out/(key+'.svg')
    ET.ElementTree(svg).write(p,encoding='utf-8',xml_declaration=True)
    png=out/(key+'.png')
    backend=preview(p,png)
    from PIL import Image
    with Image.open(png) as im:
        im.load()
        need(im.size==(W,H) and len(set(im.convert('L').getextrema()))>1,'invalid rendering')
    return dict(id=key,source=f['source'],nodes=ledger,direction=orient,edges=edges,renderer=backend,
                dimensions=[W,H],svg=p.name,png=png.name,svg_hash=sha(p),png_hash=sha(png))

def compile_series(plan,out):
    cfg=load(plan)
    root=plan.parent
    style=cfg['style']
    mapping=copy.deepcopy(cfg['mapping'])
    out.mkdir(parents=True,exist_ok=False)
    (out/'assets').mkdir()
    need(len({f['id'].lower() for f in cfg['figures']})==len(cfg['figures'])>0,'duplicate figure ids')
    for stage,r in mapping.items():
        src=root/r['asset']
        h=sha(src)
        need(h==r.get('sha256',h),'asset drift: '+stage)
        target=out/'assets'/(h[:20]+src.suffix.lower())
        shutil.copyfile(src,target)
        r.update(asset=target.relative_to(out).as_posix(),sha256=h)
    rules=dict(style=style,mapping=mapping)
    if 'lock' in cfg:
        locked=load(root/cfg['lock'])
        need(locked['style']==style,'style drift')
        for k,v in locked['mapping'].items():
            need(mapping.get(k)==v,'mapping drift: '+k)
    save(out/'rules.json',rules)
    save(out/'replay.json',dict(case_id=cfg['case_id'],figures=cfg['figures'],lock='rules.json',**rules))
    shutil.copyfile(__file__,out/'series.py')
    report=dict(case_id=cfg['case_id'],status='partial',figures=[],errors={})
    for f in cfg['figures']:
        try:
            report['figures'].append(build(f,style,mapping,out,out))
        except Exception as e:
            report['errors'][f['id']]=type(e).__name__+': '+str(e)
        save(out/'ledger.json',report)
    if not report['errors']:
        report['status']='rendered_pending_review'
    save(out/'ledger.json',report)
    print(report['status'],report['errors'])
    return report

if __name__=='__main__':
    sys.exit(int(bool(compile_series(Path(sys.argv[1]),Path(sys.argv[2]))['errors'])))
