# Meridian Observatory: scene guide

## All — Combined showcase: The Heliostat Court

[All.pescene](Assets/Scenes/All.pescene) · Play

On a cold start, time the tour from when the material build panel clears, not from load. Play loops every 18 seconds, holding front, low left and high right for one second each. Compare the left legacy lenses with the right OpenPBR pair and the bronze planet with OpenPBR off/on. Toggle clusters for a raster reference. Check planets crossing the brass wires for trails, missing reveals and shadow jumps; compare last moving vs held ticks with blur, DOF, bloom and CAS off. Swap TAA for FXAA at 75% scale for spatial resolve; swap GTAO for SSAO at the stair lips. Watch lens overlap, drifting sparks (statistical), halo exposure and SSR edge losses on the polished canal. Live GI needs RT geometry (no bake); on capable desktops enable GI reflections instead of SSR, then compare hybrid/full RT separately. Transmission lenses require conventional shadows; remove both Lens nodes with type 4 and enable virtual shadows on reverse-Z desktop for VSM. Check effective passes after each switch.

## Sky — Atmosphere: Transit at dawn

[Sky.pescene](Assets/Scenes/Sky.pescene) · Static

Static backlit lookout. Toggle fog off/on, then move start from 12 to 64 m. Compare matched angular crowns at 16/32/64/128/256 m left to right; inspect fading silhouettes, horizon and sheltered jambs for halos or haze before start. Raster distance fog uses the skybox, not volumetric occlusion, physical scattering or clouds.

## Cedar — Forest retreat: The Cedar House

[Cedar.pescene](Assets/Scenes/Cedar.pescene) · Play

Play for a 24-second return dolly across the living room. Watch the walnut fan, the fire and the moving light on the hearth.

## R01 — Culling: Processional colonnade

[R01.pescene](Assets/Scenes/R01.pescene) · Play

Play 360 updates across four staggered rows. Watch the two patterned banners and alternating crown colors at both frustum edges. Compare frustum off/on with Hi-Z off, then enable occlusion and repeat with instance batching off/on where exposed. No shaft should lose its crown or inherit a neighbor's finish. Shared rigid references only; use a skinned model separately for bone remapping.

## R02 — Shadow: Solstice Causeway

[R02.pescene](Assets/Scenes/R02.pescene) · Play

Desktop raster, fixed bounds off. Sight down the paired fins: dark crossbars approximate 10/20/30 m linear splits and the 40 m cutoff. Dolly forward; compare one vs four cascades and radius 0 vs 1 for seams, acne and detached feet (far fade expected). Play 8 s for the brass vane crossing the first split and cyan pool; local shadows require desktop reverse-Z.

## R03 — CullPhase1: Twin meridians

[R03.pescene](Assets/Scenes/R03.pescene) · Play

Play: center, right, left, 90 updates each. Compare first vs settled slit contents after each cut and after resizing. Toggle occlusion off for the single-phase reference; no previous bay should survive or flash empty. Inspect CullPhase1 in a GPU capture to distinguish partitioning from recovery.

## R04 — Depth: Diamond aperture

[R04.pescene](Assets/Scenes/R04.pescene) · Play

Static: compare single- and double-sided diamond masks against the solid center. Play toggles a tapered camera cutaway's wide end every 180 updates. Compare depth and color boundaries for phantom coverage; repeat in orthographic projection and with TAA. Occlusion starts off to isolate early depth.

## R05 — DepthPyramid: Horizon comb

[R05.pescene](Assets/Scenes/R05.pescene) · Static

Static 16:9. Resize to odd render extents (e.g. 1279 by 719), vary render scale and verify actual depth dimensions in capture. Compare edge rails and graded slots to occlusion off at identical size. Inspect each DepthPyramid mip for lost last-row/column reverse-Z minima; subpixel slots may undersample.

## R06 — OcclusionCulling: Sliding transit

[R06.pescene](Assets/Scenes/R06.pescene) · Play

Play 320 updates: hold the central slit, open beyond both amber marks, hold, then reenter. Compare the first exposed sphere, needle and base independently against occlusion off at the same update. No one-frame gaps. Inspect OcclusionCulling and late draws in capture; BVH traversal depends on backend and scene thresholds.

