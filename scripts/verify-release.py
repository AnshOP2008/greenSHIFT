"""Run the actual packaged source/selected weights in isolated temporary storage."""
import argparse
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time
import urllib.request
import zipfile

ROOT=Path(__file__).resolve().parents[1]


def unpack(archive, destination, predicate=lambda name:True):
    with zipfile.ZipFile(archive) as bundle:
        if bundle.testzip():
            raise ValueError('Archive integrity failed')
        for info in bundle.infolist():
            if info.is_dir() or not predicate(info.filename):
                continue
            target=(destination/info.filename).resolve()
            if not target.is_relative_to(destination.resolve()) or (info.external_attr>>16)&0o170000==0o120000:
                raise ValueError('Unsafe release archive member')
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(bundle.read(info))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle',default='artifacts/greenshift-submission-bundle.zip')
    parser.add_argument('--python',default=str(ROOT/'.venv-ml/Scripts/python.exe'))
    args=parser.parse_args()
    bundle=Path(args.bundle).resolve();checks=[]
    with tempfile.TemporaryDirectory(prefix='greenshift-release-') as directory:
        base=Path(directory)
        unpack(bundle,base,lambda name:name=='greenshift/artifacts/greenshift-source.zip' or name.startswith('greenshift/models/greenshift-selected/'))
        source=base/'greenshift/artifacts/greenshift-source.zip'
        unpack(source,base)
        project=base/'greenshift'
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        url=f'http://127.0.0.1:{port}'
        env=dict(os.environ,PORT=str(port),GREENSHIFT_DB=str(project/'data/qa.sqlite3'),GREENSHIFT_ENABLE_ML='1',
                 GREENSHIFT_MODEL_PATH=str(project/'models/greenshift-selected'),CUDA_VISIBLE_DEVICES='-1',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2')
        process=subprocess.Popen([str(Path(args.python).resolve()),'server.py'],cwd=project,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        cookies=urllib.request.HTTPCookieProcessor()
        client=urllib.request.build_opener(cookies)
        def call(path,body=None):
            payload=json.dumps(body).encode() if body is not None else None
            request=urllib.request.Request(url+path,data=payload,headers={'Content-Type':'application/json'})
            with client.open(request,timeout=60) as response:
                return json.load(response)
        try:
            for _ in range(80):
                try:
                    assert call('/api/health')['ok'];break
                except OSError:time.sleep(.25)
            else:raise RuntimeError('Packaged server did not start')
            with client.open(url,timeout=10) as response:
                assert b'greenSHIFT' in response.read()
            checks.append('extracted source serves UI and health on loopback')
            status=call('/api/model-status')
            assert status['enabled'] and status['evaluations']
            expected=json.loads((project/'models/greenshift-selected/evaluation.json').read_text())
            assert status['evaluations'][0]['n']==expected['test']['n']
            checks.append('packaged selected checkpoint matches its evaluation record')
            assert call('/api/guidance',{'material':'battery'})['material']=='battery'
            checks.append('packaged manual special-care guidance works')
            metadata=json.loads((ROOT/'data/taco-benchmark/manifest.json').read_text())
            example=next(row for row in metadata['records'] if row['label']=='plastic')
            image=(ROOT/'data/taco-benchmark'/example['path']).read_bytes()
            assert hashlib.sha256(image).hexdigest()==example['sha256']
            result=call('/api/classify',{'image':'data:image/jpeg;base64,'+base64.b64encode(image).decode()})
            assert result['available'] and result['needsClarification']
            # The browser, not the classify endpoint, records successful scans.
            assert call('/api/activity',{'type':'scan','title':'DEMO release inference','details':'Actual attributed image inference in disposable release verification; no environmental outcome.'})['ok']
            checks.append('actual packaged weights perform inference on an attributed photo; no accuracy claim')
            report=call('/api/reports',{'title':'DEMO release smoke check','description':'Fictional isolated test record, no real incident.','category':'blocked-drain','lat':0,'lon':0})['report']
            assert report['mine'] and any(row['id']==report['id'] for row in call('/api/reports')['reports'])
            checks.append('packaged reports persist in isolated SQLite and remain browser scoped')
            exported=call('/api/privacy/export')
            assert any(row['id']==report['id'] for row in exported['reports']) and exported['activity']
            assert call('/api/privacy/clear-private',{'confirmation':'CLEAR MY PRIVATE HISTORY'})['ok']
            after=call('/api/privacy/export')
            assert after['activity']==[] and after['notifications']==[]
            assert after['reports']==exported['reports']
            checks.append('packaged privacy export/confirmed clearing preserves owned contributions')
        finally:
            process.terminate()
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:process.kill();process.wait()
    result={'bundleSha256':hashlib.sha256(bundle.read_bytes()).hexdigest(),'checks':checks,
            'limitations':'Existing declared ML dependencies used. No clean dependency installation, public deployment, external-provider availability, pilot or recognition accuracy established.'}
    output=ROOT/'artifacts/release-verification.json';output.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result))


if __name__=='__main__':main()
