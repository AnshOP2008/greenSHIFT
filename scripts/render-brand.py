"""Render original code-native SVG branding into Devpost-compatible PNGs."""
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
out = root / 'artifacts' / 'gallery'
out.mkdir(parents=True, exist_ok=True)
svg = (root / 'public' / 'icon.svg').read_text(encoding='utf-8')
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={'width':1200,'height':800}, device_scale_factor=1)
    page.set_content('''<style>*{box-sizing:border-box}body{margin:0;background:#164b38;color:#fff;font-family:system-ui,sans-serif;padding:75px}svg{width:120px;height:120px}h1{font-size:84px;letter-spacing:-5px;margin:32px 0 20px}h1 span{font-weight:400}h2{font-size:40px;line-height:1.25;max-width:800px;color:#d4ed95;margin:0}p{font-size:24px;line-height:1.5;max-width:850px;color:#d8e8dc;margin-top:35px}.label{font-size:14px;letter-spacing:3px;text-transform:uppercase;margin-top:45px}</style>'''+svg+'''<h1>green<span>SHIFT</span></h1><h2>Small actions.<br>Shared ground.</h2><p>Sort waste. Surface local problems.<br>Understand environmental change.</p><div class="label">Environmental action · Working prototype</div>''')
    page.screenshot(path=str(out/'greenshift-thumbnail.png'))
    page.set_viewport_size({'width':512,'height':512})
    page.set_content('<style>body{margin:0}svg{display:block;width:512px;height:512px}</style>'+svg)
    page.screenshot(path=str(out/'greenshift-icon.png'), omit_background=True)
    browser.close()
print(out)