## R07 — DepthLate: Eclipse shutter

[R07.pescene](Assets/Scenes/R07.pescene) · Play

Play 360 updates. The dark shutter uncovers both diamond masks and the center panel at 90 and 270. Compare first exposed vs held depth with occlusion enabled and disabled; check DepthLate loads the existing lintels without filling holes. Repeat with visibility buffer on/off if available. Rigid only.

## R08 — GBufferOpaque: Assay furnace

[R08.pescene](Assets/Scenes/R08.pescene) · Static

Static opaque MRT chart. Inspect albedo, normals, SRM and emission before lighting: identical copper base, roughness .04 to 1 left to right, metal 0/.5/1 bottom to top. Rack lamps encode roughness in green and metal in blue. Orbit for smooth highlights and check for duplicated instance factors or leaking emission. Legacy mesh path only, not terrain or voxels.

## R09 — VoxelHiZ: Section eclipse

[R09.pescene](Assets/Scenes/R09.pescene) · Play

Desktop raster Play with voxel bindings. Wait for streaming and a real 4 by 4 block patch between cyan gauges. The shield alternates open/closed every 120 updates. Compare first exposed vs held frames with occlusion on/off after warmup. Verify VoxelHiZ after G-buffer in capture; an absent patch even with occlusion off means setup/streaming failed, not a culling result. No world save.

## R10 — SSAO: Porcelain Gauge

[R10.pescene](Assets/Scenes/R10.pescene) · Play

Raster, Android gated; keep the other AO off (GTAO takes priority). Compare SSAO off/on below the ivory row (contact to 96 cm gap, left to right). Increase radius then bias separately; look for floating halos and lost contact under the rolling silhouette. Play 8 s behind the tapered-width rail array; inspect thin edges for flicker or trails. Shadows are off to isolate occlusion.

## R11 — GTAO: Horizon Steps

[R11.pescene](Assets/Scenes/R11.pescene) · Play

Raster, Android gated; keep the other AO off (GTAO takes priority). Compare GTAO off/on along rising steps and finials. Change slices then steps in custom quality; watch for horizon banding and bleeding across the moving blade. Play 8 s behind the tapered-width rail array; inspect thin edges for flicker or trails. Shadows are off to isolate occlusion.

## R12 — ForwardPlusLightCulling: Chromatic Transit

[R12.pescene](Assets/Scenes/R12.pescene) · Play

Raster, Forward+ enabled. Compare static on/off at a non-16-aligned viewport: the middle overlaps 128 weak cyan points plus a strong amber 129th, flanked by sparse pools. Amber must survive overflow. Play 8 s to sweep it across the flutes; check for 16 px steps, clipped highlights and color jumps as tiles leave overflow. Point class only.

## R13 — LightOpaque: Nocturne Assay

[R13.pescene](Assets/Scenes/R13.pescene) · Play

Raster LightOpaque, bloom off. Play 8 s (bright at 0, dim at 4). Left to right: opaque alpha 1, opaque .05, night .05. Only the right tablet should suppress orange emission under bright light; none should reveal the brass backing. Compare dielectric/metal pairs below from polished to satin to matte for highlight breakup. Full ray tracing is not this pass.

## R14 — GlobalIllumination: Split Furnace

[R14.pescene](Assets/Scenes/R14.pescene) · Play

Live GI requires RT hardware; no PEGI bake. Compare GI Off/On behind the short returns, then toggle traced visibility. Look for indirect fill without cyan/amber crossing the full divider. Play (12 s) crosses 1-unit cells: watch for whole-room resets or radiance sliding with the camera. Distant datum forces scrolling; screen probes also contribute.

## R15 — GBufferTransparent: Reversing sextant

[R15.pescene](Assets/Scenes/R15.pescene) · Play

Static: read the fins through four staggered alpha/transmission filters. The outer overlaps have opposite near buckets; center is a second alpha-near pair. Play circles in 480 frames; compare frame 0 with 240 for reversed tint dominance, missing back faces or bucket-wide pops. Repeat in orthographic with width covering the bench; freeze culling facing the bench then unfreeze on return to check recovery. Legacy mesh sorting, not OIT or voxel water.

## R16 — LightTransparent: Tidal mirrors

