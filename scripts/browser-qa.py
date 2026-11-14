"""Real Chromium integration checks with disposable SQLite and gallery screenshots.

Install playwright and run `python -m playwright install chromium`, then run this
file. No production data is touched. Provider requests remain live, but no external
form, publication, GPS, or messaging action is performed.
"""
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
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'artifacts' / 'browser-qa'


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    url = f'http://127.0.0.1:{port}'
    checks, errors, overflow = [], [], []
    token = secrets.token_urlsafe(32)
    with tempfile.TemporaryDirectory(prefix='greenshift-qa-') as temporary:
        env = dict(os.environ, PORT=str(port), GREENSHIFT_DB=str(Path(temporary)/'qa.sqlite3'), GREENSHIFT_ADMIN_TOKEN=token, GREENSHIFT_ENABLE_ML='0')
        process = subprocess.Popen([sys.executable, 'server.py'], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(60):
                try:
                    urllib.request.urlopen(url + '/api/health', timeout=1).close()
                    break
                except OSError:
                    time.sleep(.25)
            else:
                raise RuntimeError('Disposable QA server did not start')
            with sync_playwright() as pw:
                browser = pw.chromium.launch(slow_mo=120)
                context = browser.new_context(viewport={'width':1440, 'height':960}, accept_downloads=True, record_video_dir=str(Path(temporary)/'video'), record_video_size={'width':1440,'height':960})
                page = context.new_page()
                recording = page.video
                page.on('pageerror', lambda e: errors.append(str(e)))
                def shot(name):
                    page.evaluate('window.scrollTo(0, 0)')
                    page.wait_for_timeout(650)
                    page.screenshot(path=str(OUT / f'{name}.png'), full_page=True)
                    if name.startswith('desktop-'):
                        page.screenshot(path=str(OUT / f'gallery-{name}.png'))
                    size = page.evaluate('({width:innerWidth, content:document.documentElement.scrollWidth})')
                    if size['content'] > size['width'] + 1:
                        overflow.append({'screen':name, **size})
                page.goto(url)
                expect(page.locator('h1')).to_contain_text('greener day')
                shot('desktop-overview')
                page.locator('[data-view="scan"]').click()
                page.locator('#waste-image').set_input_files({'name':'demo-fixture.png','mimeType':'image/png','buffer':__import__('base64').b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a8X8AAAAASUVORK5CYII=')})
                expect(page.locator('#image-preview img')).to_be_visible()
                page.locator('#analyze').click()
                expect(page.locator('#scan-result')).to_contain_text('MODEL NOT CONNECTED')
                checks.append('image upload preview and explicit unavailable recognition fallback (synthetic one-pixel fixture)')
                page.locator('[data-view="home"]').click()
                page.locator('[data-view="scan"]').click()
                page.locator('summary').click()
                page.locator('#manual-material').select_option('plastic')
                page.locator('#contamination').select_option('no')
                page.locator('#manual-guide').click()
                expect(page.locator('#scan-result')).to_contain_text('USER-SELECTED MATERIAL')
                shot('desktop-disposal-guidance')
                page.locator('#contamination').select_option('yes')
                with page.expect_download() as receipt_download:
                    page.locator('#export-decision').click()
                receipt = json.loads(Path(receipt_download.value.path()).read_text())
                assert receipt['material'] == 'plastic'
                assert receipt['identification'] == 'user-selected material'
                assert receipt['contamination_answer'] == 'no', 'Receipt must retain answer used for advice, not a subsequently edited control'
                assert receipt['sources'] and 'not verified' in receipt['local_acceptance']
                checks.append('decision receipt download records material, contamination, sources and uncertainty')
                page.locator('#confirm-disposal').click()
                expect(page.locator('#toast')).to_contain_text('recorded')
                page.locator('[data-view="activity"]').click()
                expect(page.locator('.timeline')).to_contain_text('Disposal action')
                with page.expect_download() as download:
                    page.locator('#export-activity').click()
                exported = json.loads(Path(download.value.path()).read_text())
                assert exported['summary']['disposals'] == 1
                checks.append('manual guidance, disposal confirmation, persisted activity and JSON download')
                isolated = browser.new_context()
                isolated_page = isolated.new_page()
                isolated_page.goto(url + '/#activity')
                expect(isolated_page.locator('#main')).to_contain_text('Your next action starts the story.')
                isolated.close()
                checks.append('separate browser context has isolated private activity')
                page.locator('[data-view="community"]').click()
                page.locator('[data-action="report"]').first.click()
                page.locator('#report-title').fill('DEMO: blocked drain observation')
                page.locator('#report-description').fill('Fictional browser-test report, not an actual environmental incident.')
                page.locator('#report-type').select_option(label='Blocked drains')
                page.locator('#report-lat').fill('0')
                page.locator('#report-lon').fill('0')
                page.locator('#report-form button[type="submit"]').click()
                expect(page.locator('.report-card')).to_contain_text('DEMO: blocked drain')
                initially_following = 'Following' in page.locator('[data-action="follow"]').inner_text()
                page.locator('[data-action="follow"]').click()
                expect(page.locator('[data-action="follow"]')).to_contain_text('Follow' if initially_following else 'Following')
                if initially_following:
                    page.locator('[data-action="follow"]').click()
                    expect(page.locator('[data-action="follow"]')).to_contain_text('Following')
                page.locator('[data-action="vote"]').click()
                expect(page.locator('[data-action="vote"]')).to_have_attribute('aria-pressed','true')
                page.locator('[data-action="evidence"]').click()
                page.locator('#evidence-description').fill('DEMO supporting observation, no real-world evidence claimed.')
                page.locator('#evidence-form button').click()
                expect(page.locator('.report-details summary')).to_contain_text('1 additions')
                page.locator('.report-details summary').click()
                shot('desktop-community-evidence')
                page.reload()
                expect(page.locator('.report-card')).to_contain_text('DEMO supporting observation')
                checks.append('report creation, evidence, support, following and reload persistence')
                page.locator('[data-view="water"]').click()
                page.locator('[data-water-tab="alerts"]').click()
                expect(page.locator('#water-panel')).to_contain_text('National feed preview')
                expect(page.locator('#water-panel')).not_to_contain_text('Loading the official national feed', timeout=60000)
                shot('desktop-official-alerts')
                checks.append('official national alert preview renders live response or explicit failure without an all-clear')
                page.locator('[data-water-tab="scenario"]').click()
                page.locator('[data-preset="stress"]').click()
                expect(page.locator('#scenario-result')).to_contain_text('127500')
                shot('desktop-water-scenario')
                page.locator('[data-water-tab="audit"]').click()
                expect(page.locator('#water-panel')).to_contain_text('Evidence ledger', ignore_case=True)
                page.locator('#water-export').click()
                with page.expect_download() as download:
                    page.locator('#download-water-brief').click()
                assert 'not an official warning' in Path(download.value.path()).read_text(encoding='utf-8').lower()
                page.locator('#modal-close').click()
                checks.append('scenario preset, methods tab and downloadable research brief')
                page.goto(url + '/moderate.html')
                page.locator('#token').fill(token)
                page.locator('#login button').click()
                expect(page.locator('#desk')).to_be_visible()
                page.locator('#reports select').select_option('under-review')
                page.locator('#reports textarea').fill('DEMO review only: checked the fictional report and its example observation.')
                page.locator('#reports button').click()
                expect(page.locator('#audit')).to_contain_text('reported → under-review')
                shot('desktop-review-desk')
                page.locator('#lock').click()
                expect(page.locator('#desk')).to_be_hidden()
                checks.append('moderator login, reasoned status change, audit history and lock')
                page.goto(url + '/#community')
                expect(page.locator('.report-card')).to_contain_text('under-review')
                page.locator('#notifications-button').click()
                expect(page.locator('#modal-content')).to_contain_text('under-review')
                page.locator('#modal-close').click()
                checks.append('public status update and follower in-app notification')
                before_private = context.request.get(url+'/api/privacy/export').json()
                cookie_before = next(c['value'] for c in context.cookies() if c['name']=='greenshift_session')
                page.locator('.avatar').click()
                page.locator('#profile-privacy').click()
                expect(page.locator('#privacy-clear')).to_be_disabled()
                with page.expect_download() as private_download:
                    page.locator('#privacy-export').click()
                private_export=json.loads(Path(private_download.value.path()).read_text(encoding='utf-8'))
                assert private_export['reports'] and private_export['activity']
                assert cookie_before not in json.dumps(private_export)
                page.locator('#privacy-confirm').check()
                page.locator('#privacy-clear').click()
                expect(page.locator('#privacy-result')).to_contain_text('cleared')
                after_private=context.request.get(url+'/api/privacy/export').json()
                assert after_private['activity']==[] and after_private['notifications']==[]
                assert after_private['reports']==before_private['reports']
                assert after_private['evidence']==before_private['evidence']
                assert next(c['value'] for c in context.cookies() if c['name']=='greenshift_session')==cookie_before
                shot('desktop-browser-privacy')
                page.locator('#modal-close').click()
                checks.append('private-data export and explicitly confirmed clearing preserve public contributions and cookie ownership')
                page.goto(url)
                page.locator('#theme-toggle').click()
                shot('desktop-dark-overview')
                page.locator('#theme-toggle').click()
                for width in (390, 320):
                    page.set_viewport_size({'width':width, 'height':844})
                    for view in ('home', 'scan', 'community', 'activity', 'water'):
                        page.goto(url + '/#' + view)
                        expect(page.locator('h1')).to_be_visible()
                        if view == 'scan':
                            page.locator('summary').click()
                            page.locator('#manual-guide').click()
                            expect(page.locator('#scan-result')).to_contain_text('USER-SELECTED MATERIAL')
                        if view == 'water':
                            page.locator('[data-water-tab="scenario"]').click()
                        shot(f'mobile-{width}-{view}')
                    page.locator('.avatar').click()
                    page.locator('#profile-privacy').click()
                    expect(page.locator('#privacy-export')).to_be_visible()
                    expect(page.locator('#privacy-clear')).to_be_disabled()
                    shot(f'mobile-{width}-privacy')
                    page.locator('#modal-close').click()
                checks.append('390px and 320px mobile navigation/screens, manual guidance and scenario')
                context.close()
                recording.save_as(str(ROOT/'artifacts'/'greenshift-walkthrough.webm'))
                browser.close()
            result = {'checks':checks,'page_errors':errors,'horizontal_overflow':overflow,'limitations':['Disposable database; reports explicitly fictional','ML intentionally disabled; no recognition accuracy tested','No GPS or provider values fabricated','Chromium desktop and responsive emulation; not physical-device/browser coverage']}
            (OUT/'results.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
            print(json.dumps(result, indent=2))
            assert not errors, errors
            assert not overflow, overflow
        finally:
            process.terminate()
            process.wait(timeout=10)


if __name__ == '__main__':
    run()


