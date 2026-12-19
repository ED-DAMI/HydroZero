# HydroZero engineering stabilization

Audit snapshot: 19 December 2026. This is a verified status report, not a claim that every
possible issue has been eliminated. No model was retrained, no split was regenerated, and no
official test prediction was recomputed during this audit.

## Current status

- Recommended runtime: Python 3.11. `.python-version` selects 3.11; `pyproject.toml` and
  `uv.lock` declare `>=3.10`, but Python 3.10 was not exercised in this audit.
- A complete locked installation succeeded in a new isolated `.venv-clean` using uv-managed
  CPython 3.11.9. This environment does not inherit system packages. The legacy `.venv`
  directory remains on disk, but its current fallback usability is not verified (see below).
- `uv pip check --python .venv-clean\Scripts\python.exe` checked 181 installed packages
  and reported no dependency conflicts. The resolved runtime includes Streamlit 1.68.0,
  Pillow 13.0.0, CPU PyTorch 2.15.0, torchvision 0.29.2, and OpenCV headless 5.1.0.95.
- The legacy `.venv` configuration says Python 3.11.9, inherits system packages, and points
  to a Windows Store execution-alias base path. During a split verification command, `uv run`
  selected this environment because `UV_PROJECT_ENVIRONMENT` had not been set; it attempted a
  sync and stopped with `Access is denied` while removing
  `.venv\Lib\site-packages\google\_upb\_message.pyd`. A direct interpreter check then failed
  because the Windows Store `python.exe` target could not be launched. The folder was not
  deleted, but its package state after that failed sync cannot be confirmed. Treat it as an
  archived fallback, not a verified runnable environment; use `.venv-clean`.
- Current imports report PyTorch 2.15.0+cpu and torchvision 0.29.2+cpu; CUDA is unavailable
  (`torch.cuda.is_available()` is false and `nvidia-smi` is not installed).
- The complete regression suite passed in the isolated environment: 196 passed in 217.64
  seconds. The old environment also previously passed 196 tests in 54.03 seconds; its runtime
  and dependency isolation problems remain, so it is not the recommended setup.
- A fresh process loaded the frozen CNN checkpoint and read validation image `train889.jpg`
  as `00029`. The CLI process took 36.27 seconds wall time, including Python startup and
  checkpoint loading; this is not an inference-only latency measurement.
- Headless Chrome verification used an isolated Streamlit server on port 8502; port 8501 was
  left untouched. Browser checks covered the Overview at widths 320, 375, 390, 430, 768,
  900 and 1440 px, four lab routes, English/French page labels, actual validation-only model
  operations, per-tab history isolation, the mobile menu, keyboard activation of model details,
  and reduced motion. Browser page-error listeners reported no JavaScript errors in these runs.
- Whole-project Ruff reports 122 findings: 101 in notebooks, 20 in `src/`, one in
  `tests/test_metrics.py`, and none in `app/` or the new frontend modules. Focused Ruff passes
  on the application and new frontend tests. `git diff --check`, `uv lock --check`, and Python
  syntax compilation of `app`, `src`, and `tests` passed.
- A headless Chrome session loaded the complete Overview from `.venv-clean` using
  `uv run --python 3.11 python -m streamlit run ...`; it reported no page errors and rendered
  navigation, recorded metrics, five real validation digits, evolution chart, integrity card,
  and laboratory links. Calling the `streamlit` console script directly served only the shell
  and failed with `ModuleNotFoundError: src`; the documented launch commands now use the
  module entry point, which retains the project root on `sys.path`.
- With that same clean-environment server, headless Chrome exercised Smart Scan on the real
  validation image `train889.jpg`: the frozen CNN returned `00029` against target `00029`.
  The browser then recorded a passport, preserved it in that tab's Reading History, exported
  a passport HTML report and a CSV history row, and corrected the final digit to `8` while
  preserving the original AI proposal separately. The page reported no JavaScript errors.
  These are operation results from the local UI, not stored benchmark artifacts.
- All four laboratory routes loaded in the clean-environment browser without JavaScript page
  errors. The underlying verified operations remain those listed in Runtime, robustness, and
  security notes: real digit-head distributions/feature maps/Grad-CAM, same-input local CNN
  comparisons, a real transformed-image inference sweep, and a tagged half-digit validation
  example. No unavailable model was substituted.