[R16.pescene](Assets/Scenes/R16.pescene) · Static

Static: blended cyan left, exposed center, transmission right. Compare SSAO on/off around rib seams and ivory contact balls, then SSR off/on at each panel and polished floor. Background AO may show through but must not stamp a second dark silhouette on lit glass. Lower the camera to sweep beacon reflections across the floor; watch for black replacement edges. Screen-space, no off-screen guarantee.

## R17 — Lines: Transit recorder

[R17.pescene](Assets/Scenes/R17.pescene) · Play

Editor Play adds three open cyan strips behind the shutter and a closed amber cursor in front (240 updates per sweep cycle). Check the cursor stays continuous over the pivot, waves disappear under the shutter and no chord joins their ends. Compare native and 75% render scale at high DPI: inspect one-render-pixel strokes for dropouts, not constant physical width. Stop removes the traces; change the script frequency 3 to 5 and replay to check rebuilt strips without stale draws.

## R18 — RayTracing: Prism Exchange

[R18.pescene](Assets/Scenes/R18.pescene) · Play

RT hardware. Starts Hybrid (raster opaque, RT transparent); switch to Full RT then Raster. Compare the metal reference, transmitted grating and overlapping alpha veils against sky gaps. Play (12 s) exposes changing silhouettes; enable TAA for jitter. Check missing layers, black fringes or popping, not pixel parity between modes.

## R19 — RTDepthResolve: Focal Railway

[R19.pescene](Assets/Scenes/R19.pescene) · Static

Static, Full RT hardware required. Near cyan (3), sharp ivory (9), far amber (24 world units); compare DOF Off and Raster. In Editor turn on depth-aware AABBs or grid and check occlusion through the slits and against sky. Repeat with TAA at 75% scale and near plane 4 (cyan removed). Look for inverted focus, overlay bleed and jitter offsets; inspect RTDepthResolve in Full RT only.

## R20 — ParticleCompute: Ion census

[R20.pescene](Assets/Scenes/R20.pescene) · Play

Run simulation (Play), allow two seconds to fill. Left to right: sparse cyan 524288 slots, 257 dormant, 1025 active, 511 dormant, 96 rapid amber. Watch for ghosts in empty vents, stalls or lost tails across repeated lifetimes. With GPU capture check sparse schedule and indirect dispatch where supported; reduce first count to 8192 for direct comparison, then reload. Large pool needs GPU memory; density is statistical, not frame-identical.

## R21 — Particle: Solar sluice

[R21.pescene](Assets/Scenes/R21.pescene) · Play

Run simulation (Play) for several lifetimes. Follow soft sprites across tilted ivory baffles: behind should vanish, front should fade within 0.10 world units rather than cut hard. Cyan 1x, amber 5x and 16x: disable bloom to isolate cores, then compare HDR off for LDR fallback. Inspect Particle before bloom and compact draw in GPU capture where supported; don't expect sorted smoke.

## R22 — SSR: Tidal Gauge

[R22.pescene](Assets/Scenes/R22.pescene) · Play

Raster, High SSR. Compare Off and Low/Ultra on the thin gauges versus broad pylons and matte path. Play (12 s): outer lamps leave the frame before their mirror positions do. Screen-edge loss is expected; check for streaks, false hits across the path or detached bases while sources remain visible.

## R23 — FXAA: Inclination bridge

[R23.pescene](Assets/Scenes/R23.pescene) · Static

Static at native scale. Compare FXAA off/Low/Ultra with TAA off. Follow shallow wires end to end and compare thin vs broad fins from vertical through 45 degrees. Check stair steps, missing lines and softened bearing contours. Repeat at 75% spatial, then compare TAA alone against TAA plus FXAA for excess softening.

## R24 — Aabbs: Packing gauges

[R24.pescene](Assets/Scenes/R24.pescene) · Static

Static Editor, Scene Settings > Debug & Overlays: toggle Draw AABBs and Depth Aware. Behind the amber lip only the latter off should reveal hidden edges. Standard spans 2 x 3 x 1; the ball spans 1.5 on each axis. Yaw gauge at 45 degrees needs a world envelope of 2.121 x 3 x 2.121. Rotate it to 90 degrees (1 x 3 x 2), then stretch Skew blade locally and orbit to check all corners for clipping or stale bounds. Resize at 75% scale and check registration.

