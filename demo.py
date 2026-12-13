"""Create a synthetic plan with two reusable geometric icons. No official inputs."""
from series import save,compile_series,load
from verify import verify
from pathlib import Path
import sys,copy

def run(root):
    root.mkdir(parents=True,exist_ok=False)
    icons={'disk':'<circle cx="24" cy="24" r="17"/><circle cx="24" cy="24" r="6" fill="white"/>',
           'tile':'<path d="M24 3L45 24 24 45 3 24Z"/><path d="M13 24H35" stroke="white" stroke-width="4"/>'}
    rules={}
    for k,c,b in [('disk','#126457','#ECF8F4'),('tile','#385494','#F0F4FC')]:
        (root/(k+'.svg')).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" fill="{c}">{icons[k]}</svg>',encoding='utf8')
        rules[k]=dict(asset=k+'.svg',color=c,fill=b)
    style=dict(font='DejaVu Sans',ink='#152E43',arrow='#415C70',background='#FFFFFF',font_size=19,
               weight=600,title_size=24,box=[176,138],padding=28,gap=56,icon=76,radius=14,stroke=2)
    first=dict(id='a',title='A   /   Sequence',source='synthetic diagram A',direction='LR',count=3,edge_count=2,
               stage_counts={'disk':2,'tile':1},nodes=[dict(id='p',stage='disk',label='Start'),
               dict(id='q',stage='tile',label='Check'),dict(id='r',stage='disk',label='End')])
    p=dict(case_id='example',style=style,mapping=rules,figures=[first])
    save(root/'plan.json',p)
    compile_series(root/'plan.json',root/'one')
    verify(root/'one')
    p['lock']='one/rules.json'
    second=copy.deepcopy(first)
    second.update(id='b',direction='TB',title='B / Review',source='synthetic diagram B')
    p['figures'].append(second)
    save(root/'added.json',p)
    compile_series(root/'added.json',root/'two')
    verify(root/'two')
    assert (root/'one/a.svg').read_bytes()==(root/'two/a.svg').read_bytes()
    second.update(direction='RL',count=2,edge_count=1,stage_counts={'disk':1,'tile':1})
    second['nodes'].pop()
    save(root/'replacement.json',p)
    compile_series(root/'replacement.json',root/'three')
    verify(root/'three')
    assert (root/'one/a.svg').read_bytes()==(root/'three/a.svg').read_bytes()
    compile_series(root/'three/replay.json',root/'again')
    verify(root/'again')
    for key in ('a','b'):
        assert (root/f'three/{key}.svg').read_bytes()==(root/f'again/{key}.svg').read_bytes()
    p['style']['font_size']=20
    save(root/'bad.json',p)
    try:
        compile_series(root/'bad.json',root/'drift')
        raise AssertionError('missed change')
    except ValueError as e:
        assert 'style drift' in str(e)
    p['style']['font_size']=19
    second['count']=3
    save(root/'invalid.json',p)
    out=compile_series(root/'invalid.json',root/'invalid')
    assert 'b' in out['errors'] and len(out['figures'])==1
    print('PASS addition, replacement, replay, style drift and wrong count')

if __name__=='__main__':
    run(Path(sys.argv[1]))

