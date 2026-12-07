# The Viking Settlement That Changed History

Vertical 9:16 Hybrid 2.5D/3D animated cartoon short telling the history of **L'Anse aux Meadows** in Newfoundland (c. 1000 AD) — the verified Norse Vinland settlement built 500 years before Columbus, abandoned after harsh winters and clashes, dismissed as saga myth for centuries, and proven by the 1960 discovery of buried turf walls and a bronze ringed cloak pin.

- **Watch / Preview on GitHub:** [vinland_viking-720p.mp4](https://github.com/beberofenice-code/viking-settlement-changed-history-short/blob/main/vinland_viking-720p.mp4)
- **Direct HTTPS Download (`33.1 MiB`):** https://github.com/beberofenice-code/viking-settlement-changed-history-short/raw/v1.0.0/vinland_viking-720p.mp4
- **Release Page:** https://github.com/beberofenice-code/viking-settlement-changed-history-short/releases/tag/v1.0.0

![7-Shot Render Grid](./stills_grid.jpg)

## Final Video Specs (`QA_REPORT.md`)

- **Deliverable:** `vinland_viking-720p.mp4` (`34,720,743` bytes)
- **Resolution & Frame Rate:** `720x1280` (9:16) @ `30/1` CFR (`1,050` frames, `35.000 s`)
- **Renderer:** Blender 4.2 LTS EEVEE Next (`16` samples, `AgX - Medium High Contrast`, Compositor `Glare FOG_GLOW`, raytracing & GTAO)
- **Audio:** `aac 48000 Hz stereo`, `-14.1 LUFS` integrated, `2.3 LU` LRA, `-1.3 dBFS` true peak (`0` silences), ElevenLabs `eleven_v4` narration + BS.1770-4 mastered procedural music & foley
- **QA:** `0` black frames, `0` unplanned white frames, `0` frozen spans (`>= 12f`), `0` unplanned pops, `mean diff 4.84` (`0%` held frames)

## Shot Breakdown (7 Shots / 35.00 s)

| Shot | Frames | Set | Lighting Preset | Camera Angle | Story Beat |
| --- | --- | --- | --- | --- | --- |
| 1 | `0–153` | `fjord_arrival` | `rain_overcast` | `high_angle` | Norse longship slicing through icy Atlantic waters past sea stacks |
| 2 | `154–317` | `vinland_coast` | `daylight_vivid` | `low_wheel_bumper` | Viking crew ashore walking past the `VINLAND` timber sign in Newfoundland |
| 3 | `318–395` | `vinland_village` | `daylight_vivid` | `dashboard_pov` | Massive turf-roofed Leifsbudir halls raised along the coast |
| 4 | `396–513` | `viking_smithy` | `night_warm_spill` | `interior_ots` | Viking blacksmith hammering sparks on the anvil — first European iron smelting in the Americas |
| 5 | `514–679` | `vinland_dusk_leave` | `dusk_purple_gold` | `high_angle` | Harsh winters and fierce clashes drive the Vikings back out to sea at dusk |
| 6 | `680–899` | `dig_site_1960` | `rain_overcast` | `through_windshield_quarter` | August 1960 SUV dashcam (`● REC`, `16 MPH`) arriving at `"L'ANSE AUX MEADOWS"` |
| 7 | `900–1049` | `lab_1960` | `night_warm_spill` | `micro_prop_closeup` | Macro reveal of the Norse bronze cloak pin & `c. 1000 AD` ledger card pulling back to the smiling archaeologist |

## Repository Files

- `SCRIPT.md` — Narration script (`voice/voice.wav`, `voice/words.json`)
- `story_vinland.py` & `viking_world.py` — Blender 4.2 EEVEE Next scene assembly, character rigs, props, camera paths, and animation keyframes
- `pipeline.config.json`, `timeline.json`, `shots_qa.json`, `render_full.sh` — Locked spec config and shot timeline metadata
- `audio/` — Procedural score & SFX synthesis (`mix.py`, `music.py`, `sfx.py`, `sfx_gen.py`, `instruments.py`, `dsp.py`), `mix.wav`, and `cues.md`
- `QA_REPORT.md` — `short_qa.py` verification report
