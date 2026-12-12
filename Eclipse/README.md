# Eclipse — The Last Observatory

![Player captures: opening, reveal, partial eclipse and alignment](preview.jpg)

**Windows standalone:** start `PhasmaPlayer.exe` in the exported folder. Keep the pack and DLLs beside it. No editor or Python installation is needed for playback.

Run `.\run.ps1` from here in PowerShell. Requires a sibling PhasmaEngine Release build containing PhasmaPlayer and RuntimeAssets (or set PHASMA_ENGINE). Vulkan is the default. The private runtime lives under %LOCALAPPDATA%\PhasmaGames\Eclipse.

The 90-second film loops. **Tab** takes the camera and holds the timeline. Tab again resumes the film at the selected time. **R** restarts the film.

| Inspection controls | Action |
| --- | --- |
| WASD, Q / E | Fly, rise / descend |
| Arrow keys, Z / X | Aim, narrow / widen field of view |
| Space, J / L | Play or hold, scrub backward / forward |
| U / I | Decrease / increase eclipse coverage and hold |
| O / P | Reverse / advance the gimbals |
| 1–6 | Shadows, GTAO, screen-space reflections, global illumination, bloom, TAA |
| H | Hide / show help, smoothed FPS and frame time |

Rendering switches persist during the session; availability depends on the PE backend and GPU. GI starts off. Holding time freezes choreography, not the particle simulation. Inspect alignment at 68–71 s and the expanding wave at 71–79 s.

Press **5** to compare optical bloom on and off. Eclipse renders HDR internally so the sun and luminous inlays can glow before tone mapping, without applying bloom to the help panel. The display does not need to be HDR. **6** toggles temporal anti-aliasing; FXAA stays on for the thin high-contrast trim.

On the tested Vulkan build, enabling GI for the first time compiles additional shaders. Switching it off logged two PE render-graph warnings: LightTransparent read GI irradiance and distance history before a writer ran.

## Rebuild

With cooked assets present, run only `python tools/build_scene.py`. It merges the three part manifests into Assets/Scenes/main.pescene and Assets/Scripts/cues.lua.

For a fresh cook, use Python with NumPy, Pillow and SciPy, plus PhasmaCook. From here:

```powershell
$cook = '..\..\PhasmaEngine\build-ninja-physics\Release\PhasmaCook.exe'
python tools/portico.py $cook
python tools/orrery.py $cook
python tools/horizon.py $cook
python tools/build_scene.py
```

The generators author PE metres, Y up. Edit shots, timing and controls in Assets/Scripts/eclipse.lua, not the generated cue sheet.

To package a desktop build from this directory, choose a new output folder:

```powershell
..\..\PhasmaEngine\build-ninja-physics\Release\PhasmaExport.exe --project . --output ..\dist\Eclipse
```
