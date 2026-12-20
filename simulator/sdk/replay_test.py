"""Exercise saved tapes in offline Studio using the application's real playback loop."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import json
import os
import sys
import hashlib
import subprocess
import math

app=Path(sys.argv[1]).resolve()
folder=Path(sys.argv[2])
report=json.loads((folder/'report.json').read_text())
cases=report['profiles']
assert len(cases)==18 and report['hardware'] is False
with sync_playwright() as playwright:
    browser=playwright.chromium.launch(executable_path=os.getenv('CHROMIUM'),
        args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-dev-shm-usage'])
    page=browser.new_page(viewport={'width':1280,'height':820},offline=True)
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto(app.as_uri())
    for case in cases:
        name=case['id']
        assert name.isalpha()
        data=(folder/(name+'.json')).read_bytes()
        assert hashlib.sha256(data).hexdigest()==case['replay_sha256']
        record=json.loads(data)
        rows=page.evaluate("""t=>{
            reset(validateTape(t));
            const states=[];
            for(let i=0;i<t.inputs.length;i++){
                tick();
                const s=sim.state;
                states.push([s.x,s.y,s.z,s.pitch,s.yaw,s.roll,s.voltage,s.source,s.reason,s.contacts,s.pilotVideo]);
            }
            tick();
            if(!paused||replay||sim.engine!=='wasm')throw Error('Replay did not end cleanly');
            return JSON.stringify(states);
        }""",record)
        states=json.loads(rows)
        assert len(states)==case['steps']==2200
        assert all(len(a)==11 and all(type(x) in (int,float) and math.isfinite(x) for x in a[:7]) for a in states)
        compare='bit-identical JSON'
        if hashlib.sha256(rows.encode()).hexdigest()!=case['hash']:
            trace=subprocess.check_output(['node','-e',"""
                const {simulate}=require('./headless.cjs');
                const t=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
                simulate({...t.config,inputs:t.inputs,trace:true}).then(({states})=>
                    process.stdout.write(JSON.stringify(states)));
            """],cwd=Path(__file__).resolve().parent,input=data)
            assert hashlib.sha256(trace).hexdigest()==case['hash'],name
            expected=json.loads(trace)
            assert len(expected)==len(states)==2200
            for i,(a,b) in enumerate(zip(states,expected)):
                assert a[7:]==b[7:],(name,i,a[7:],b[7:])
            delta,frame,col=max((abs(x-y),i,k) for i,(a,b) in enumerate(zip(states,expected))
                       for k,(x,y) in enumerate(zip(a[:7],b[:7])))
            compare=f'exact discrete fields, max absolute difference {delta:g} at {frame} field {col}'
            assert delta<=1e-10,(name,delta,frame,col)
        assert all(row[-1]==(name!='camera' or not 400<=index<490)
                   for index,row in enumerate(states)), name
        print(name,len(states),'states matched',compare)
    assert not errors,errors
    print('PASS',browser.version,'offline browser playback vs Node and pilot video')
    browser.close()
