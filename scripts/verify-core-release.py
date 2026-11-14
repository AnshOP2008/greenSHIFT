"""Verify packaged core with Python -S: no third-party site packages or model."""
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile

ROOT=Path(__file__).resolve().parents[1]


def main():
    source=ROOT/'artifacts/greenshift-source.zip'
    with tempfile.TemporaryDirectory(prefix='greenshift-core-') as directory:
        base=Path(directory)
        with zipfile.ZipFile(source) as archive:
            assert archive.testzip() is None
            for item in archive.infolist():
                target=(base/item.filename).resolve()
                if not target.is_relative_to(base.resolve()) or (item.external_attr>>16)&0o170000==0o120000:
                    raise ValueError('Unsafe archive member')
                if not item.is_dir():
                    target.parent.mkdir(parents=True,exist_ok=True)
                    target.write_bytes(archive.read(item))
        project=base/'greenshift'
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        url=f'http://127.0.0.1:{port}'
        env=dict(os.environ,PORT=str(port),GREENSHIFT_DB=str(project/'data/core.sqlite3'),GREENSHIFT_ENABLE_ML='0')
        process=subprocess.Popen([sys.executable,'-S','server.py'],cwd=project,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor())
        def call(path,body=None):
            request=urllib.request.Request(url+path,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json'})
            with client.open(request,timeout=10) as response:return json.load(response)
        try:
            for _ in range(60):
                try:assert call('/api/health')['ok'];break
                except OSError:time.sleep(.1)
            else:raise RuntimeError('Core server failed to start')
            for material in ('battery','mixed','special-care'):
                assert call('/api/guidance',{'material':material})['material']==material
            assert call('/api/reports')['reports']==[]
            call('/api/activity',{'type':'disposal','title':'DEMO core self-report','details':'Disposable integration fixture, no physical disposal.'})
            assert call('/api/progress')['total_points']==5
            assert call('/api/privacy/export')['activity']
            call('/api/privacy/clear-private',{'confirmation':'CLEAR MY PRIVATE HISTORY'})
            assert call('/api/privacy/export')['activity']==[]
            assert call('/api/progress')['total_points']==5
        finally:
            process.terminate();process.wait(timeout=10)
    result={'sourceSha256':hashlib.sha256(source.read_bytes()).hexdigest(),'pythonNoSiteFlag':True,'checks':['extracted core starts without third-party site packages','manual battery/mixed/special-care guidance','empty community','persisted self-report and recognition','privacy export/clear retains recognition'], 'limitations':'No clean ML dependency installation, browser rendering, provider connectivity or production deployment established.'}
    (ROOT/'artifacts/core-release-verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result))


if __name__=='__main__':main()
