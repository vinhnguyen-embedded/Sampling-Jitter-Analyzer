# Implementation roadmap

Default workflow: one approved phase per Codex task; report results and stop. User can explicitly authorize multiple phases. No auto-commit/push. Preserve current work; use feature/ui-dsp-redesign only after branch authorization. Record actual results in the phase handoff rather than inventing evidence.

| Phase | Scope | Exit gate |
|---|---|---|
| 0 Baseline | Inspect repo, current branch/status, existing tests/dependencies, Python version, assets and APIs. Reconcile docs against actual code. | Observed baseline, tests (or blockers), compatibility findings, migration plan, no source rewrite. |
| 1 DSP foundations | Typed application contracts, validation, Gaussian timing, sine/error/SNR edge cases, compatibility, tests. | Deterministic unit tests, zero jitter and theory checks; existing functionality preserved. |
| 2 Audio + spectrum | Analytic test sources, fast/HQ interpolation, PCM conversion, spectral helpers, sweeps, services contract. | Numeric reference tests, shape/units verified, interpolation evidence, bounded workloads. |
| 3 GUI shell | Qt application, navigation, tokens, overview, about, reusable controls, worker bridge. | Native launch/smoke test, actual screenshots if available, resize and no frozen UI. |
| 4 Explorer + Sine | Actual timing vs nominal plots, live educational animation, tabs, charts, metrics, warnings. | Zero/large jitter screens, zoom/reset, visual/numeric consistency, user review. |
| 5 Audio workspace | Source picker, transport, synchronized A/B, residual gain, analysis and exports, cancellation. | Mocked transport tests, file round trip, UI screenshots, actual playback check if hardware available. |
| 6 Integration & polish | End-to-end tests, performance, accessibility, docs, clean git diff, README setup. | Run full suite, manual checklist, report evidence and remaining limitations. |

## Acceptance for whole project
Native desktop app; no web stack; correct scientific behavior; visually coherent and no placeholder UI; actual useful plots; clear small/large jitter demonstration; fair audio playback; nonblocking jobs; reproducible tests; documented setup, assumptions and constraints. Preserve logo/team and prior supported features. Export audio/PNG/CSV only where implemented and tested; do not present inert buttons. Review screenshots at 1440x900 and smaller supported sizes, plus 125% Windows scaling where possible. Do not claim actual UI/audio verification when unavailable.

## Handoff template
Phase and scope; observed environment; changed files; implementation details; test commands and outcomes; screenshot paths/visual findings; performance evidence where relevant; known issues and next phase. If a material dependency or scientific decision conflicts with these specs, present alternatives before making the change. Ordinary implementation details are delegated to Codex.
