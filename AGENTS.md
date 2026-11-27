# Sampling Jitter Analyzer — repository instructions

## Mission
Build a premium, intuitive native desktop application for learning and analyzing sampling jitter in sine and audio signals. Accuracy and usability take precedence over visual polish; polish takes precedence over decoration. Keep the HCMUT / Group 06 identity and existing member information, verifying it against the repository.

## Read for the task
- `docs/ARCHITECTURE.md`: boundaries, data contracts and dependencies.
- `docs/DSP_SPEC.md`: signal model, numerical definitions and acceptance tests.
- `docs/DESIGN.md`: visual language, layout and interaction requirements.
- `docs/IMPLEMENTATION_PLAN.md`: phases, scope and checkpoints.
- For UI work, use the project skill `sampling-jitter-ui-design` (or read `.agents/skills/sampling-jitter-ui-design/SKILL.md` directly if discovery is unavailable).

## Engineering rules
- Python desktop; PySide6, PyQtGraph, NumPy, SciPy, SoundDevice, pytest. Verify actual Python version, OS, environment and package compatibility before changing dependencies. Do not silently switch frameworks or downgrade Python; report blockers and options. Use the existing environment when compatible; do not install globally.
- Keep DSP pure, independently testable and free of Qt, playback and filesystem side effects. UI delegates simulation to application controllers. Maintain existing public `src` APIs where practical; otherwise document migration and update callers/tests. Do not discard working features or user files.
- Keep `app.py` a small entry point; use focused modules, typed interfaces, dataclasses, explicit SI units, meaningful names and short functions. Avoid unnecessary abstractions and duplicate algorithms. Document mathematical assumptions, edge cases and approximations.
- Never manufacture data for scientific charts, inject unrelated noise, or silently amplify/normalize the jittered signal. Follow DSP spec for A/B playback and residual gain. No fake metrics, placeholder charts or inert controls in finished screens.
- All GUI updates occur on the Qt main thread. Heavy jobs use workers with cancellation/stale-result protection. Surface errors, progress and empty states without freezing.
- Preserve the Vietnamese-first UI and standard technical symbols. The approved Prototype C design uses a neutral graphite shell and light warm beige plotting canvases. Follow DESIGN.md; Taste Skill is optional read-only inspiration, not a mandatory dependency. Do not execute third-party hooks, web build/check scripts, or import its assets without explicit approval. No React/Tailwind/HTML web frontend.
- No unrelated refactors, no destructive git commands, no removal of user changes, no credentials, no generated WAVs or environments in Git. No commit, push, merge, deploy, or remote mutation unless separately authorized. Before creating/switching branches, check current status and preserve work; use `feature/ui-dsp-redesign` only with user authorization.

## Working and verification
Start with repository inspection (`git status --short`, current branch, tree, dependencies, tests, existing instructions). If local code differs from the documented baseline, prefer observed facts and reconcile without overwriting user changes. Run existing tests before refactoring when possible. Work through one approved phase at a time; add targeted tests, run regression tests and `git diff --check`. UI phases require actual launch and screenshot review where possible; use Qt offscreen smoke tests as a supplement, not a substitute for desktop rendering or listening. Report commands, observed results, changed files, limitations and remaining work. Never claim GUI/audio success based only on unit tests. Ask only for material scope/stack/scientific conflicts or risky changes; resolve ordinary implementation details within these specs.
