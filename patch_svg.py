"""Replace designated icon layers and selected presentation properties in a trusted SVG."""
import sys,shutil
from pathlib import Path
import xml.etree.ElementTree as ET
from series import Q,load,save,sha,need,icon,preview,ident,add

def apply(plan,out):
    c=load(plan)
    rules=plan.parent/c['rules']
    cfg=load(rules)
    out.mkdir(parents=True,exist_ok=False)
    records=[]
    names=set()
    for f in c['figures']:
        name=ident(f['id'])
        need(name.lower() not in names,'duplicate figure')
        names.add(name.lower())
        src=plan.parent/f['source']
        tree=ET.parse(src)
        root=tree.getroot()
        need(root.tag==Q+'svg','expected SVG')
        def labels():
            return [''.join(t.itertext()) for t in root.iter(Q+'text')]
        before=labels()
        lookup={e.get('id'):e for e in root.iter() if e.get('id')}
        need(len(lookup)==sum(bool(e.get('id')) for e in root.iter()),'duplicate id')
        need(len(set(f['nodes']))==f['count'] and set(f['nodes'])<=lookup.keys(),'node identity')
        need(not list(root.iter(Q+'style')) or not f.get('paint'),'resolve stylesheet cascade before painting')
        changes=[]
        for target,params in f.get('paint',{}).items():
            e=lookup[target]
            for attr,key in params.items():
                need(attr in ('fill','stroke','font-family','font-size','font-weight','stroke-width'),'forbidden attribute')
                new=str(cfg['style'][key])
                # Inline declarations override SVG presentation attributes.
                inline=e.get('style','')
                previous=e.get(attr)
                if inline:
                    need('/*' not in inline and 'url(' not in inline.lower(),'resolve complex style before patch')
                    declarations=[]
                    for pair in inline.split(';'):
                        if not pair.strip(): continue
                        k,sep,v=pair.partition(':')
                        need(sep and k.strip(),'malformed CSS')
                        if k.strip().lower()==attr:
                            previous=v.strip()
                            pair=k+':'+new+(' !important' if '!important' in v.lower() else '')
                        declarations.append(pair)
                    e.set('style',';'.join(declarations))
                changes.append([target,attr,previous,new])
                e.set(attr,new)
        for target,params in f.get('icons',{}).items():
            e=lookup[target]
            need(e.tag==Q+'g' and len(list(e.iter(Q+'text')))==0,'use a standalone icon group without labels')
            need(not any(t.get('id') in f['nodes'] for t in e.iter() if t is not e),'nested science node')
            rule=cfg['mapping'][params['stage']]
            asset=rules.parent/rule['asset']
            need(sha(asset)==rule['sha256'],'changed asset')
            x,y,w=params['slot']
            need(w>0,'slot size')
            for child in list(e):
                e.remove(child)
            icon(e,asset,'replacement-'+ident(target),x,y,w)
            e.set('data-stage',params['stage'])
            changes.append([target,'icon',params['stage'],sha(asset)])
        need(labels()==before,'text drift')
        ids=[t.get('id') for t in root.iter() if t.get('id')]
        need(len(ids)==len(set(ids)) and set(f['nodes'])<=set(ids),'id loss or collision')
        import re
        for el in root.iter():
            for key,val in el.attrib.items():
                if key.split('}')[-1]=='href' and val.startswith('#'):
                    need(val[1:] in ids,'broken target '+val)
                for ref in re.findall(r'url\(\s*#([^) ]+)',val):
                    need(ref in ids,'broken paint, marker or clip '+ref)
        svg=out/(name+'.svg')
        png=out/(name+'.png')
        tree.write(svg,encoding='utf8',xml_declaration=True)
        renderer=preview(svg,png)
        records.append(dict(id=name,source=str(src),input_hash=sha(src),output_hash=sha(svg),
                            nodes=f['nodes'],labels=before,changes=changes,renderer=renderer,preview=sha(png)))
        save(out/'patch_log.json',dict(case_id=c['case_id'],figures=records))
if __name__=='__main__':
    apply(Path(sys.argv[1]),Path(sys.argv[2]))
