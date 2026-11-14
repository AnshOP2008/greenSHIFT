"""Real browser, real official feed, public city coordinates, temporary DB."""
import json, os, socket, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

root=Path(__file__).resolve().parents[1]
out=root/'artifacts'/'alert-context-browser';out.mkdir(parents=True,exist_ok=True)
with socket.socket() as sock:
    sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
url=f'http://127.0.0.1:{port}'
with tempfile.TemporaryDirectory(prefix='greenshift-alert-qa-') as tmp:
    env=dict(os.environ,PORT=str(port),GREENSHIFT_DB=str(Path(tmp)/'qa.sqlite3'),GREENSHIFT_ENABLE_ML='0')
    server=subprocess.Popen([sys.executable,'server.py'],cwd=root,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try: urllib.request.urlopen(url+'/api/health',timeout=1).close(); break
            except OSError: time.sleep(.2)
        results=[];errors=[]
        with sync_playwright() as pw:
            browser=pw.chromium.launch()
            for name,width in [('desktop',1440),('mobile',390)]:
                context=browser.new_context(viewport={'width':width,'height':960})
                context.add_init_script("localStorage.setItem('gs-location',JSON.stringify({name:'Delhi city centre · QA coordinates',lat:28.6139,lon:77.209}))")
                page=context.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
                with page.expect_response(lambda r:'/api/alerts?lat=28.6139' in r.url,timeout=90000) as pending:
                    page.goto(url+'/#water'); page.locator('[data-water-tab="alerts"]').click()
                response=pending.value; assert response.ok
                data=response.json()
                expect(page.locator('#water-panel')).to_contain_text('no match or missing geometry never means an all-clear')
                if data.get('alerts'):
                    expect(page.locator('#water-panel')).to_contain_text('Selected point:')
                with page.expect_response(lambda r:'/api/alerts?lat=28.6139' in r.url,timeout=90000) as refreshed:
                    page.locator('#refresh-official-alerts').click()
                again=refreshed.value.json();assert again['assessed_at']>=data['assessed_at']
                assert not page.evaluate('document.documentElement.scrollWidth>innerWidth+1')
                page.screenshot(path=str(out/f'{name}-official-context.png'))
                results.append({'viewport':name,'available':data.get('available'),'messages':len(data.get('alerts',[])),
                    'states':sorted({row['location_match'] for row in data.get('alerts',[])}),'assessed_at':again['assessed_at']})
                context.close()
            browser.close()
        assert not errors,errors
        (out/'results.json').write_text(json.dumps({'checks':results,'pageErrors':errors,'notice':'Actual official sample; not warning accuracy/coverage validation. Public city-centre demonstration coordinates, not user GPS.'},indent=2),encoding='utf-8')
        print(json.dumps(results))
    finally:
        server.terminate();server.wait(timeout=10)
