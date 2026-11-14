# Sources, tools, and reuse

The application implementation was generated with AI coding assistance during this project. No competitor source code has been copied into the app. Research inspirations and their verified award distinctions are listed in `research.md`.

| Resource | Role | Attribution / limits |
|---|---|---|
| Python standard library / SQLite | Local server and persistence | Runtime components; see their respective license terms |
| Open-Meteo | Weather / air / modeled river adapters | https://open-meteo.com/ ; review API terms at https://open-meteo.com/en/terms before hosting |
| Copernicus Atmosphere Monitoring Service | Underlying atmospheric modeling via Open-Meteo | https://atmosphere.copernicus.eu/ ; preserve provider attribution and modeled-data labels |
| GloFAS / Copernicus Emergency Management Service | Underlying river-discharge modeling via Open-Meteo | https://global-flood.emergency.copernicus.eu/ ; not local inundation predictions |
| OpenStreetMap contributors / Overpass | Recycling points and mapped activities | ODbL; https://www.openstreetmap.org/copyright |
| Sentinel-2 / Copernicus via Element 84 Earth Search | Satellite catalogue discovery | https://earth-search.aws.element84.com/v1 ; https://element84.com/earth-search/ ; preserve original scene metadata/asset terms |
| NDMA Sachet / IMD | National RSS/CAP preview / external official link | https://sachet.ndma.gov.in/ and https://mausam.imd.gov.in/ ; no affiliation; national eight-item Sachet preview is not location matched or exhaustive |
| India Ministry of Environment / CPCB | Broad sorting guidance | Exact official links in `waste_model.py`; local acceptance requires confirmation |
| prithivMLmods/Trash-Net | Optional pretrained classifier candidate | https://huggingface.co/prithivMLmods/Trash-Net ; model card declares Apache-2.0; weights not bundled; no local accuracy established |
| TrashNet | Dataset research reference | https://github.com/garythung/trashnet ; model/data terms and image provenance require separate review before reuse |

Private user images, server credentials and runtime user databases are excluded from shared artifacts. The actual trained checkpoints initialize from generic ImageNet weights and retain their upstream terms; source/model records specify hashes and dependencies. UI leaf/orbit illustrations are original CSS shapes; no web fonts are bundled. The licensed TACO crop visible in model screenshots/video is attributed below, separately from original application code.

This file records sources and does not grant rights over upstream data or replace checking current terms. See `docs/live-providers.md` for dated successful calls and current provider failures; an adapter alone is not proof of connectivity.

## Design and workflow inspiration

Live interfaces of JanaVaani, JalDrishti and AirSource X were inspected; organizer ranks and precise URLs are in `design-research.md`. JalDrishti reference: https://github.com/nikhilkunte645-maker/jaldrishti-flood-drought-warning . No source code, trained weights, artwork, screenshots or reported accuracy from these projects is bundled or reused.

The original application code is offered under the project MIT `LICENSE`. Upstream images, datasets, model weights, official alerts and provider data retain their own terms; the project license does not relicense them. Browser screenshots and walkthrough use fictional report content in disposable storage, and do not display real resident evidence.

## Photo visible in trained-model screenshots and final demo

“000087.JPG” by **pedro proenza**, [original Flickr page](https://www.flickr.com/photos/161647545@N08/33978817518), [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/). Retrieved through TACO pinned source annotations (image 953, annotation 2874, category Plastic film). Derivative: TACO object bounding-box crop with 10% padding, RGB JPEG conversion; source resized by Flickr. Crop SHA-256: `7375be74048d28df9d19a774b3d7810f5d4addc9828c9db699adb548f714ae8c`. The author does not endorse greenSHIFT or the prediction.

The current v3 media are `artifacts/greenshift-demo.webm` and `artifacts/final-demo-v3`. The model suggests plastic for this annotated plastic crop, followed by explicit verification. One example is not a benchmark or user pilot. Include `artifacts/final-demo-v3/MEDIA-CREDITS.md` with shared media. Full original-photo metadata and derivative hash remain in `data/taco-benchmark/manifest.json`.

Historical v1 media in `artifacts/browser-ml-confirmed` and `artifacts/final-demo/model-failure.png` show a wrong-paper prediction and manual correction. These preserved records do not describe the current checkpoint.

V3's 149 new TACO photographs have individual CC BY attribution in `artifacts/benchmark-v3/manifest-attribution.json`; split/provenance records are in `data/taco-development-v3`. V3 initializes from v1, never RealWaste-adapted weights. V2 remains restricted research because upstream creator/UCI license declarations conflict; exclude those weights from an ordinary submission package pending rights review. Historical scores belong to their documented checkpoints and cohorts.


## Bower whole-phone-photo evaluation

[Bower / Sugi Group AB dataset](https://huggingface.co/datasets/BowerApp/bower-waste-annotations) at pinned revision d76ea26fd69100d6ceac985721e4e1aba2ebc4cd supplies the new100-photo evaluation, not training. The creator card explicitly states MIT for the dataset work. Its exact card and attribution are retained under `artifacts/phone-benchmark-provenance`. Individual photographer releases were not independently verified; no source photos are included in the ordinary bundle. See `docs/phone-evaluation.md` for provenance, exclusions and material limits. The original synthetic drain illustration used in community QA/demo is locally generated and clearly labelled; it is not a real incident photograph.