- The frozen checkpoint produced `00029` for validation image `train889.jpg` both normally
  and with `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`. The checkpoint SHA-256 matched
  the recorded digest.

## Stabilization changes

The following shared setup changes were approved and applied:

- `.python-version`: changed from 3.14.5 to 3.11, matching the installed interpreter,
  project README recommendation, and locally exercised runtime.
- `uv.toml`: sets a project-local `.uv-cache`, avoiding the unwritable user cache observed
  under the sandbox.
- `.gitignore`: excludes `.uv-cache/`, `.uv-python/`, and alternate `.venv-*` directories so
  isolated setup work does not add generated files to Git.
- `pyproject.toml` and `uv.lock`: after approval, replaced the GUI `opencv-python`
  requirement with `opencv-python-headless`. The project has no `cv2.imshow` or other GUI
  window calls. The default app/dev environment uses one `cv2` provider; `cv2.__version__`
  reports 5.1.0 after the locked sync. The optional detection group still adds GUI OpenCV
  through Ultralytics and needs owner review. Comparing package name/version sets with the
  prior lock found no package version changes; the regenerated lock updates resolution markers
  and the OpenCV dependency selection.

`requires-python` remains `>=3.10`; `.python-version` selects the exercised 3.11 line. The
legacy `.venv` was not deliberately modified or deleted, but a default `uv run` attempted a
sync there and failed on an access-denied package file; its post-attempt package state is
unverified. Python 3.10 is still not verified, and no GPU/CUDA environment was tested.

## Reproducible setup

Run these commands from the repository root on a fresh checkout. Network access is needed
the first time so uv can install Python and the locked packages.

### Windows PowerShell

```powershell
$env:UV_PYTHON_INSTALL_DIR = "$PWD\.uv-python"
$env:UV_PROJECT_ENVIRONMENT = ".venv-clean"
uv python install 3.11
uv sync --python 3.11 --locked --group dev
uv pip check --python .venv-clean\Scripts\python.exe
uv run --python 3.11 python -m pytest -q
uv run --python 3.11 python -m streamlit run app/streamlit_app.py
```

On this checkout, do not select the legacy `.venv`. For each new PowerShell terminal, set
`UV_PROJECT_ENVIRONMENT` again before any `uv run` or `uv sync` command. A sync-free app launch
from the repository root is:

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".venv-clean"
.\.venv-clean\Scripts\python.exe -m streamlit run app/streamlit_app.py
```

For the focused lint set, run this after setting the environment variable in that terminal:

```powershell
uv run --python 3.11 ruff check app tests/test_smart_scan.py tests/test_laboratory_*.py
```

### macOS / Linux

```bash
export UV_PROJECT_ENVIRONMENT=.venv-clean
uv python install 3.11
uv sync --python 3.11 --locked --group dev
uv pip check --python .venv-clean/bin/python
uv run --python 3.11 python -m pytest -q
uv run --python 3.11 python -m streamlit run app/streamlit_app.py
```

For every new shell on either platform, set/export `UV_PROJECT_ENVIRONMENT=.venv-clean`
again before invoking uv. This keeps uv from selecting a different, potentially broken
`.venv` in an existing checkout.

Do not treat a successful `--dry-run` as a successful installation. Before adopting a new
environment, run the commands above, confirm imports and `uv run ruff check .`, then run a
real validation-only inference. No CUDA setup was verified here; the local PyTorch build is
CPU-only. For a GPU environment, select a PyTorch build compatible with that machine's GPU
and driver using the official PyTorch installation selector, then verify it separately.

## Data and checkpoint setup

Keep all paths project-relative. The current local frozen checkpoint is
`models/cnn_multihead_strong_aspect_40ep.pt`; it is ignored by Git and is not included in a
fresh clone. Its verified SHA-256 is:

```text
875d4b12b1d7a7b9086df373dfb8169d0d8d8ac6b56e15b3489c959446937222
```

Install the checkpoint from authorized team storage at that exact path and verify it with:

```powershell
(Get-FileHash models/cnn_multihead_strong_aspect_40ep.pt -Algorithm SHA256).Hash
```

The dataset itself is not tracked by Git. The local split files are train 10,187, validation
1,680, and test 2,000 rows. Their normalized SHA-256 values match `data/splits/manifest.json`;
the files were not edited. For a read-only integrity check, use:

```powershell
uv run python -m src.data.splits --out data/splits --verify
```

The revised training label CSV is present at
`data/raw/revisions/2026-12-04/5-digit_train_rec_label_CSV.csv`. The current official split
generator still points to the older `data/raw/revised_recognition_5-digit_train_label/`
location. Do not regenerate splits until that source path is reconciled and the unchanged
split hashes have been checked again.

For a local validation-only smoke test, use an image path from `data/splits/val.csv`:

```powershell
uv run python -m src.inference.pipeline `
  --config configs/cnn_multihead_strong_aspect_40ep.yaml `
  --weights models/cnn_multihead_strong_aspect_40ep.pt `
  --image data/raw/Word-Wheel_Water_Meter_Dataset/recognition/recognition_5-digit/train/5-digit_train_img/train889.jpg
```

