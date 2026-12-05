# Cube model demos

Two minimal interfaces with **browser-only neural inference** (ONNX Runtime Web):

- `/deepcubea/`: DeepCubeA, 2×2 and 3×3
- `/alphacube/`: AlphaCube, 2×2 and 3×3

Controls: size selector, random-move shuffle (not uniform random-state sampling),
18 move buttons, notation entry, solve, play/pause, next step, reset, copy scramble.
Solving only computes a solution; playback applies it explicitly.

## Run the browser demos

```sh
npm ci
npm run build
npm run preview
```

Open http://127.0.0.1:4173/cube-model-demos/deepcubea/ or
http://127.0.0.1:4173/cube-model-demos/alphacube/.
No Python process is required for the public demos. See **Browser-only deployment**
below for search settings, exported checkpoints and public URLs.

## Optional Python reference service

For training or reference inference only:

```sh
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -r requirements.txt
git clone --depth 1 https://github.com/forestagostinelli/DeepCubeA.git vendor/DeepCubeA
.venv/bin/python -m uvicorn server:app --host 127.0.0.1 --port 8765
```

AlphaCube downloads the official `small` checkpoint on first Python use.
No OS/scheduler configs modified. The public browser demos use the exported
weights in docs/models, not this API.

## Python reference implementation (not the public browser search)

### 3×3

- **DeepCubeA:** official PyTorch cube3 checkpoint and upstream batched weighted
  A* implementation. Priority is **0.2 g + h** for interactive latency (upstream
  example uses 0.8 g + h). Batch 1024, wall limit 75 s, generated-node limit 3M.
  A smaller path-cost coefficient sacrifices solution quality for speed; not an optimality guarantee.
- **AlphaCube:** official pretrained `small` policy, upstream beam search, beam width
  1024, max depth 30, ordinary face turns only (no wide turns), no ergonomic bias.
- Compatibility shims in `models2.py`: NumPy `float` alias and `tostring`→`tobytes`
  hash replacement. Vendored source is not modified.

### 2×2 — independently trained pilot adaptations, NOT official checkpoints

These are intentionally small **method adaptations**, not paper reproductions.
`models2.py` adapts DeepCubeA's sticker permutation environment to 24 stickers;
its 144-one-hot-input MLP has hidden widths 256/256/128. Both are trained from
scratch for 1800 Adam updates, batch 1024, seed 20261205, on Mac mini MPS when available.

- **DeepCubeA-style:** scalar value model, approximate value iteration with frozen
  target copied every 50 updates; Bellman targets min(1+V(successor)), solved=0;
  12 quarter-turn actions. Weighted batched A* inference (0.8 g + h).
- **AlphaCube-style:** 18-action classifier learns last random scramble move;
  inference uses its inverse (same label convention as upstream AlphaCube),
  cumulative-log-probability beam search with state deduplication, width 1024.
- Random-walk curriculum grows max scramble depth from 2 to 14; training states
  include depths 0..max. The solved frame is fixed; no orientation normalization.
- Checkpoints include seed, update count, and adaptation flag. Logs: `train2.log`.
- `train2.py` reproduces the pilot, overwriting ONLY the dedicated pilot weights.
  Use a new output directory before training variants for ablation experiments.

Neither API derives a solution by reversing the supplied history nor substitutes a
classical solver. Returned solutions are replay-validated server-side. Independent
`cubing.js` checks validate the notation and move convention as well.

## Verification

`verify.py`: deterministic short/10/20-move smoke examples, logs in `verify.log`.
`deep-fast.log`: the harder 20-move DeepCubeA example after latency tuning.
These are smoke tests, not success-rate estimates or benchmark claims.
`ui-check.mjs`: browser smoke test (both sizes/models, playback, invalid notation,
desktop/mobile screenshots). Launch requires a working local Chromium.

## Sensible comparisons (not yet run)

Use identical held-out cube states, seeds, timeout and node budgets. Report solved
fraction, both HTM and QTM lengths on the SAME solved subset, runtime, and expanded
nodes separately. Neither scramble depth nor model updates are shortest distance.

- DeepCubeA mechanism ablations: learned heuristic vs zero vs random initialized;
  search vs greedy next-state value choice. Separately sweep search coefficient
  and batch size (search-budget sensitivity, not a learning-mechanism ablation).
- AlphaCube: learned move probabilities vs uniform vs random initialized; beam
  width 1 vs 64/1024/4096 (search sensitivity); small/base/large (capacity comparison).
  Ergonomic bias on/off is an objective/preference comparison, not core learning ablation.
- For 2×2, compare checkpoints from matched training data/budgets and 3+ seeds.
  Current pilot architectures/curricula differ from the papers.
- Do not compare raw HTM AlphaCube lengths against QTM DeepCubeA lengths.

## Dependencies / attribution

