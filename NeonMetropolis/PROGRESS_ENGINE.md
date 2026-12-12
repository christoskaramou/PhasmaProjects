# InstanceField Engine Progress

Updated: 2026-12-03

## Implemented Files (PhasmaEngine)

### New C++ & Lua Bindings
- `Phasma/Runtime/Code/Scene/InstanceField.h`
- `Phasma/Runtime/Code/Scene/InstanceField.cpp`
- `Phasma/Runtime/Code/Script/Bindings/Scene/InstanceFieldBindings.cpp`

### New Shaders & PassInfo
- `Phasma/Runtime/RuntimeAssets/Shaders/Field/InstanceField.hlsl`
- `Phasma/Runtime/RuntimeAssets/Shaders/Field/InstanceGBufferVS.hlsl`
- `Phasma/Runtime/RuntimeAssets/Shaders/Field/InstanceGBufferPS.hlsl`
- `Phasma/Runtime/RuntimeAssets/Shaders/Field/InstanceShadowVS.hlsl`
- `Phasma/Runtime/RuntimeAssets/Shaders/Field/instance_gbuffer.passinfo`

### Modified Engine Integration
- `Phasma/Runtime/Code/Scene/Scene.h`: forward-declared `InstanceField`, added `GetInstanceField()`, `EnsureInstanceField()`, `RegisterExternalTexture(path, srgb)`, `RegisterExternalImage(handle, srgb)`, and `m_instanceField`.
- `Phasma/Runtime/Code/Scene/Scene.cpp`: destroys `m_instanceField` in `Scene::~Scene()`.
- `Phasma/Runtime/Code/Scene/SceneBuffers.cpp`: added `Scene::EnsureInstanceField()`, `Scene::RegisterExternalImage()`, `Scene::RegisterExternalTexture()` (updates `m_imageStore` + `UpdateImageViews()` without geometry rebuilds), and calls `m_instanceField->RecordUploads(cmd)` in `RecordPendingInstanceUploads(cmd)`.
- `Phasma/Runtime/Code/Scene/SceneSerializer.cpp`: clears `m_instanceField` in `NewScene()` and `LoadSceneApply()` alongside `m_imageStore.clear()` so stale bindless texture indices cannot survive scene changes.
- `Phasma/Runtime/Code/RenderPasses/GbufferPass.h` & `.cpp`: added `m_instancePassInfo` / `m_instancePassAsset` (`Shaders/Field/instance_gbuffer.passinfo`), included in `GetPassInfos()` & `Destroy()`, bound per-frame uniforms, instance buffer, archetype material buffer, sampler, and scene `pe_textures[]` table, and recorded visible cell draws (`DrawIndexed` with `baseInstance` push constant). Also guarded `GetMeshCount() == 0` so `InstanceField` still renders if regular mesh count is zero.
- `Phasma/Runtime/Code/RenderPasses/ShadowPass.h` & `.cpp`: added `m_instancePassInfo` (`Shaders/Field/InstanceShadowVS.hlsl`), included in `GetPassInfos()`, `Destroy()`, and `Resize()`, and rendered shadow-casting cells within `m_shadowDistance` at LOD2 per cascade. Also guarded `meshCount == 0` so `InstanceField` still casts shadows if regular mesh count is zero.

## Architecture Notes & Gotchas
- **ArchetypeMaterialGpu (32 B) + InstanceGpu (48 B):** Used `StructuredBuffer<ArchetypeMaterialGpu>` indexed by `archetypeId` for full 32-bit `pe_textures[]` bindless indices (`albedoIdx`, `normalIdx`, `mrIdx`, `emissiveIdx`) and `(windowScaleX, windowScaleY, baseRoughness, baseMetallic)`.
- **Shadow Vertex Stream (12 B):** Kept a dedicated 12-byte `vec3` position-only shadow vertex buffer (`m_shadowVertexBuffer`) alongside the 48-byte `InstanceVertex` buffer (`m_vertexBuffer`) so DX12 and Vulkan input-layout reflection always derive the exact 12-byte stride for `InstanceShadowVS.hlsl` without dead-attribute stripping mismatches.
- **LOD Generation:** `RegisterPemesh` bakes node local-to-world matrices into static `InstanceVertex` streams and runs `meshopt_simplify` for LOD1 (~35%) and LOD2 (~12%) when `indexCount > 180` (reusing previous LOD otherwise).
- **Parallax Windows:** `InstanceGBufferPS.hlsl` implements `fwidth` anti-aliased mullions + 3D virtual room raycast (`windowMode` 1 = masonry/deco, 2 = glass curtain wall) with deterministic room hash, blinds, Fresnel, and smooth distance fade.
- **Lua API (`instance_field`):** `clear`, `register_pemesh`, `set_dist_range`, `set_lod_distances`, `set_casts_shadows`, `set_shadow_distance`, `set_enabled`, `set_cell_instances` (stride 10 via `lua_rawgeti`), `remove_cell`, `stats`.

## Verification
- `clang-format -i` ran cleanly on all 11 created/modified `.h` and `.cpp` files.
- `cmake --build C:\Users\Christos\repos\PhasmaEngine\build-ninja-physics --config Release --target PhasmaPlayer` (with VS 2026 `vcvars64.bat`) succeeded with exit code 0, zero warnings, zero errors (`PhasmaRuntime.lib`, `PhasmaGame.dll`, `PhasmaCook.exe`, `PhasmaPlayer.exe` linked cleanly).
- Confirmed all 5 shader/passinfo files copied to `build-ninja-physics\Release\RuntimeAssets\Shaders\Field\`.
- Compiled `InstanceGBufferVS.hlsl`, `InstanceGBufferPS.hlsl` (`GBUFFER_VISIBILITY=1` and `GBUFFER_NO_VELOCITY=1`), and `InstanceShadowVS.hlsl` with `dxc.exe -spirv -fspv-target-env=vulkan1.3 -T {vs,ps}_6_6` with zero errors/warnings.
- Runtime execution in a live NeonMetropolis Lua scene and DX12 runtime validation remain to be exercised once Lua city scripts invoke `instance_field`.
