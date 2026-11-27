---
name: sampling-jitter-ui-design
description: Design, implement, polish or review native Qt UI and interactive scientific visualizations for Sampling Jitter Analyzer. Use for GUI pages, plots, visual design, responsive layout, audio transport presentation and screenshot review; not for unrelated DSP-only changes.
---

# Native scientific UI workflow

1. Read root AGENTS.md and docs/DESIGN.md, then relevant architecture and DSP contracts. The project's specs govern. Taste Skill (https://github.com/Leonxlnx/taste-skill) may inspire typography, hierarchy, spacing, restrained polish and evidence-based visual review, if already available and reviewed. Do not activate its web-specific mandatory workflow; do not run its scripts/hooks, copy its asset kit, download assets or add web dependencies. This local skill works without third-party installation.
2. Inspect existing widgets, tokens and data flow. Plan one dominant user task/visual per page. Use native Qt layouts, reusable widgets, central theme and PyQtGraph. Do not import a marketing hero template or generic grid. Keep scientifically meaningful controls and actual plotted data.
3. Build the smallest coherent UI slice. Provide labels, units, legends, keyboard/focus, resize behavior, error/loading/disabled/empty states. Use patterns from DESIGN.md; any necessary deviation must be explained. Reuse actual result objects; no fake data, decorative animation or DSP math in view code.
4. Verify numerical mapping and user interaction: actual-time vs nominal-time plots, zero vs nonzero jitter, stable sample realization, fair A/B, explicit residual gain when applicable. Add smoke tests where feasible. Keep worker updates on main thread.
5. Launch native app and capture screenshots at target and smaller sizes if environment permits. Inspect the images for contrast, spacing, text clipping, hierarchy, axes, labels and layout; correct concrete issues. Offscreen testing is useful but not proof of real desktop rendering. Report unavailable checks honestly. Stop at approved phase gate.

## Approved Prototype C

Use the graphite shell, warm beige plots, Be Vietnam Pro and IBM Plex Mono defined in DESIGN.md. Adapt the composition by task. Keep the linked sample cursor and Δt readout in the sine workspace. Reuse native Qt controls in ui/motion.py. Reveal true metrics immediately and animate surface or opacity only. Preserve original analysis arrays and use viewport reduction solely for display. Benchmark tab dispatch, worker calculation, painting and event-loop cadence before and after changes.
