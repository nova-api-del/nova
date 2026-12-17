# DEEP UNKNOWN — Documentary Studio

An isolated long-form documentary production system inside the `nova` repository. This work lives on the `documentary-studio` branch and does not modify the existing Shorts Factory or its workflows.

## Creative direction
- Language: English
- Format: 16:9 long-form documentaries, target 10–18 minutes
- No fixed presenter, permanent avatar, or recurring host character
- Visual storytelling: cinematic environments, wildlife and scientific footage, historical reconstructions, animated diagrams, maps, timelines, and scene-specific animated characters only when the story needs them
- Editorial style: suspenseful, cinematic, evidence-led, with a strong cold open, chapter reveals, visual explanations, and a memorable ending
- Coverage: oceans, ancient civilizations, space, science, technology, wildlife, and unexplained phenomena

## Production pipeline
1. Research and fact-check the episode using primary/credible sources.
2. Write a narration script and scene-by-scene visual plan.
3. Generate original scene artwork in a free GPU notebook when available; use public-domain/appropriately licensed archival footage where suitable.
4. Create story-specific motion graphics, animated explanations, and reconstructions. Do not force a recurring host into episodes.
5. Assemble narration, visuals, captions, music and sound design with FFmpeg.
6. Validate duration, audio, resolution, captions, and source/license metadata before export.

## Current implementation status
This branch contains the channel bible, visual-language guide, first-episode brief, episode schema, and a validation/render starter. It is a foundation, not yet a fully tested automatic 10–18 minute production pipeline. The initial episode manifest is a three-scene starter and needs its complete research-backed script and assets before a finished documentary can be rendered.

## Free-first policy
No paid API, subscription, or metered service is called by the workflow. Optional GPU generation depends on free-tier availability and quotas; it is not guaranteed. Never add secrets or paid endpoints without explicit approval.

## Build
From this folder:
```bash
python scripts/build_episode.py --episode episodes/001_anglerfish/episode.json --validate-only
```

For rendering, provide all referenced local assets and run:
```bash
python scripts/build_episode.py --episode episodes/001_anglerfish/episode.json --render
```

See `docs/CHANNEL_BIBLE.md`, `docs/VISUAL_LANGUAGE.md`, and the first episode brief for production standards.