## R25 — TAA: Transit clock

[R25.pescene](Assets/Scenes/R25.pescene) · Play

Play 360 updates (6 s at 60 Hz), counting from zero. Compare brass ticks, cyan reveals and the moving amber line at 120 vs 164 (+44 held); check translation snap at 180, >30 degree history cuts at 300 and wrap, and first frame after resize for trails or black borders. Repeat TAA off/Low/Ultra at 100% and 75%, including odd output sizes. Keep CAS, FXAA, bloom and blur off until the final stack check.

## R26 — Sharpen: Copper engraving

[R26.pescene](Assets/Scenes/R26.pescene) · Static

Static. Compare CAS off, 0.25, 0.5 and 1 at native resolution. Inspect faint lower bars for lost contrast, flat tablet faces for amplified noise and engraved rims for light/dark halos. Repeat at 75% spatial, then 75% TAA after settling; check for one Sharpen pass after either resolve, then add FXAA to assess softness.

## R27 — Upsample: Diffraction stair

[R27.pescene](Assets/Scenes/R27.pescene) · Static

Static, TAA off. Verify internal vs display dimensions (66.7% render scale); compare Low bilinear, Medium Catmull-Rom, High Lanczos2 and Ultra edge-adaptive at 50%, 75% and odd output sizes. Look for lost slits, false bands, ringing around beads and broken diagonals. 100% is the equal-size control, not a filter test. TAA replaces this spatial path; vendor reconstruction is a future comparison only.

## R28 — Tonemap: Solar shutter

[R28.pescene](Assets/Scenes/R28.pescene) · Play

Static: disable auto exposure and sweep manual EV across the 17 doubling patches (center emission 0.18); inspect toe, shoulder and hue. Play with auto on: every 4 s a bright field cuts in/out (8 s loop). Darkening is limited to 3 EV/s and brightening to 1 EV/s. When the field disappears at 8 s the spheres can be dark. Compare the gray steps at 8.1, 9.1, 10.1 and 11.6 s of Play against 1 s. Look for steady recovery toward the reference without stalls or pumping. Scene HDR, not HDR display certification.

## R29 — ColorGrading: Chromatic sextant

[R29.pescene](Assets/Scenes/R29.pescene) · Static

Static analytic grade, not a LUT. Compare intensity zero with off, then sweep to full: check six hues at four energies for clipping and both neutral ladders for matching casts. For mask coverage supply a project black/white split texture, resize and clear it; inspect opposite edges for wrap and lingering grade.

## R30 — BloomBF: Knee comparator

[R30.pescene](Assets/Scenes/R30.pescene) · Play

Compare bloom off/Low across equal peak RGB rows (0.3?8, HDR knee near 0.6?1.4). Inspect BloomBF before Down2 for color shifts or sudden onset. Play 8 s at 1920 wide then odd width 1919: distinguish raster dropout of the subpixel needle from glow flicker; check clipped side lights for edge streaks.

## R31 — BloomH: Spectral orrery

[R31.pescene](Assets/Scenes/R31.pescene) · Static

Static BloomH is a resolve. Cycle Custom 2/3/4 levels and back at fixed strength, then sweep range. Check active downsamples in profiler and compare halo falloff against ticks under each color. Look for discontinuities, missing scales or stale colors after switching.

## R32 — BloomV: Null bridge

[R32.pescene](Assets/Scenes/R32.pescene) · Static

Static zero-strength reference. Capture bloom off and enabled at zero without moving; pixel-diff for identity including alpha in a GPU capture. Raise strength to 0.85: inspect BloomV additive composite for lost stripe detail or darkening under the upper emitters; lower bars are below threshold. Check profiler for any zero bypass.

## R33 — DOF: Three focal planes

[R33.pescene](Assets/Scenes/R33.pescene) · Play

Static centre focus at 6 m. Play racks centre to left (2 m), right (16 m), centre, 60 updates moving and 60 held per stop. Compare DOF off/Low/Ultra and f/1.2 vs f/8. Inspect dial ticks at each stop, distant star discs and the near filament crossing the left face for background leakage, cutouts or flicker.

