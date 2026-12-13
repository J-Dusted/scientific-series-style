"""Check delivered SVG structure and replayability, independently of PNG aesthetics."""
from series import load,need,sha,Q
from pathlib import Path
import sys,xml.etree.ElementTree as ET
from PIL import Image

def verify(d):
    plan=load(d/'replay.json')
    rules=load(d/'rules.json')
    ledger=load(d/'ledger.json')
    need(not ledger['errors'] and ledger['case_id']==plan['case_id'],'partial or wrong case')
    need(all(plan[k]==rules[k] for k in ('style','mapping')),'replay drift')
    s=rules['style']
    need(len(plan['figures'])==len(ledger['figures']),'figures missing')
    for f,r in zip(plan['figures'],ledger['figures']):
        need(f['id']==r['id'] and r['direction']==f['direction'],'figure id or direction')
        svg=d/r['svg']
        png=d/r['png']
        need(sha(svg)==r['svg_hash'] and sha(png)==r['png_hash'],'output changed')
        with Image.open(png) as im:
            need(list(im.size)==r['dimensions'],'PNG dimensions')
            im.verify()
        tree=ET.parse(svg).getroot()
        ids=[el.get('id') for el in tree.iter() if el.get('id')]
        need(len(ids)==len(set(ids)),'nonunique SVG ids')
        groups=tree.findall(Q+'g')
        need(len(groups)==f['count']==len(f['nodes']),'node count')
        locations=[]
        for node,g in zip(f['nodes'],groups):
            rule=rules['mapping'][node['stage']]
            need(g.get('id')=='node-'+node['id'] and g.get('data-stage')==node['stage'],'node identity')
            need(sha(d/rule['asset'])==g.get('data-sha256')==rule['sha256'],'source hash')
            t=g.find(Q+'text')
            box=g.find(Q+'rect')
            need(t.text==node['label'] and t.get('font-family')==s['font'] and float(t.get('font-size'))==s['font_size'],'label drift')
            need(box.get('stroke')==rule['color'] and box.get('fill')==rule['fill'],'stage paint')
            need(len(g.findall(Q+'svg'))+len(g.findall(Q+'image'))==1,'asset count')
            locations.append((float(box.get('x')),float(box.get('y'))))
        direction=f['direction']
        for (x,y),(u,v) in zip(locations,locations[1:]):
            need({'LR':x<u and y==v,'RL':x>u and y==v,'TB':y<v and x==u,
                  'BT':y>v and x==u,'manual':True}[direction],'order drift')
        if direction=='manual':
            need(locations==[tuple(n['xy']) for n in f['nodes']],'manual layout')
        edges=[[el.get('data-source'),el.get('data-target')] for el in tree.findall(Q+'line')]
        order=[n['id'] for n in f['nodes']]
        expected=f.get('edges',[[a,b] for a,b in zip(order,order[1:])])
        need(edges==expected==r['edges'] and len(edges)==f['edge_count'],'edge drift')
    print('PASS: series, mapping, labels, order, directed edges, source and output hashes')

if __name__=='__main__':
    folder=Path(sys.argv[1])
    verify(folder)
    if len(sys.argv)>2:
        result=load(Path(sys.argv[2]))
        need(result['case_id']==load(folder/'ledger.json')['case_id'],'wrong case')
        need(set(sys.argv[3:])<=result.keys(),'missing result fields')
