# HERO Path Guiding (Experimental)

Open **Render Properties → HERO Path Guiding (Experimental)** in a final
LuxCore CPU Path scene. The panel requires a matching HERO renderer. Tiled
rendering, GPU Path, the realtime viewport and Bidir are outside its scope.
Disable Add Light Tracing, PhotonGI and HERO MNEE/SMS film contributions and
select a sampler other than Metropolis. The switches and settings are stored
per scene. Older scenes start with guiding disabled.

In general mode Matte uses 50% native BSDF sampling and 50% guide sampling when
a guide distribution is available. Enable Glossy2 separately for opaque
Glossy2 surfaces without bump. Its default guide probability is 50%.
At 0% Glossy2 uses native sampling. Requests from 99% to 100% use 99% guide and
1% native BSDF sampling to retain full support. During warm-up, or whenever
there is no distribution for the surface, the effective mixture is 100% BSDF.

The Glossy2 mixture uses p_mix = (1 − α) p_bsdf + α p_guide. Sampling, path
throughput, next-event estimation MIS and emitter-hit MIS use the same local
distribution. The native PDF includes the base and coating sampling mixture.
The experimental spectral next-event evaluation uses the BSDF value before
division by the continuation PDF.

## Matte floor training

Enable **Matte Floor Only** to use the existing 75% BSDF and 25% guide mode.
Select the Matte floor and mesh emitter and enter world-space X min, X max,
Y min and Y max for the floor. Set the pane count, with two interfaces per
pane. Each selected object must export as a single mesh part. The selected
floor must meet the renderer's opaque Matte receiver requirements. Use an
emissive mesh or an area light exported as a mesh for the emitter.

- **Online** learns from usable glass-stack camera paths during the render.
  The renderer requires eight observations in a floor cell before guiding.
  General guiding requires one positive observation. Both keep up to sixteen
  observations per cell.
- **Capture SMS Observations** runs the existing capture with HERO Spectral
  enabled. Set a capture output file. The renderer writes candidate directions
  for a separate render and keeps the guide and SMS film contributions off.
- **Frozen SMS Guide** loads the capture file in a separate render with HERO
  Spectral enabled. A frozen cell follows the same eight-observation rule and
  stays fixed.

A contribution log enables the optional single-pixel trace and eye-peak
region. Frozen mode with Random sampling also accepts the existing replay
capture threshold and serialized sampler state. Trace coordinates are in
film pixels. Eye-peak bounds are half-open. Put capture files, contributions
and replay outputs outside the designated reference scene folder.

## LuxCore properties

| Blender control | LuxCore property | Default |
| --- | --- | --- |
| Enable Path Guiding | `path.guiding.enable` | `false` |
| Matte Floor Only | `path.guiding.diagnostic.flooronly` | `false` |
| Enable Glossy2 Guiding | `path.guiding.glossy2.enable` | `false` |
| Glossy2 Guide Probability | `path.guiding.glossy2.probability` | `0.5` |
| Matte Floor and Mesh Emitter | `path.guiding.diagnostic.floor`, `path.guiding.diagnostic.emitter` | Empty |
| Floor Bounds and Glass Panes | `path.guiding.diagnostic.bounds`, `path.guiding.diagnostic.panes` | `0 0 0 0`, `24` |
| Capture Output and Frozen Guide File | `path.guiding.diagnostic.smscapture`, `path.guiding.diagnostic.smsfrozen` | Empty |
| Contribution Log | `path.guiding.diagnostic.contributions` | Empty |
| Trace Pixel and Eye Peaks ROI | `path.guiding.diagnostic.tracepixel`, `path.guiding.diagnostic.peaksroi` | `-1 -1`, `0 0 0 0` |
| Replay Capture Threshold and Replay Sample | `path.guiding.diagnostic.replaythreshold`, `path.guiding.diagnostic.replaysample` | `-1`, empty |

The renderer probability is a fraction from zero to one. BlendLuxCore resolves
object references to the exported LuxCore mesh names and writes the same
effective settings to final renders and LuxCore file exports. The start log
records the selected training mode, the requested and effective mixtures and
the BSDF-only fallback. The end log counts fallback vertices, training
observations and selected guide directions.