## R34 — MotionBlur: Shutter viaduct

[R34.pescene](Assets/Scenes/R34.pescene) · Play

Play 360 updates: 180 fixed-camera with white runner and double-speed amber beacon, 120 pan with subjects held, 60 still. Compare blur off/Low/Ultra at matched frame rate. Check the white datum stays crisp during object motion, gate edges reject streaks, reversals clear and sky follows the pan without smearing crowns. Use a textured sky to judge sky interiors; a flat sky only shows boundaries. Repeat with TAA at 75%.

## R35 — Grid: Remote survey pier

[R35.pescene](Assets/Scenes/R35.pescene) · Static

Static Editor, Gizmos > Grid off/on. The brass ring marks (10000, 0, -10000); studs run at one-unit intervals toward amber +X, post pairs every four units along -Z. Strafe slowly through integer boundaries and lower the camera: check intersections stay pinned, the raised ivory crossing hides lines and the lower terrace does not. Compare native and 75% scale after resizing for shimmer or snapping near the far posts; finite grid edges are not missing geometry.

## R36 — SelectionOutline: Split aperture

[R36.pescene](Assets/Scenes/R36.pescene) · Static

Static Editor: select Outer iris in Hierarchy, then Inner iris and Leaf 1 separately. In Scene Settings > Debug & Overlays toggle Selection Outline and compare Thickness 1, 2.5 and 5 px. Check both rims, the Eclipse bar overlap and gaps of .01/.025/.05/.1/.2 units between leaves; a halo may bridge a tiny gap but must not trace a neighbor's far edge. Deselect to clear. At high DPI compare native and 75% render scale at fixed viewport size, then resize: count display pixels along a straight edge and check the outline tracks the selected ID. Switch present mode if supported and check alignment again.

## R37 — ScreenProbes: Parallax Loom

[R37.pescene](Assets/Scenes/R37.pescene) · Play

RT hardware, raster + live GI. Play (12 s) uncovers the ivory keys through narrow and wide reeds. Compare Screen Probes Low/Medium/High/Ultra (32/24/16/8 render px) at fixed resolution. Look for lingering dark stripes, wrong-side tint and grid shimmer on newly exposed curves; GI Off removes both probe paths, not just screen probes.

## R38 — Reflections: Mercury Spectrum

[R38.pescene](Assets/Scenes/R38.pescene) · Play

RT hardware, raster + GI. Left to right roughness .04/.20/.29/.30/.32/.35/.38/.40/.41/.50/.76. Check the overhead cyan reflection fading through .30?.40 without seams beyond panel gaps. Play (12 s): amber posts enter direct view; check ghosting. Disable RT Reflections for SSR (offscreen losses expected); compare Custom distances 3 vs 20 units and reconstruction tiers.

## R39 — VisibilityDebug: Vernier eclipse

[R39.pescene](Assets/Scenes/R39.pescene) · Static

Desktop OpenPBR requires fragment barycentrics, compute quad derivatives and seven color attachments. Static, debug on. Capture rt:visibility_debug at native resolution, not the lit viewport. On blue=255 pixels check alpha=255, red >=100 and count green >1 (target <=0.1%, max 16) using 8-bit channels. Inspect wire crossings and lens silhouettes at half scale too; disable openpbr_debug and verify VisibilityDebug leaves the profiler.

## R40 — MaterialThin: Diffraction fan

[R40.pescene](Assets/Scenes/R40.pescene) · Static

Desktop OpenPBR requires fragment barycentrics, compute quad derivatives and seven color attachments. Static. Inspect MaterialThin albedo, normals and SRM at the center vane, grazing outer pair and overlapping tips. Compare render scale 1 and .5; watch the diagonal threads for mip seams, wrong normals or pivot bleed. Disable OpenPBR for legacy control, not exact texture parity.

## R41 — MaterialShade: Enamel triptych

[R41.pescene](Assets/Scenes/R41.pescene) · Static

Desktop OpenPBR requires fragment barycentrics, compute quad derivatives and seven color attachments. Static. Compare pearl dielectric, image-driven weave and rough bronze on matching convex and concave surfaces. Orbit the crowns with MaterialShade active, then disable OpenPBR for legacy comparison. Look for stale textures, exchanged material IDs or discontinuous reflections. Two constant finishes may share a shader; three columns do not imply three compiled variants.