The expected result for the audited image was `00029`; this is a smoke-test example, not a
benchmark. Do not use `--split test` for setup verification.

## Presentation-day launch and recovery

On this Windows checkout, first open PowerShell at the repository root and select the
verified environment before running uv:

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".venv-clean"
$env:UV_PYTHON_INSTALL_DIR = "$PWD\.uv-python"
uv lock --check
uv pip check --python .venv-clean\Scripts\python.exe
uv run --python 3.11 python -m streamlit run app/streamlit_app.py --server.address 127.0.0.1
```

Wait for Streamlit's `Local URL` before opening the page. If that port is already occupied,
choose a different port with `--server.port 8504`; do not terminate an unknown existing
process. If the page shell opens but the app reports `No module named 'src'`, confirm the
command uses `python -m streamlit`, not the `streamlit` console script. If the app says the
CNN is unavailable, confirm the checkpoint exists at
`models/cnn_multihead_strong_aspect_40ep.pt` and matches the SHA-256 above; obtain a verified
copy from authorized team storage if it is missing. Do not replace it with another checkpoint.

For an offline CNN smoke run after the model and validation image are present, set
`HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` in PowerShell and use the validation-only
command above. If the dataset image is unavailable, the homepage's recorded example still
identifies its provenance, but a new scan cannot run until authorized dataset files are
installed. A missing model, dataset, optional lab checkpoint, or API should be reported as
unavailable; do not enable a mock adapter. Reading history is browser-tab temporary and is
lost if that browser session closes or the application restarts.

To start the local standard-library inference API, run `uv run python -m src.inference.api`.
The FastAPI/mobile API can be started with `uv run uvicorn app.api:app --host 127.0.0.1 --port 8000`. Keep these development services bound to loopback unless deployment security
has been separately reviewed. Start Streamlit from the repository root so relative config,
data, and model paths resolve.

## Findings by severity

| Severity | Finding and cause | Status / verification |
| --- | --- | --- |
| High | The legacy `.venv` inherits system packages; its earlier `pip check` reported 12 external conflicts (including Airflow/Werkzeug, protobuf, Rich, packaging, Markdown, urllib3, and Streamlit 1.56.0 versus Pillow 13.0.0). Its Python base points at a Windows Store execution alias. A later automatic sync attempt failed with access denied while removing a package file; the directory remains but its post-attempt state is unknown. | Do not rely on this environment. Use the separately installed `.venv-clean`, where `uv pip check` reports zero conflicts across 181 packages and the full test suite passes. |
| High | On this machine, normal `uv run` can select the old `.venv` and fail to launch its unavailable Windows Store base interpreter. | Set `UV_PROJECT_ENVIRONMENT=.venv-clean` before any uv command in this checkout. Direct `.venv-clean\Scripts\python.exe` commands avoid uv selection. Fresh teammates should use uv-managed Python 3.11 and the documented locked sync. |
| Resolved | The `streamlit` console-script launcher did not put the repository root on `sys.path` in the isolated environment; the app shell returned HTTP 200 while the script failed importing `src`. | Use `uv run python -m streamlit run app/streamlit_app.py`. This path was opened in headless Chrome from `.venv-clean`; the complete Overview rendered without page errors. All in-repository launch instructions now use the verified module entry point. |
| Medium | The split manifest provenance points to the obsolete revised-label folder, while the December 4 CSV is under `data/raw/revisions/2026-12-04/`. `src/data/splits.py` is teammate-authored. | No data or code was changed. Proposed fix: resolve a documented set of relative candidate paths, require exactly one match, and fail with the candidate list otherwise. Request owner review before editing the generator. |
| Medium | `app/api.py` limits upload bytes but decodes with OpenCV without checking decoded pixel dimensions first. A small highly compressed image can use disproportionate memory. | Source is teammate-owned and changes request handling. Keep uploads local; request owner approval for a dimension guard and tests. The separate CNN API and Streamlit decoder already cap image pixels at 20 million. |
| Medium | Session history is bounded and kept per browser tab; it has no server-side authentication or durable storage. | The former `sid` URL token was removed because it could be copied in a URL; a browser `sessionStorage` key now isolates tabs, and a two-context browser check confirmed a second session sees an empty history. Records are temporary and lost on tab closure/restart/eviction; this is not a production identity system. |
| Partly resolved | The original default dependency graph selected GUI `opencv-python` and transitive `opencv-python-headless`, which provide overlapping `cv2` files. | The approved default app/dev configuration now installs only headless OpenCV; `cv2` imports as 5.1.0 and the clean environment passes `uv pip check`. `uv tree --locked --group detection` shows optional Ultralytics still pulls GUI OpenCV alongside headless OpenCV. Do not install that optional group into a shared environment until its owner reviews the overlap. |
| Medium | V1–V3 original Colab logs and the frozen V4 validation prediction CSV were not found locally. Searches of the connected Drive also returned no matching artifact. | Existing documentation records the supplied summary values and their provenance. The local repository has other experiment logs and prediction CSVs, but they are not substitutes for these exact artifacts. No evaluation was rerun to recreate them. |
| Low | The WheelNet brightness/contrast test is stochastic. Its normalization divides by `std + 1e-3`, so a 0.5 contrast scaling is only approximately invariant. The test creates an unseeded random model and input. | A previous audit saw 1 failure in 10 separate runs. After this stabilization pass, 10 fresh-process repeats passed (10/10), and the full suite passed. This reduces immediate concern but does not make the unseeded test deterministic. Test/model are authored by Asmae; seed control should be reviewed by her. Do not increase tolerance or change the model silently. |
| Medium/low | Ruff reports 122 findings: 101 in notebooks, 20 in `src/`, and one in `tests/test_metrics.py`. Rule counts are 21 `B905`, 1 `F821`, 1 `B904`, 21 `I001`, 13 `F401`, 29 `E701/E702`, 30 `E501`, 1 `E402`, and 5 `UP035/UP037`. | No findings remain in `app/` or the new frontend modules. The 21 zip length checks merit owner review; the undefined notebook name and lost exception context also need their file owners. Formatting/style findings are low severity. No mass formatting or teammate-source edit was made. |
| Low | No `.github/workflows` CI configuration was found. Browser checks are currently manual/headless rather than a maintained automated CI suite. | Headless browser checks were completed for the routes and viewports listed above; GitHub remote refresh was not required for this local stabilization pass. |

### Installed-environment dependency conflicts

These are from `pip check` against the existing environment that inherits user site
packages; they are not evidence that a clean locked environment has the same conflicts:

- `apache-airflow 2.9.0` requires `werkzeug<3`, but 3.1.9 is installed.
- `apache-airflow-core 3.0.0` requires `apache-airflow-providers-common-io>=1.5.3`, but
  1.4.2 is installed; it also requires `colorlog>=6.8.2`, but 4.8.0 is installed.
- `apache-airflow-providers-http 4.13.3` requires `aiohttp<3.11`, but 3.13.5 is installed.
- `connexion 2.14.2` requires `werkzeug<2.3`, but 3.1.9 is installed.
- `flask-limiter 3.12` requires `rich<14`, but 15.0.0 is installed.
- `googleapis-common-protos 1.70.0` requires `protobuf<7`, but 7.37.0 is installed.
- `limits 5.1.0` requires `packaging<26`, but 26.4 is installed.
- `mdit-py-plugins 0.4.2` requires `markdown-it-py<4`, but 4.3.0 is installed.
- `opentelemetry-proto 1.32.1` requires `protobuf<6`, but 7.37.0 is installed.
- `streamlit 1.56.0` requires `pillow<13`, but 13.0.0 is installed; the project declares
  Streamlit `>=1.65.0`.
- `types-requests 2.32.0.20250328` requires `urllib3>=2`, but 1.26.20 is installed.
- Installed Matplotlib metadata is 3.10.1, below the project's `>=3.10.9`; installed
  `opencv-python` metadata is 5.0.0.93, below `>=5.1.0.95` (the imported `cv2` reports 5.1.0).
- ONNX and ONNX Runtime are declared and present in the lock resolution, but absent from this
  current inherited environment. CNN inference works without those optional export/runtime
  paths.

The clean locked installation selected and imported Streamlit 1.68.0, Pillow 13.0.0,
Matplotlib 3.11.2, OpenCV headless 5.1.0.95, and CPU PyTorch 2.15.0 on Windows/Python 3.11.
The locked sync and dependency check succeeded; local validation inference also succeeded.

## Ruff findings by ownership and severity

The whole-tree scan used Ruff 0.17.6 with `--no-cache` because the default cache location was
not writable in this workspace. It found exactly 122 issues:

| Owner / area | Count | Severity and evidence |
|---|---:|---|
| Existing notebooks | 101 | 17 `B905` alignment warnings and one undefined `_exit_code` (`F821`) in the two CRNN notebooks; the remaining 83 are import, unused import, line length, compound-statement, and modernization style findings. Notebook behavior was not mass-formatted. |
| Existing `src/` modules | 20 | Four `B905` cases in evaluation modules are medium-priority alignment risks for the source owners to review; one `B904` in `src/models/vit_multihead.py` loses exception context and is medium priority. The other 15 are style-only findings. |
| `tests/test_metrics.py` | 1 | One `I001` import-order issue; low severity and left with its existing test owner. |
| Application and new frontend modules | 0 | Focused Ruff passes. |

Across the repository, 23 findings warrant correctness or error-reporting review (`B905` ×21,
`F821` ×1, `B904` ×1). The other 99 are style and maintenance issues (`I001`, `F401`,
`E701/E702`, `E501`, `E402`, and `UP035/UP037`). The potential correctness findings belong to
existing notebook, evaluation, and model owners; they were not changed in this pass. No issue
was suppressed.

## WheelNet intermittent test diagnosis

`tests/test_wheel_cnn.py::test_net_ignores_global_brightness_and_contrast` constructs a
random `WheelNet`, calls `.eval()`, then compares outputs for `x` and `0.5*x + 0.2` with
`atol=1e-4`. Evaluation mode correctly disables dropout and fixes BatchNorm behavior. The
remaining variation comes from the unseeded random weights/input and the additive epsilon in
the normalization denominator: after contrast scaling, the denominator is not scaled by
exactly the same factor. The test can therefore land on either side of the tight tolerance.
The latest ten fresh-process repeats all passed, but the earlier one-in-ten failure means the
test remains stochastic rather than proven deterministic.

Suggested owner-reviewed test repair: seed both initialization and input generation locally
inside a `torch.random.fork_rng()` scope while keeping the existing assertion unchanged.
This makes the test deterministic without weakening it. A change to the model's normalization
formula could alter checkpoint behavior and requires Asmae's approval plus model-specific
verification.

## Scientific artifact inventory

- Present locally: CNN checkpoints (`cnn_lr1e3`, `cnn_lr3e4`, `cnn_multihead`,
  `cnn_multihead_strong`, `cnn_multihead_strong_valselect_5d097731`, and the frozen
  `cnn_multihead_strong_aspect_40ep`), two CRNN checkpoints, model YAML files, split manifest,
  `notebooks/data/tags.csv`, and several TensorBoard event files.
- The frozen CNN checkpoint SHA-256 matches the documented value. Its config declares
  ResNet18, five digit heads, input 48x160, and up to 40 epochs; embedded checkpoint metadata
  and previous validation reproduction identify selected epoch 37.
- The revision patch and conflict report are present under `data/raw/revisions/2026-12-04/`.
- Other local prediction CSVs exist, including a file named for a test prediction. Their
  mere presence does not establish they are the frozen 40-epoch artifact. This audit did not
  open or evaluate test predictions.
- V1–V3 metrics are documented as Colab epoch summaries supplied by the project owner; raw
  Colab outputs are absent locally. The exact V4 validation prediction CSV was absent both
  locally and in connected Drive search. Recorded official-test metrics remain documentary
  only and were not recomputed.

## Runtime, robustness, and security notes

- CNN checkpoint loading uses `checkpoint_loaded=True`: pretrained initialization is disabled
  for inference while the configured input normalization is retained. The successful offline
  CPU inference confirms no hub fetch was required for this checkpoint.
- Streamlit Smart Scan, the shared CNN API, and the FastAPI upload route impose byte limits;
  the first two also validate decoded image dimensions. Full-meter localization is not
  implemented for the frozen CNN reader; users must crop the display.
- The application caches model resources and API pipelines. Validation gallery reads are
  cached for five minutes (up to eight entries), and discovered checkpoint metadata is cached
  for one minute (up to four entries). The in-memory reading store is bounded to 128 browser
  tab keys and 30 readings per key. It is not durable storage.
- A source scan found no mock inference adapter or hardcoded live prediction in `app/` or
  `src/`. The Overview shows the genuine validation example `00029`, from `train889.jpg`,
  with its recorded target, selected CNN and epoch; it labels this as a recorded validation
  inference, not a live operation. Its meter scan line is decorative CSS and is explicitly
  described as not running inference. The wheel illustration retains all five digits and the
  coral final wheel. Wheel Lab labels its mechanical visualization as an educational
  simulation.
- Overview provenance: the 98.58% digit accuracy and 93.50% exact match are recorded official
  test results from Colab and are sourced to the CNN report; 13,867 is the Dryad five-digit
  recognition image count; V1-V3 are owner-provided Colab validation summaries and V4 is the
  locally reproduced validation result; the four integrity values are from the previously
  documented split audit. These are recorded values, not live measurements by the homepage.
- The documented `train889.jpg` example is an actual validation image with target `00029`; the
  local pipeline inference returned `00029`. The frozen checkpoint was identified by the
  documented SHA-256 and epoch 37 metadata. The official test set was not read or evaluated.
- The clean environment passed `uv pip check` (181 packages, no conflicts). A separate
  `pip-audit` scan of `.venv-clean/Lib/site-packages` completed against the available
  vulnerability service and reported no known vulnerabilities at scan time. This does not
  cover the Python interpreter, system packages, future advisories, or application security.
- A separate first-process CPU CLI run took 36.27 seconds including Python startup and
  checkpoint loading; this is not an inference-only measurement. The actual Vision Lab
  inspected the validation sample and produced five digit-head distributions, ResNet feature
  maps, and a digit-specific Grad-CAM. Model Arena ran three locally available CNN checkpoints
  on the same validation image; those are individual predictions, not a benchmark. ViT and
  TrOCR checkpoints were unavailable and displayed as unavailable. The Stress Lab ran a real
  Gaussian-blur sweep on a validation image: predictions stayed `00029` at blur sigma 0, 1.6,
  and 3.2, then changed to `00020` at 4.8 and `00059` at 6.4. The Wheel Lab used a confirmed
  validation `half_digit=True` image, `train912.jpg`, target `00030`, and real model prediction
  `00050`; unknown `half_digit` annotations remain unknown. These observations are examples,
  not general robustness estimates.
- Overview layout was checked in Chrome at 320, 375, 390, 430, 768, 900 and 1440 CSS pixels;
  the page had no horizontal overflow and the metric cards did not cover the five digit
  windows. Reduced-motion mode disabled the scanning animation while retaining the sample
  digits. Keyboard Enter opened a model-version detail and the mobile menu opened. The recorded
  animation GIF at `artifacts/phase35-verification/final-scanline-animation.gif` captures 24
  browser-rendered frames with the scan line moving; the browser reported no page errors.
- Full-page screenshots and browser exports remain local under `artifacts/phase35-verification/`
  and `artifacts/clear-water-phase2/`. These captures contain authorized dataset crops or
  session-local recognition outputs, so the directories are ignored and excluded from the
  branch push; the captured results are summarized here without attaching private exports.
- Scan/history E2E screenshots show that a recognized validation example remained in the same
  tab's Reading History after navigation, while a fresh browser context opened with an empty
  history even when given the former `sid` query parameter. The key is kept in per-tab
  `sessionStorage`, not the URL. This mitigates accidental URL-based cross-session selection;
  it does not replace authentication, durable storage, or protection against same-origin XSS.

## Approval needed before additional code changes

1. Ask Asmae to review the revised-label path resolver and the deterministic WheelNet test
   setup; those files are teammate-authored.
2. Ask the FastAPI owner to approve a decoded-pixel ceiling and tests in `app/api.py`.
3. Review the approved `opencv-python-headless` switch. The optional `detection` group still
   brings GUI `opencv-python` through Ultralytics; agree whether that group should remain
   optional, use an upstream headless option, or document the separate environment.
4. Decide whether production needs authenticated, durable reading history. The current
   temporary per-token store is suitable only for a single-process demonstration.
5. Ask Walid to review adding `strict=True` to the equal-length-checked `zip()` calls in
   `src/evaluation/selective.py` and `src/evaluation/stats.py`; notebook diagnostics should
   be reviewed by their authors as well.
6. Review whether ONNX packages and notebook-only tooling should remain in the default
   install or move to optional groups. `uv sync --locked --group dev` currently resolves a
   large Jupyter stack along with the application dependencies; no dependency was removed.

The clean environment is locally verified; preserve the original `.venv` as fallback until
the team reviews the dependency diff. Do not alter teammate-owned files, regenerate splits,
push, merge, or expose the development API publicly as part of this stabilization pass.

## Owner issue summaries and proposed patches

These are review requests, not edits to teammate-owned files.

| Owner | Reproduction/evidence | Proposed patch | Verification requested |
|---|---|---|---|
| Asmae — WheelNet brightness/contrast test | `tests/test_wheel_cnn.py::test_net_ignores_global_brightness_and_contrast` compares an unseeded random network/input at `atol=1e-4`. One of ten runs failed in the earlier audit; ten later fresh-process runs passed. The test is therefore still nondeterministic. | Seed the test's weight/input generation inside `torch.random.fork_rng()` without changing the assertion. Do not alter model normalization without owner approval. | Repeat the test in fresh processes and in the full suite; retain the original assertion and record seeds. |
| Asmae — revised-label path | `src/data/splits.py` names `data/raw/revised_recognition_5-digit_train_label/`, while the revised CSV is present under `data/raw/revisions/2026-12-04/`. | Add a project-relative candidate resolver, require exactly one matching revised CSV, and report all candidates if absent/ambiguous. Keep the current split files untouched. | Run read-only `--verify`; check split file hashes and manifest before/after. Do not regenerate splits during the fix review. |
| API owner — decoded image dimensions | `app/api.py` has an upload byte ceiling but decodes compressed content without a decoded-pixel ceiling. A highly compressed large image can consume disproportionate memory. | After decode, reject empty/invalid frames and dimensions/pixel counts above an agreed bound; retain current API contract/status conventions. | Tests for corrupt, empty, compressed oversized, boundary-size, and valid meter crops; confirm stable errors and memory bound. |
| Walid — strict sequence alignment | Ruff identifies 21 `zip()` calls without `strict=` project-wide. In particular review `src/evaluation/selective.py` and `src/evaluation/stats.py`, where parallel arrays are expected to align. | Validate lengths or use `zip(..., strict=True)` when equal lengths are an invariant; do not enable strictness where truncation is intentional. | Add unequal-length tests that fail clearly, plus existing evaluation/statistics tests. |
| Team — Python/dependencies/CI | The original env inherited 12 external conflicts; clean Windows/Python 3.11.9 locked installation now has zero conflicts. `.python-version` selects 3.11 while `requires-python` still allows `>=3.10`; only 3.11 was tested. The optional `detection` group selects both OpenCV distributions through Ultralytics and Albumentations. | Review whether to narrow `requires-python` to an approved supported range and how the optional detector should avoid duplicate OpenCV packages. Do not change declared Python range or teammate model dependencies without team review. | CI matrix should verify each declared Python version on Windows/Linux with the lock and dependency checks; add a separate optional detection environment test after resolving package overlap. |

## Continuous-integration proposal (not installed)

1. Use Python 3.11 and `uv sync --locked --group dev`; assert `uv lock --check` and
   `uv pip check` before tests.
2. Run `ruff check` on changed application/test code as a blocking gate. Keep legacy notebook
   and teammate-source Ruff findings visible as a separate report until owners resolve them;
   do not mass-format them.
3. Run the full unit suite and a loopback Streamlit startup/health smoke test on Windows and
   Linux. Keep browser checks in a headless job once the Playwright browser is provisioned.
4. Keep a lightweight integration job for actual validation inference only when its model and
   validation image are supplied from authorized artifact storage. If unavailable, mark that
   job skipped with the exact missing artifact; never replace it with a fixture result.
5. Do not commit datasets, checkpoints, credentials, or private prediction outputs. A secured
   artifact-download step may expose hashes and availability without printing secrets.
6. Run `pip-audit` (or an approved equivalent) on the locked environment and retain its
   timestamped report; the local scan on 2026-12-19 reported no known package vulnerabilities.
