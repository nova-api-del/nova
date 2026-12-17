# Open-source production stack

The pipeline is intentionally modular. Use each tool for a job it handles well; do not force one tool to do everything.

| Tool | Role in DEEP UNKNOWN | Notes |
|---|---|---|
| Blender | Reusable 3D presenter, sets, camera moves, reconstructions | Open-source; rendering on free CPU runners may be too slow for complex scenes. |
| Motion Canvas | Programmatic 2D motion graphics, transitions, labels, animated diagrams | Best for repeatable explanatory graphics and chapter transitions. |
| Manim Community | Mathematical/scientific visual explanations | Use only when a concept benefits from precise diagram animation. |
| FFmpeg | Final assembly, audio mix, captions, scaling, encoding, QC | Core finishing tool. |
| OpenToonz / Synfig | Optional 2D character animation | Alternatives if a lighter 2D rig is preferred over Blender. |
| Piper / Edge-TTS | Narration experiments | Check voice/model licenses and availability; do not depend on a paid API. |
| Wikimedia Commons / NASA media | Archival and scientific visual references | Verify each individual asset's license, attribution and usage restrictions. |

## Production rule
Do not render a complete 13-minute episode until the visual language and presenter have passed a short 30–60 second test. The first milestone is a polished teaser with one presenter shot, two documentary scenes, one animated diagram, narration, captions, and sound design.

## Free-tier constraints
- GitHub Actions CPU runners are suitable for assembly and validation, not guaranteed high-end 3D rendering.
- Free GPU notebook availability and quotas vary.
- No paid image/video/voice service is enabled by default.
- Keep generated assets, source references, and licenses recorded per episode.
