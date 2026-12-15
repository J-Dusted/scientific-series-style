"""Apply one role map to existing static SVGs. Keep original edges and scientific labels."""
from pathlib import Path
import sys,shutil,copy
import xml.etree.ElementTree as ET
from collections import Counter
from series import Q,need,sha,save,load,ident,preview
from patch_svg import apply
from PIL import Image,ImageChops,ImageDraw

def transfer(plan,out):
    c=load(plan)
    root=plan.parent
    rules=copy.deepcopy(c['rules'])
    out.mkdir(parents=True,exist_ok=False)
    (out/'inputs').mkdir()
    (out/'assets').mkdir()
    for key,m in rules.get('mapping',{}).items():
        path=root/m['asset']
        h=sha(path)
        need(m.get('sha256',h)==h,'asset changed: '+key)
        asset='assets/'+h[:24]+path.suffix.lower()
        shutil.copyfile(path,out/asset)
        m.update(asset=asset,sha256=h)
    if 'lock' in c:need(load(root/c['lock'])==rules,'rule drift')
    save(out/'rules.json',rules)
    figs=[]
    seen=set()
    index=[]
    for f in c['figures']:
        key=ident(f['id'])
        need(key.lower() not in seen,'duplicate figure')
        seen.add(key.lower())
        path=root/f['source']
        doc=ET.parse(path).getroot()
        nodes={e.get('id'):e for e in doc.iter() if e.get('id')}
        labels=[''.join(t.itertext()) for t in doc.iter(Q+'text')]
        need(labels==f['labels'],'source labels differ from inventory '+key)
        need(Counter(f['roles'].values())==Counter(f['counts']),'source role counts '+key)
        source='inputs/'+key+'.svg'
        shutil.copyfile(path,out/source)
        f['source']=source
        row=dict(id=key,source=source,nodes=list(f['roles']),count=sum(f['counts'].values()),paint={},icons={})
        for target,role in f['roles'].items():
            need(target in nodes,'missing source node '+target)
            node=nodes[target]
            rule=rules['roles'][role]
            children={e.get('id'):e for e in node.iter() if e.get('id')}
            def resolve(pattern):
                k=pattern.replace('{id}',target)
                need(k in children,'wrong sublayer '+k)
                return k
            for pattern,attrs in rule.get('paint',{}).items():
                k=resolve(pattern)
                need(k not in row['paint'],'duplicate style assignment')
                row['paint'][k]=attrs
            asset=None
            if 'icon' in rule:
                k=resolve(rule['icon'])
                need(k not in row['icons'],'duplicate icon slot')
                x,y,w,h=f['slots'][target]
                need(min(w,h)>0,'slot')
                size=min(w,h)
                row['icons'][k]=dict(stage=rule['stage'],slot=[x+(w-size)/2,y+(h-size)/2,size])
                asset=rules['mapping'][rule['stage']]['sha256']
            index.append(dict(figure=key,node=target,role=role,asset_sha256=asset))
        for edge in f.get('edges',[]):
            need(edge in nodes and edge not in row['icons'],'missing or replaced edge')
        figs.append(row)
    need(bool(figs),'no figures')
    save(out/'replay.json',dict(c,lock='rules.json',rules=rules))
    save(out/'compiled.json',dict(case_id=c['case_id'],rules='rules.json',figures=figs))
    for module in ['transfer.py','series.py','patch_svg.py']:
        shutil.copyfile(Path(__file__).with_name(module),out/module)
    apply(out/'compiled.json',out/'figures')
    report=dict(case_id=c['case_id'],bindings=index,status='pending_review',figures=[])
    sheet=Image.new('RGB',(1020,len(figs)*290),'#efefef')
    draw=ImageDraw.Draw(sheet)
    for j,f in enumerate(c['figures']):
        k=f['id']
        orig=out/f['source']
        result=out/'figures'/(k+'.svg')
        def geometry(file):
            doc=ET.parse(file).getroot()
            attrs=('x','y','x1','x2','y1','y2','width','height','d','points','transform','marker-end','marker-start','viewBox')
            shapes={e.get('id'):e for e in doc.iter() if e.get('id')}
            return [[e.tag]+[e.get(a) for a in attrs] for e in [doc]+[shapes[t] for t in list(f['roles'])+f.get('edges',[])]]
        need(geometry(orig)==geometry(result),'geometry drift')
        png=out/'figures'/(k+'.png')
        before=out/'inputs'/(k+'.png')
        preview(orig,before)
        def flatten(p):
            with Image.open(p) as im:
                a=im.convert('RGBA')
                b=Image.new('RGB',a.size,'white')
                b.paste(a,mask=a.getchannel('A'))
                return b
        left,right=flatten(before),flatten(png)
        need(left.size==right.size,'changed viewport')
        delta=ImageChops.difference(left,right)
        mask=ImageChops.lighter(ImageChops.lighter(delta.getchannel(0),delta.getchannel(1)),delta.getchannel(2))
        changed=mask.width*mask.height-mask.histogram()[0]
        if f.get('require_change'):need(changed>0,'no visible change '+k)
        if f.get('unchanged_hash'):need(sha(result)==f['unchanged_hash'],'formerly approved figure changed')
        for i,im in enumerate((left,right)):
            im.thumbnail((496,250))
            draw.text((12+i*510,290*j+6),k+('  BEFORE' if not i else '  AFTER'),fill='#163949')
            sheet.paste(im,(i*510+(510-im.width)//2,j*290+28+(250-im.height)//2))
        report['figures'].append(dict(id=k,svg_sha256=sha(result),png_sha256=sha(png),edges=f.get('edges',[]),
            labels=f['labels'],counts=f['counts'],changed_pixels=changed,changed_box=mask.getbbox()))
    sheet.save(out/'comparison.png')
    save(out/'review.json',report)
    print('checked',len(figs),'figures,',len(index),'role bindings')
if __name__=='__main__':transfer(*map(Path,sys.argv[1:]))
