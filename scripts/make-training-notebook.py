"""Create a self-contained Colab training notebook from reviewed project code."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent
files = {name: (root / "ml" / name).read_text(encoding="utf-8") for name in ("data.py", "evaluate.py", "prepare_trashnet.py", "train_transfer.py")}
def cell(kind, text):
    result = {"cell_type": kind, "metadata": {}, "source": text.splitlines(keepends=True)}
    if kind == "code":
        result.update({"execution_count": None, "outputs": []})
    return result
cells = [
    cell("markdown", "# greenSHIFT GPU training\n\nThis notebook is prepared, not executed. Select a GPU runtime, then run the cells. It downloads the commit-pinned original TrashNet archive, trains an ImageNet-initialized ResNet18, selects on validation macro-F1 and evaluates the test set once. Dataset groups are visual heuristics, not verified physical-item groups. Results do not establish real-world disposal accuracy or flood/drought skill. No passwords or Drive access are required.\n"),
    cell("code", "import importlib.util, subprocess, sys\npackages = {'torch':'torch', 'torchvision':'torchvision', 'numpy':'numpy', 'PIL':'Pillow'}\nmissing = [package for module, package in packages.items() if importlib.util.find_spec(module) is None]\nif missing: subprocess.check_call([sys.executable, '-m', 'pip', 'install', *missing])\nimport torch\nassert torch.cuda.is_available(), 'Select a GPU runtime before training. No CPU fallback.'\nprint(torch.cuda.get_device_name(0))\n"),
    cell("code", "from pathlib import Path\nimport os\nworkspace = Path('/content/greenshift')\nworkspace.mkdir(parents=True, exist_ok=True)\nos.chdir(workspace)\nml = workspace / 'ml'\nml.mkdir(exist_ok=True)\nsource_files = " + repr(files) + "\nfor name, source in source_files.items():\n    (ml / name).write_text(source, encoding='utf-8')\nos.environ['OMP_NUM_THREADS']='2'\nos.environ['MKL_NUM_THREADS']='2'\n"),
    cell("code", "subprocess.check_call([sys.executable, 'ml/prepare_trashnet.py', '--output', 'data/trashnet', '--seed', '42'])\n"),
    cell("code", "subprocess.check_call([sys.executable, 'ml/train_transfer.py', 'data/trashnet/manifest.csv', '--output', 'models/resnet18-transfer', '--device', 'cuda', '--epochs', '15', '--head-epochs', '2', '--patience', '4', '--seed', '42'])\n"),
    cell("code", "import json, zipfile\nmodel_dir = Path('models/resnet18-transfer')\nassert (model_dir / 'metrics.json').is_file(), 'No completed measured run exists.'\nprint((model_dir / 'metrics.json').read_text())\n(model_dir / 'dependencies.txt').write_text(subprocess.check_output([sys.executable, '-m', 'pip', 'freeze'], text=True))\narchive = Path('greenshift-trained-model.zip')\nwith zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as out:\n    for file in model_dir.iterdir():\n        if file.is_file(): out.write(file, 'resnet18-transfer/' + file.name)\nfrom google.colab import files\nfiles.download(str(archive))\n"),
    cell("markdown", "## Use the measured checkpoint\n\nReview metrics and provenance before claiming success. Extract the downloaded `resnet18-transfer` folder under the app's `models` directory. Install compatible PyTorch/Torchvision on the inference host, set `GREENSHIFT_MODEL_PATH` to `models/resnet18-transfer` and `GREENSHIFT_ENABLE_ML=1`, then run the application. Preserve the fixed test set; do not repeatedly tune against its scores. Local use must respect RAM headroom.\n"),
]
notebook = {"nbformat": 4, "nbformat_minor": 5, "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"}, "accelerator": "GPU"}, "cells": cells}
path = root / "ml" / "greenshift-training.ipynb"
path.write_text(json.dumps(notebook, indent=2, ensure_ascii=False), encoding="utf-8")
print("Created ml/greenshift-training.ipynb (unexecuted)")