- [DeepCubeA](https://github.com/forestagostinelli/DeepCubeA) — MIT, original code/checkpoint.
- [AlphaCube](https://github.com/kyo-takano/alphacube) — MIT, original code/checkpoint.
- [cubing.js](https://github.com/cubing/cubing.js) — MPL-2.0 OR GPL-3.0-or-later, cube UI.
- FastAPI / Uvicorn / Vite. Versions are pinned in requirements.txt and package-lock.json.

Temporary external access uses free localhost.run HTTPS tunnels. Those URLs are
session-lived, may rotate, and are not permanent hosting. Only the HTTP app is
exposed; source, checkpoints, and logs are not served. One inference job at a time,
input length capped, solve deadlines enforced. No paid hosting or recurring service installed.

## Full 2×2 run (2026-12-05)

`train-full2.py --steps 20000` trains **2×2 only**, 1 seed per method:

- DeepCubeA: upstream residual value architecture (5000/1000, 4 residual blocks),
  24-sticker input, 12 QTM actions, 13,763,001 parameters.
- AlphaCube: upstream small-style 7×1024 policy layers, 24-sticker input,
  18 HTM actions, 6,478,866 parameters.
- Batch 512; random-walk depth curriculum 2→14; 20,000 updates each (~10.24M input samples).
- DeepCubeA target copy every 200 updates; learning rate ×0.6 every 5000 updates.
- Model weights and training logs live in models/full-v1/ and full2.log. Pilots remain untouched.
- 100-update throughput benchmark, warmup first 10 steps excluded: DeepCubeA
  21.0 updates/s, AlphaCube 131.9 updates/s. Projection: 15.9 + 2.5 minutes
  training at that throughput. This projects a budget, not time to convergence.
- evaluate-full2.py evaluates the same 50 held-out 20-random-move scrambles and
  promotes a model only if all 50 solve and independent cubing.js replay passes.
  This is a functional validation, not a sufficient benchmark for research claims.
- Only 2×2 is trained. 3×3 checkpoints remain the official downloads.
- The automatic browser UI check is currently blocked: Chromium and WebKit
  launch with SIGTRAP in this host session; no rendered-screen claim is made.

Local URLs on the Mac mini:
http://127.0.0.1:8765/deepcubea/
http://127.0.0.1:8765/alphacube/

### Completed run and promotion

Both 20,000-update checkpoints completed and passed the same 50 held-out
20-move scrambles: DeepCubeA 50/50, AlphaCube 50/50. All 100 returned
solutions passed independent cubing.js replay. Training wall times were
954.4 s (15m54s) and 169.4 s (2m49s); evaluation totals were 23.28 s and
7.82 s respectively. These are one-seed functional results, not convergence
or comprehensive success-rate claims. promoted.json activates both checkpoints;
live API probes confirmed full-v1-20000 for both. UI rendering remains unverified.

## Browser-only deployment

The current UI is a static ONNX Runtime Web app. It does not call the Python
API. Neural inference and search run in a Web Worker, with single-thread WASM,
so GitHub Pages requires no backend, tunnel, COOP/COEP, or Mac mini uptime.
The first Solve loads the selected model (26–59 MB).

- Build: `npm ci && npm run build` → `docs/` (GitHub Pages, main/docs).
- Base: `/cube-model-demos/`, override `SITE_BASE` when building elsewhere.
- Export: `export-web.py`, four float32 ONNX models with one-hot inputs.
  Numerical checks vs PyTorch: maximum absolute difference <1e-5 on export probes.
- Browser DeepCubeA uses the same trained value model with batched weighted A*: 
  0.8g+h for 2×2, **0.1g+h for 3×3**, batches 64/96, max 600,000 generated
  nodes / 120 seconds. This differs from the Python search's 0.2g+h and larger budget.
- Browser AlphaCube uses the same trained policy, inverse-label cumulative
  log-probability beam search, width 1024, maximum depth 35.
- The browser implementations check every returned solution by replaying it.
  They neither reverse scramble history nor invoke a classical solver.
- `browser-verify.mjs` checks real rendering, manual moves, both model sizes,
  random-20 solves, playback, rendered final-state solved predicate and mobile.
- macOS GUI-account browser launch remains unavailable; Linux headless Chrome
  on an idle lab host is used for verification, without copying model weights
  to NFS (assets served over SSH-forwarded HTTP during local tests).

Public pages:
https://ut-tomo.github.io/cube-model-demos/deepcubea/
https://ut-tomo.github.io/cube-model-demos/alphacube/

### Rendered-browser validation (2026-12-05)

Real Linux Chromium rendered both model pages at 1000×1000 and mobile-width
390×844. For both 2×2 and 3×3, notation input → Solve → Next → Play completed
with the **renderer's current KPattern** verified solved, including separate
20-random-move shuffles. Invalid input was rejected and no page errors occurred.
A playback timing bug found by these tests was fixed: counters and history now
advance only after the rotation is committed, with stale animation cancellation.
Example browser CPU random-20 solve times were DeepCubeA 31.55s/5.66s and
AlphaCube 11.54s/3.80s (3×3/2×2); these are functional examples, not benchmarks.
The original macOS account remains background-only; the application no longer
relies on launching a browser or keeping the Python server running on that account.

Public HTTPS browser smoke also passed for both models and both sizes, including
manual buttons, neural inference, playback and the rendered solved-state check.
Machine-readable summaries are in `validation/`.
