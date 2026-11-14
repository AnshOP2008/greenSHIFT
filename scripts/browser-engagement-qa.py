"""Chromium participation journeys against a disposable, ML-disabled server."""
import io
import base64
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'artifacts' / 'browser-engagement-qa'


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    checks, errors, overflow = [], [], []
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    url = f'http://127.0.0.1:{port}'
    token = secrets.token_urlsafe(32)
    image = Image.new('RGB', (1000, 600), '#e8eedf')
    draw = ImageDraw.Draw(image)
    draw.rectangle((80,180,920,440), fill='#435d52')
    draw.rectangle((180,220,780,400), fill='#d0bf8c')
    draw.text((80,60), 'SYNTHETIC DEMO - NOT A REAL INCIDENT', fill='black', font_size=32)
    draw.text((210,280), 'Illustrated drain fixture', fill='black', font_size=30)
    image = image.resize((2400, 1440))
    exif = Image.Exif()
    exif[315] = 'DEMO METADATA'
    image.save(OUT/'synthetic-demo-photo.jpg', exif=exif)
    fixture_bytes = (OUT/'synthetic-demo-photo.jpg').read_bytes()
    assert b'DEMO METADATA' in fixture_bytes
    assert Image.open(io.BytesIO(fixture_bytes)).getexif()[315] == 'DEMO METADATA'
    with tempfile.TemporaryDirectory(prefix='greenshift-engagement-') as temp:
        env = dict(os.environ, PORT=str(port), GREENSHIFT_DB=str(Path(temp)/'qa.db'), GREENSHIFT_ENABLE_ML='0', GREENSHIFT_ADMIN_TOKEN=token)
        process = subprocess.Popen([sys.executable,'server.py'],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            for _ in range(60):
                try:
                    urllib.request.urlopen(url+'/api/health',timeout=1).close()
                    break
                except OSError:
                    time.sleep(.25)
            else:
                raise RuntimeError('QA server unavailable')
            with sync_playwright() as pw:
                browser = pw.chromium.launch()
                context = browser.new_context(viewport={'width':1440,'height':960},accept_downloads=True)
                page = context.new_page()
                page.on('pageerror',lambda e: errors.append(str(e)))
                def progress(ctx=context):
                    return ctx.request.get(url+'/api/progress').json()['total_points']
                def shot(name):
                    expect(page.locator('#toast')).not_to_have_class('show', timeout=6000)
                    expect(page.locator('#toast')).to_have_css('opacity','0')
                    page.evaluate('window.scrollTo(0,0)')
                    page.screenshot(path=str(OUT/(name+'.png')),full_page=True)
                    if name in ('desktop-feed', 'desktop-profile'):
                        page.screenshot(path=str(OUT/('gallery-'+name+'.png')))
                    size = page.evaluate('({width:innerWidth,content:document.documentElement.scrollWidth})')
                    if size['content']>size['width']+1:
                        overflow.append(dict(screen=name,**size))
                def evidence(target, text):
                    target.locator('[data-action="evidence"]').click()
                    target.locator('#evidence-description').fill(text)
                    target.locator('#evidence-form button').click()
                    expect(target.locator('#evidence-form')).to_be_hidden()
                page.goto(url+'/#community')
                page.locator('[data-action="report"]').first.click()
                page.locator('#report-title').fill('DEMO: synthetic drain illustration')
                page.locator('#report-description').fill('Fictional automated browser test. Synthetic illustration; no real incident or environmental evidence.')
                page.locator('#report-type').select_option(label='Blocked drains')
                page.locator('#report-lat').fill('0')
                page.locator('#report-lon').fill('0')
                page.locator('#report-photo').set_input_files(str(OUT/'synthetic-demo-photo.jpg'))
                page.locator('#report-form button[type="submit"]').click()
                expect(page.locator('.report-card')).to_contain_text('DEMO: synthetic')
                assert progress()==5
                saved_report = context.request.get(url+'/api/reports').json()['reports'][0]
                rid = saved_report['id']
                assert saved_report['image'].startswith('data:image/jpeg;base64,')
                saved_bytes = base64.b64decode(saved_report['image'].split(',', 1)[1])
                saved_image = Image.open(io.BytesIO(saved_bytes))
                assert saved_image.format == 'JPEG'
                assert max(saved_image.size) <= 1600
                assert saved_image.size == (1600, 960)
                assert 315 not in saved_image.getexif()
                assert b'DEMO METADATA' not in saved_bytes
                checks.append('browser report upload resizes 2400px fixture to 1600px JPEG and removes embedded EXIF Artist marker')
                page.locator('[data-action="photo"]').click()
                expect(page.locator('.full-evidence-image')).to_be_visible()
                page.locator('#modal-close').click()
                page.locator('[data-action="vote"]').click()
                expect(page.locator('[data-action="vote"]')).to_have_attribute('aria-pressed','true')
                page.locator('[data-action="follow"]').click()
                expect(page.locator('[data-action="follow"]')).to_contain_text('Follow')
                assert progress()==5
                evidence(page,'DEMO own synthetic observation: no actual evidence claimed.')
                expect(page.locator('.report-details summary')).to_contain_text('1 additions')
                assert progress()==5
                checks.append('UI report with labelled synthetic photo, enlarge, support/follow zero XP and own evidence zero XP')
                other = browser.new_context(viewport={'width':390,'height':844})
                other_page = other.new_page()
                other_page.on('pageerror',lambda e: errors.append(str(e)))
                other_page.goto(url+'/#community')
                expect(other_page.locator('.report-card')).to_be_visible()
                assert progress(other)==0
                evidence(other_page,'DEMO second browser synthetic observation; no real evidence.')
                expect(other_page.locator('.report-details summary')).to_contain_text('2 additions')
                assert progress(other)==3
                checks.append('second context begins isolated and earns 3 XP for evidence on another report')
                page.goto(url+'/#scan')
                page.locator('summary').click()
                page.locator('#manual-material').select_option('plastic')
                page.locator('#contamination').select_option('no')
                page.locator('#manual-guide').click()
                expect(page.locator('#confirm-disposal')).to_be_visible()
                page.locator('#confirm-disposal').click()
                expect(page.locator('#toast')).to_contain_text('recorded')
                assert progress()==10
                activity = context.request.get(url+'/api/activity').json()['activities'][0]
                replay = context.request.post(url+'/api/activity',data={k:activity[k] for k in ['type','title','details']}).json()
                assert replay['reward']['points']==0
                checks.append('manual guidance UI disposal earns 5 XP; identical API replay earns zero')
                for status in ['under-review','resolved','under-review','resolved']:
                    response = context.request.post(url+f'/api/reports/{rid}/status',data={'status':status,'note':'DEMO moderator test only; synthetic report reviewed.'},headers={'Authorization':'Bearer '+token})
                    assert response.ok
                assert progress()==20
                page.goto(url+'/#community')
                page.reload()
                expect(page.locator('.report-card')).to_contain_text('resolved')
                page.locator('#report-search').fill('DEMO')
                page.locator('#report-sort').select_option('votes')
                page.locator('[data-action="refresh-community"]').click()
                expect(page.locator('#report-search')).to_have_value('DEMO')
                expect(page.locator('#report-sort')).to_have_value('votes')
                expect(page.locator('.report-card')).to_be_visible()
                checks.append('explicit feed refresh retains search and sort selections')
                page.locator('.report-details summary').click()
                expect(page.locator('.status-history article')).to_have_count(5)
                shot('desktop-feed')
                checks.append('moderator API status changes render in UI timeline; repeated resolved rewards owner once')
                page.locator('.avatar').click()
                expect(page.locator('.progress-card')).to_contain_text('20 XP')
                page.reload()
                expect(page.locator('.progress-card')).to_contain_text('20 XP')
                shot('desktop-profile')
                page.locator('[data-action="reward-rules"]').click()
                expect(page.locator('#modal-content')).to_contain_text('Daily limits reset at midnight UTC')
                page.locator('#modal-close').focus()
                assert page.evaluate('document.querySelector("#modal").contains(document.activeElement)')
                page.keyboard.press('Escape')
                expect(page.locator('#modal')).not_to_be_visible()
                checks.append('rules dialog close control accepts keyboard focus and Escape closes dialog')
                page.locator('#profile-privacy').click()
                with page.expect_download() as download:
                    page.locator('#privacy-export').click()
                exported = json.loads(Path(download.value.path()).read_text(encoding='utf-8'))
                assert exported['recognition'] and exported['reports'] and exported['activity']
                page.locator('#privacy-confirm').check()
                page.locator('#privacy-clear').click()
                expect(page.locator('#privacy-result')).to_contain_text('cleared')
                assert progress()==20
                after = context.request.get(url+'/api/privacy/export').json()
                assert after['activity']==[] and after['recognition']==exported['recognition']
                page.locator('#modal-close').click()
                checks.append('profile reload persists points, rules dialog, privacy download and clear preserve ledger')
                page.set_viewport_size({'width':390,'height':844})
                page.goto(url+'/#community')
                expect(page.locator('.report-card')).to_be_visible()
                shot('mobile-feed')
                page.locator('.avatar').click()
                expect(page.locator('.progress-card')).to_contain_text('20 XP')
                shot('mobile-profile')
                page.set_viewport_size({'width':320,'height':844})
                shot('mobile-320-profile')
                page.set_viewport_size({'width':1440,'height':960})
                page.locator('#theme-toggle').click()
                shot('desktop-dark-profile')
                other_page.goto(url+'/#profile')
                expect(other_page.locator('.progress-card')).to_contain_text('3 XP')
                page.locator('#theme-toggle').click()
                page.set_viewport_size({'width':390,'height':844})
                page.locator('[data-action="withdraw"]').click()
                expect(page.locator('#modal-content')).to_contain_text('not permanently delete')
                page.locator('#withdraw-form button').click()
                assert not context.request.get(url+'/api/my-reports').json()['reports'][0]['withdrawn']
                shot('mobile-withdrawal-confirmation')
                page.locator('#withdraw-confirm').check()
                page.locator('#withdraw-form button').click()
                expect(page.locator('.owner-reports')).to_contain_text('PRIVATE RECORD RETAINED')
                assert progress()==20
                assert context.request.get(url+'/api/reports').json()['reports']==[]
                assert other.request.get(url+'/api/reports').json()['reports']==[]
                assert other.request.get(url+'/api/my-reports').json()['reports']==[]
                assert context.request.get(url+'/api/privacy/export').json()['reports'][0]['withdrawn_at']
                for item in other.request.get(url+'/api/notifications').json()['notifications']:
                    assert 'DEMO: synthetic drain illustration' not in item['message']
                checks.append('confirmed owner UI withdrawal hides public content, retains private record/XP and redacts follower notifications')
                page.goto(url+'/moderate.html')
                page.locator('#token').fill(token)
                page.locator('#login button').click()
                expect(page.locator('#reports')).to_contain_text('Withdrawn by the author')
                assert page.locator('#reports form').count()==0
                checks.append('protected moderator sees retained withdrawn record without status-edit form')
                assert not errors, errors
                assert not overflow, overflow
                checks.append('desktop/mobile feed/profile screenshots; no horizontal overflow or page errors')
                browser.close()
        finally:
            process.terminate()
            process.wait(timeout=10)
            (OUT/'checks.json').write_text(json.dumps({'checks':checks,'page_errors':errors,'overflow':overflow},indent=2),encoding='utf-8')
    print(json.dumps({'checks':checks,'page_errors':errors,'overflow':overflow},indent=2))

if __name__=='__main__':
    run()
