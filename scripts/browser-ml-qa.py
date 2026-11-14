"""Real desktop/mobile Chromium journey using our frozen trained checkpoint.

Uses a disposable DB and one attributed, licensed external stress image. No model
selection or accuracy claim is made. Run only after the validation winner and
final holdout choices are frozen. Browser dependencies belong to this script's
Python; the ML server runs in the optional .venv-ml environment separately.
"""
import argparse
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

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="models/greenshift-selected")
    parser.add_argument("--manifest", default="data/taco-benchmark/manifest.json")
    parser.add_argument("--runtime", default=str(ROOT / ".venv-ml" / "Scripts" / "python.exe"))
    parser.add_argument("--output", default="artifacts/browser-ml-qa")
    parser.add_argument("--frozen-selection", help="Optional selection record; verify checkpoint hash against frozen winner")
    args = parser.parse_args()
    model = (ROOT / args.model).resolve()
    config = json.loads((model / "config.json").read_text())
    if config.get("architecture") not in {"resnet18", "efficientnet_b0"}:
        raise ValueError("This check requires our trained bundle, not an upstream waste checkpoint")
    checkpoint_sha = hashlib.sha256((model / "best_model.pt").read_bytes()).hexdigest()
    if args.frozen_selection:
        frozen = json.loads(Path(args.frozen_selection).read_text())
        if frozen["checkpointSha256"] != checkpoint_sha:
            raise ValueError("Checkpoint differs from frozen selection")
    manifest_path = (ROOT / args.manifest).resolve()
    manifest = json.loads(manifest_path.read_text())
    # Fixed by annotation before seeing any prediction: first plastic crop.
    example = next(r for r in manifest["records"] if r["label"] == "plastic")
    photo = manifest_path.parent / example["path"]
    if hashlib.sha256(photo.read_bytes()).hexdigest() != example["sha256"]:
        raise ValueError("Stress image changed from frozen benchmark")
    output = (ROOT / args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    if (output / "results.json").exists():
        raise ValueError("Preserve existing evidence; choose another output directory")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0)); port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    errors, records, overflow = [], [], []
    with tempfile.TemporaryDirectory(prefix="greenshift-ml-qa-") as temporary:
        env = dict(os.environ, PORT=str(port), GREENSHIFT_DB=str(Path(temporary)/"qa.sqlite3"), GREENSHIFT_ENABLE_ML="1", GREENSHIFT_MODEL_PATH=str(model), GREENSHIFT_CPU_THREADS="2")
        server_log = (output / "server.log").open("w")
        process = subprocess.Popen([args.runtime, "server.py"], cwd=ROOT, env=env, stdout=server_log, stderr=server_log)
        try:
            for _ in range(60):
                try:
                    urllib.request.urlopen(url+"/api/health", timeout=1).close(); break
                except OSError:
                    time.sleep(.25)
            else:
                raise RuntimeError("ML QA server did not start; inspect server.log")
            with sync_playwright() as pw:
                browser = pw.chromium.launch()
                for name, viewport in [("desktop", {"width":1440,"height":960}), ("mobile", {"width":390,"height":844})]:
                    context = browser.new_context(viewport=viewport, accept_downloads=True)
                    page = context.new_page()
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.goto(url+"/#scan")
                    page.locator("#waste-image").set_input_files(str(photo))
                    expect(page.locator("#image-preview img")).to_be_visible()
                    page.locator("#contamination").select_option("unsure")
                    started = time.perf_counter()
                    with page.expect_response(lambda response: response.url.endswith("/api/classify") and response.request.method == "POST", timeout=120000) as pending:
                        page.locator("#analyze").click()
                    response = pending.value
                    result = response.json()
                    assert response.ok and result.get("available") is True, result
                    assert result["model"] == f"greenshift/{config['architecture']}-transfer", result
                    assert result["needsClarification"] is True
                    expect(page.locator("#scan-result")).to_contain_text("CHECK BEFORE DISPOSAL")
                    expect(page.locator("#scan-result h2")).to_contain_text(result["material"])
                    expect(page.locator("#scan-result")).not_to_contain_text("MODEL NOT CONNECTED")
                    page.evaluate("document.activeElement?.blur(); window.scrollTo(0,0)")
                    page.wait_for_timeout(400)
                    page.screenshot(path=str(output/f"{name}-trained-inference.png"), full_page=True)
                    expect(page.locator("#confirm-disposal")).to_be_disabled()
                    page.locator("#verify-material").check()
                    expect(page.locator("#confirm-disposal")).to_be_enabled()
                    page.locator("#verify-material").uncheck()
                    expect(page.locator("#confirm-disposal")).to_be_disabled()
                    page.locator("#scan-result").screenshot(path=str(output/f"{name}-trained-result.png"))
                    if page.evaluate("document.documentElement.scrollWidth > innerWidth+1"):
                        overflow.append(name)
                    with page.expect_download() as downloaded:
                        page.locator("#export-decision").click()
                    receipt = json.loads(Path(downloaded.value.path()).read_text())
                    assert receipt["material"] == result["material"]
                    assert receipt["model"] == result["model"]
                    assert receipt["contamination_answer"] == "unsure"
                    assert receipt["clarification_required"] is True
                    assert receipt["sources"]
                    (output/f"{name}-decision-receipt.json").write_text(json.dumps(receipt, indent=2))
                    # Explicit manual confirmation/correction before a simulated
                    # disposal action; source annotation is used as the choice.
                    page.locator('#correct-material').click()
                    expect(page.locator('#manual-material-options')).to_have_attribute('open','')
                    page.locator('#manual-material').select_option(example['label'])
                    page.locator('#manual-guide').click()
                    expect(page.locator('#scan-result')).to_contain_text('USER-SELECTED MATERIAL')
                    expect(page.locator('#scan-result h2')).to_contain_text(example['label'])
                    with page.expect_download() as corrected_download:
                        page.locator('#export-decision').click()
                    corrected_receipt = json.loads(Path(corrected_download.value.path()).read_text())
                    assert corrected_receipt['material'] == example['label']
                    assert corrected_receipt['model'] is None
                    (output/f'{name}-manual-confirmation-receipt.json').write_text(json.dumps(corrected_receipt, indent=2))
                    page.evaluate("document.activeElement?.blur(); window.scrollTo(0,0)")
                    page.wait_for_timeout(300)
                    page.screenshot(path=str(output/f'{name}-manual-correction.png'), full_page=True)
                    page.locator("#confirm-disposal").click()
                    expect(page.locator("#toast")).to_contain_text("recorded")
                    page.locator('[data-view="activity"]').click()
                    expect(page.locator(".timeline")).to_contain_text("Disposal action")
                    activity = context.request.get(url+"/api/activity").json()
                    assert activity["summary"]["scans"] == 1
                    assert activity["summary"]["disposals"] == 1
                    page.evaluate("document.activeElement?.blur(); window.scrollTo(0,0)")
                    page.wait_for_timeout(300)
                    page.screenshot(path=str(output/f"{name}-trained-activity.png"), full_page=True)
                    records.append({"viewport": name, "inference": result, "activity": activity, "journeySeconds": time.perf_counter()-started})
                    context.close()
                browser.close()
            summary = {"checkpointSha256":checkpoint_sha,"architecture":config["architecture"],"sourceExample":example,"checks":["actual licensed photo upload and preview","real trained-model classify API response","experimental result and clarification visible","downloaded model-specific sourced decision receipt","self-reported disposal and session activity persistence","desktop/mobile viewports"],"results":records,"pageErrors":errors,"horizontalOverflow":overflow,"limitations":"Functional integration check using one fixed external example on two viewports, not recognition accuracy, a pilot, or measured environmental benefit."}
            (output/"results.json").write_text(json.dumps(summary, indent=2))
            (output/"photo-attribution.json").write_text(json.dumps(example, indent=2))
            assert not errors, errors
            assert not overflow, overflow
            print(json.dumps({"ok":True,"architecture":config["architecture"],"viewports":len(records),"output":str(output)}))
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill(); process.wait()
            server_log.close()


if __name__ == "__main__":
    main()