## R42 — OpenPBRSkinning: Tidal loom

[R42.pescene](Assets/Scenes/R42.pescene) · Play

Desktop OpenPBR requires fragment barycentrics, compute quad derivatives and seven color attachments. Play to spawn three 24-joint strips; 240 updates per cycle. Top OpenPBR and bottom legacy should bend together against the amber gauges; center OpenPBR stays at rest. Inspect motion vectors at reversals and rest crossings, then pan offscreen and back. Watch for frozen poses, detached shadows or motion on the center strip. Disable OpenPBR for the fallback comparison.

## R43 — OpenPBRForward: Chromatic orrery

[R43.pescene](Assets/Scenes/R43.pescene) · Play

Static: three overlapping MaterialX opacity shells (52/38/14%), legacy transmission left and OpenPBR transmission right. Requires PE's generated PeOpenPBRDefault module; verify OpenPBRForward draws in a GPU capture. Count the 480-frame orbit after the material build panel clears. At frame 222 compare the cyan floor highlight with shadows on/off, then with Opacity 0 casting disabled, before attributing steps to reflections. Compare TAA off/on for trails at the faint rim and OpenPBR off for legacy shading. Inspect center order after half a turn, also in orthographic. Sorting is per mesh, not per intersecting surface; legacy and forward are separate passes, not one globally sorted list.

## R44 — ProbeGizmos: Irradiance Stair

[R44.pescene](Assets/Scenes/R44.pescene) · Static

Static Editor, RT hardware + live GI. Manually toggle Gizmos > GI Probes and Screen Probes separately, then together (editor flags, not scene settings). Check world lattice versus surface samples, colored ends, occlusion at piers and step edges. Move sideways, then repeat in orthographic with a negative near plane; watch for detached or incorrectly hidden spheres. Turn both overlays off afterward.

## R45 — ClusterVisResolve: Transit orrery

[R45.pescene](Assets/Scenes/R45.pescene) · Static

Desktop OpenPBR requires fragment barycentrics, compute quad derivatives and seven color attachments. Static desktop native profile. ClusterVisResolve itself needs barycentrics and seven attachments. Inspect visibility IDs on the plain rings and planets versus the two MaterialX rings routed to MaterialThin. Direct shading and mesh shaders start off. Toggle clusters off for reference, then raise cluster_error_pixels from .1 to 8 and dolly past the crossings. Check depth ownership, missing arcs and UV jumps; inspect cluster debug colors separately. No streamed-page fixture.

## R46 — VirtualShadowMap: Eclipse Court

[R46.pescene](Assets/Scenes/R46.pescene) · Play

Use desktop reverse-Z raster, fixed bounds off; confirm VirtualShadowMap rather than Shadow in the pass list (Web/forward depth fall back without local coverage). Play 8 s: the shutter uncovers four point-lit dials under the sun. Strafe past the teeth to request new pages; compare VSM off for stale silhouettes, missing spokes, cube seams or flashing blocks.

## R47 — BloomDown2: Diffraction comb

[R47.pescene](Assets/Scenes/R47.pescene) · Static

Static Low. Compare off then inspect BloomBF and BloomDown2 in a GPU capture: horizontal, diagonal and vertical frequency sweeps should soften without false bands. Resize through odd widths. Down2 is mandatory with bloom; Medium adds Down3, not a Down2 bypass.

## R48 — BloomDown3: Binary meridian

[R48.pescene](Assets/Scenes/R48.pescene) · Static

Static: compare Low and Medium at fixed range; confirm BloomDown3 appears in the profiler. Check where cyan and amber skirts merge as spacing doubles left to right, comparing both axes for asymmetric bleed or a shifted center. High adds a fourth scale.

## R49 — BloomDown4: Eclipse basin

[R49.pescene](Assets/Scenes/R49.pescene) · Static

Static: compare Medium to High, confirming BloomDown4 in profiler. Inspect the long amber tail into the dark disc against isolated cyan points. Shrink to a tiny odd viewport; check the upper strip for wrap, block seams or missing output. Ultra also uses four levels.
