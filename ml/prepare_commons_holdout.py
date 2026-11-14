"""Metadata-only Commons holdout discovery. Never runs training or inference.

Candidate labels are search hints, NOT ground truth. A manual visual audit and
freeze must precede any evaluation. Keeps every API response and rejection.
"""
import hashlib
import html
import json
from pathlib import Path
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ROOT = Path('data/commons-holdout-v1')
QUERIES = {
    'paper': '"paper bag" 2025 OR 2026',
    'cardboard': '"cardboard box" 2025 OR 2026',
    'glass': '"glass bottle" 2025 OR 2026',
    'metal': '"aluminium can" 2025 OR 2026',
    'plastic': '"plastic bottle" 2025 OR 2026',
}
API = 'https://commons.wikimedia.org/w/api.php'


def fetch(params, path):
    url = API + '?' + urllib.parse.urlencode({'action': 'query', 'format': 'json', **params})
    req = urllib.request.Request(url, headers={'User-Agent': 'greenSHIFT-licensed-photo-audit/1.0'})
    with urllib.request.urlopen(req, timeout=30) as response:
        raw = response.read(2 * 1024 * 1024 + 1)
    if len(raw) > 2 * 1024 * 1024:
        raise ValueError('Metadata response over bound')
    path.write_bytes(raw)
    return json.loads(raw), url, hashlib.sha256(raw).hexdigest()


def plain(value):
    return html.unescape(re.sub('<[^>]+>', '', value)).strip()


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    if (ROOT / 'candidate-manifest.json').exists():
        raise SystemExit('Existing discovery/audit preserved; use a new versioned directory for another round.')
    seed = {'created_utc': datetime.now(timezone.utc).isoformat(), 'queries': QUERIES,
            'search_limit_per_class': 20, 'search_order': 'relevance',
            'max_final_per_class': 5, 'max_download_bytes': 30 * 1024 * 1024,
            'status': 'metadata discovery only; labels unverified; no inference',
            'rules': ['capture date asserted 2025/2026', 'explicit CC BY/SA or CC0 URL',
                      'author and source required', 'one source photo globally',
                      'prefer distinct authors; manual visual audit required before freeze']}
    (ROOT / 'seed.json').write_text(json.dumps(seed, indent=2), encoding='utf-8')
    candidates, seen = [], set()
    for label, query in QUERIES.items():
        search, search_url, search_hash = fetch({'list': 'search', 'srsearch': query,
            'srnamespace': 6, 'srlimit': 20}, ROOT / f'{label}-search.json')
        titles = [x['title'] for x in search.get('query', {}).get('search', [])]
        if not titles:
            continue
        details, details_url, details_hash = fetch({'prop': 'imageinfo',
            'iiprop': 'url|extmetadata|sha1|mime|size', 'iiurlwidth': 640,
            'titles': '|'.join(titles)}, ROOT / f'{label}-metadata.json')
        pages = {x['title']: x for x in details.get('query', {}).get('pages', {}).values()}
        for rank, title in enumerate(titles, 1):
            page = pages[title]
            info = page.get('imageinfo', [{}])[0]
            meta = info.get('extmetadata', {})
            val = lambda key: plain(str(meta.get(key, {}).get('value', '')))
            rights, date, author = val('LicenseUrl'), val('DateTimeOriginal'), val('Artist')
            reasons = []
            if not re.match(r'^https?://creativecommons\.org/(licenses/by(?:-sa)?/[\d.]+/?|publicdomain/zero/1\.0/?)$', rights):
                reasons.append('license not explicit allowed CC BY/SA/CC0 URL')
            if not re.match(r'^202[56]-\d\d-\d\d(?:[ T]|$)', date):
                reasons.append('no precise asserted 2025/2026 capture date')
            if not author: reasons.append('missing author')
            if info.get('mime') != 'image/jpeg': reasons.append('not JPEG photo candidate')
            if page['pageid'] in seen: reasons.append('source already encountered in earlier query')
            seen.add(page['pageid'])
            candidates.append({'hint_class': label, 'rank': rank, 'title': title,
                'pageid': page['pageid'], 'source_url': info.get('descriptionurl'),
                'author': author, 'license_url': rights, 'license_name': val('LicenseShortName'),
                'asserted_capture_date': date, 'date_evidence': meta.get('DateTimeOriginal'),
                'credit': val('Credit'), 'description': val('ImageDescription'),
                'categories': val('Categories'), 'original_sha1': info.get('sha1'),
                'thumbnail_url': info.get('thumburl'), 'search_url': search_url,
                'search_sha256': search_hash, 'metadata_url': details_url,
                'metadata_sha256': details_hash, 'exclusion_reasons': reasons,
                'visual_audit': 'pending', 'ground_truth': None})
    manifest = {'seed': seed, 'candidates': candidates, 'final_holdout': [],
                'status': 'NOT FROZEN; metadata-qualified candidates need visual audit; no images downloaded'}
    (ROOT / 'candidate-manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    for label in QUERIES:
        rows = [x for x in candidates if x['hint_class'] == label]
        print(label, len(rows), 'discovered;', sum(not x['exclusion_reasons'] for x in rows), 'metadata-qualified')


if __name__ == '__main__':
    main()
