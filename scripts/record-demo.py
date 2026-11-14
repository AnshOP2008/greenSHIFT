"""Record an actual captioned, model-first demonstration with disposable data.

The fixed TACO example is intentionally the documented model failure, not a
cherry-picked success. Captions are a recording overlay, not application output.
"""
import hashlib
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
import time
import urllib.request
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'artifacts'/'final-demo-v3'
OUT.mkdir(parents=True, exist_ok=True)
manifest = json.loads((ROOT/'data/taco-benchmark/manifest.json').read_text())
example = next(row for row in manifest['records'] if row['label'] == 'plastic')
photo = ROOT/'data/taco-benchmark'/example['path']
assert hashlib.sha256(photo.read_bytes()).hexdigest() == example['sha256']
token = secrets.token_urlsafe(32)
with socket.socket() as sock:
    sock.bind(('127.0.0.1',0)); port = sock.getsockname()[1]
url = f'http://127.0.0.1:{port}'
errors, scenes = [], []
with tempfile.TemporaryDirectory(prefix='greenshift-demo-') as tmp:
    env = dict(os.environ, PORT=str(port), GREENSHIFT_DB=str(Path(tmp)/'demo.sqlite3'), GREENSHIFT_ENABLE_ML='1', GREENSHIFT_MODEL_PATH=str(ROOT/'models/greenshift-selected'), GREENSHIFT_CPU_THREADS='2', GREENSHIFT_ADMIN_TOKEN=token)
    log = (OUT/'server.log').open('w')
    server = subprocess.Popen([str(ROOT/'.venv-ml/Scripts/python.exe'),'server.py'], cwd=ROOT, env=env, stdout=log, stderr=log)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(url+'/api/health',timeout=1).close(); break
            except OSError:
                time.sleep(.25)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(slow_mo=250)
            context = browser.new_context(viewport={'width':1440,'height':960}, accept_downloads=True, record_video_dir=str(Path(tmp)/'video'), record_video_size={'width':1440,'height':960})
            page = context.new_page(); recording = page.video
            page.on('pageerror', lambda error: errors.append(str(error)))
            def caption(text, seconds=7):
                scenes.append(text)
                page.evaluate('''text=>{let n=document.getElementById('recording-caption');if(!n){n=document.createElement('div');n.id='recording-caption';n.style.cssText='position:fixed;bottom:16px;left:260px;right:24px;z-index:10000;padding:16px 22px;border-radius:10px;background:rgba(8,30,22,.97);color:white;font:600 20px/1.5 system-ui;box-shadow:0 3px 20px #0004;pointer-events:none;border:1px solid #b8d990';document.body.append(n)}const d=document.querySelector('dialog[open]');if(d){d.append(n);n.style.cssText='position:sticky;bottom:0;z-index:10000;padding:14px;margin-top:16px;border-radius:8px;background:#081e16;color:white;font:600 16px/1.5 system-ui;pointer-events:none'}else{document.body.append(n);n.style.cssText='position:fixed;bottom:16px;left:260px;right:24px;z-index:10000;padding:16px 22px;border-radius:10px;background:rgba(8,30,22,.97);color:white;font:600 20px/1.5 system-ui;box-shadow:0 3px 20px #0004;pointer-events:none;border:1px solid #b8d990'}n.textContent=text}''', text)
                page.wait_for_timeout(seconds*1000)
            page.goto(url+'/#scan')
            caption('greenSHIFT · A working environmental-action prototype. Recognition is experimental: 17/31 (54.8%) correct on a small held-out litter-crop set. Always confirm the material.',9)
            page.locator('#waste-image').set_input_files(str(photo))
            caption('Real trained ResNet18, not a mocked response. This fixed stress photo is annotated PLASTIC in TACO. This is the same fixed example used before adaptation, not a newly cherry-picked success.',7)
            with page.expect_response(lambda r:r.url.endswith('/api/classify') and r.request.method=='POST',timeout=120000) as pending:
                page.locator('#analyze').click()
            result=pending.value.json(); assert result['available'] is True
            expect(page.locator('#scan-result')).to_contain_text(result['material'],ignore_case=True)
            caption(f"Actual result: {result['material'].upper()} for an annotated PLASTIC crop. One demonstration does not establish accuracy. Material, contents and local acceptance still require confirmation.",10)
            page.screenshot(path=str(OUT/'model-example.png'),full_page=True)
            page.locator('summary').click();page.locator('#manual-material').select_option('plastic');page.locator('#contamination').select_option('unsure')
            page.locator('#manual-guide').click()
            caption('The user explicitly selects and confirms PLASTIC. Guidance explains preparation, sources and local acceptance uncertainty. It does not certify recyclability.',8)
            with page.expect_download() as receipt:page.locator('#export-decision').click()
            receipt.value.save_as(str(OUT/'example-decision-receipt.json'))
            caption('Save a decision receipt: material, contamination answer, guidance and sources. This is an audit of advice, not proof of collection or environmental savings.',7)
            page.locator('#confirm-disposal').click();page.locator('[data-view="activity"]').click()
            caption('DEMO self-report only: this automated recording did not dispose of an item. Activity distinguishes the scan and self-reported action; no kilograms or carbon savings are invented.',8)
            page.locator('[data-view="community"]').click();page.locator('[data-action="report"]').first.click()
            page.locator('#report-title').fill('DEMO: blocked drain observation');page.locator('#report-type').select_option(label='Blocked drains')
            page.locator('#report-description').fill('Fictional demonstration at 0,0. No actual environmental incident or resident evidence is claimed.')
            page.locator('#report-lat').fill('0');page.locator('#report-lon').fill('0');page.locator('#report-form button[type="submit"]').click()
            expect(page.locator('.report-card')).to_be_visible()
            page.locator('[data-action="vote"]').click();page.locator('[data-action="evidence"]').click()
            page.locator('#evidence-description').fill('DEMO observation for workflow review only, not real-world evidence.');page.locator('#evidence-form button').click()
            expect(page.locator('.report-details summary')).to_contain_text('1 additions')
            caption('A clearly fictional community report: add observations, support and follow-through. Votes indicate attention, not truth; nothing is sent to authorities.',8)
            page.goto(url+'/moderate.html');page.locator('#token').fill(token);page.locator('#login button').click()
            expect(page.locator('#desk')).to_be_visible();page.locator('#reports select').select_option('under-review')
            page.locator('#reports textarea').fill('DEMO review: read the fictional report and example observation; no real incident is verified.');page.locator('#reports button').click()
            expect(page.locator('#audit')).to_contain_text('under-review')
            caption('The review desk records a reasoned status change and audit history. A moderator review is not official agency verification or proof of illegality.',8)
            page.goto(url+'/#community');page.locator('#notifications-button').click()
            expect(page.locator('#modal-content')).to_contain_text('under-review')
            caption('Followers receive an in-app status update. Anonymous browser sessions are prototype identity; this is not push delivery or verified-resident identity.',7)
            page.locator('#modal-close').click();page.locator('[data-view="water"]').click();page.locator('[data-water-tab="alerts"]').click()
            expect(page.locator('#water-panel')).not_to_contain_text('Loading the official national feed',timeout=60000)
            caption('Official NDMA Sachet national RSS/CAP preview: agency, area, issue/expiry, severity and source remain visible. Not location matched, exhaustive or an all-clear.',8)
            page.locator('[data-water-tab="scenario"]').click();page.locator('[data-preset="stress"]').click()
            expect(page.locator('#scenario-result')).to_contain_text('127500')
            caption('Scenario lab is explicitly hypothetical arithmetic, not a flood probability or safe-route forecast. River outlooks and seasonal rainfall statistics remain research context.',7)
            page.locator('[data-water-tab="audit"]').click()
            caption('Measured honestly: current checkpoint17/31 correct (54.8%), five-class macro-F1 0.456. Paper0/3. This small crop benchmark is not representative user-photo accuracy. No user pilot or measured diversion is claimed.',10)
            context.close();recording.save_as(str(ROOT/'artifacts/greenshift-demo.webm'));browser.close()
        (OUT/'recording.json').write_text(json.dumps({'scenes':scenes,'page_errors':errors,'model_result':result,'example':example,'limitations':['Silent captioned recording; captions are a recording overlay','Fictional report and self-reported demonstration action','Actual fixed example, no fabricated prediction','No publishing or external submission']},indent=2),encoding='utf-8')
        assert not errors,errors
        print('Saved actual captioned demo to artifacts/greenshift-demo.webm')
    finally:
        server.terminate();server.wait(timeout=10);log.close()
