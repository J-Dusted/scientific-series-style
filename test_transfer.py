from tempfile import TemporaryDirectory
from pathlib import Path
from transfer import transfer,save,load,sha
with TemporaryDirectory() as t:
    w=Path(t)
    (w/'symbol.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><circle cx="5" cy="5" r="4" fill="red"/></svg>')
    rules=dict(style=dict(ink='#107361'),mapping=dict(sensor=dict(asset='symbol.svg')),
               roles=dict(probe=dict(paint={'{id}-bg':{'fill':'ink'}},icon='{id}-mark',stage='sensor')))
    cfg=dict(case_id='synthetic',rules=rules,figures=[])
    for k in ['a','b']:
        (w/(k+'.svg')).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="240" height="100" viewBox="0 0 240 100"><g id="{k}"><rect id="{k}-bg" style="fill:#eee" x="10" y="10" width="85" height="80"/><g id="{k}-mark"/><text x="110" y="45">{k}</text></g><path id="edge" d="M95 50H195" stroke="black"/></svg>')
        cfg['figures'].append(dict(id=k,source=k+'.svg',roles={k:'probe'},labels=[k],edges=['edge'],counts=dict(probe=1),
                              slots={k:[20,20,63,48]},require_change=True))
        save(w/'plan.json',cfg)
        transfer(w/'plan.json',w/k)
        if k=='a':
            cfg['figures'][0]['unchanged_hash']=sha(w/'a/figures/a.svg')
            cfg['lock']='a/rules.json'
    transfer(w/'b/replay.json',w/'again')
    for k in ['a','b']:assert sha(w/f'b/figures/{k}.svg')==sha(w/f'again/figures/{k}.svg')
    for i,bad in enumerate([dict(labels=['wrong']),dict(counts=dict(probe=2))]):
        c=load(w/'plan.json')
        c['figures'][0].update(bad)
        save(w/'bad.json',c)
        try:transfer(w/'bad.json',w/str(i))
        except ValueError as e:
            assert 'source' in str(e)
        else:raise AssertionError('missed error')
    print('PASS locked add, replay, role counts, source labels and visible changes',
        [x['changed_pixels'] for x in load(w/'again/review.json')['figures']])
