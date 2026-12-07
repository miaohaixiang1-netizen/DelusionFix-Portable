# DelusionFix

Community bug-fix patches, 8 GB low-VRAM optimizations, and a standalone GPU launch fixer for **larp** (GPL-3.0-or-later).

> [!IMPORTANT]
> **Game files are not included.** Supply your own game folder containing `game_scarlett_master.exe`. `configure.cmd` offers to download missing Microsoft Agility SDK and SDL3 runtimes, plus optional NVIDIA DLSS/Streamline and AMD FSR, from their publishers.

---

> [!TIP]
> **Latest release — [`v1.6.0`](https://github.com/DelusionalWizard/DelusionFix/releases/tag/v1.6.0):** Includes the DelusionUMFIX VRAM address table, optional Skodar DLSS Frame Generation, and CNF fixes for texture streaming, rendering, audio, and input. See [what changed](#new-in-v160) and [how to upgrade](#upgrading-to-v160).

> [!NOTE]
> The new runtime passed automated tests and native D3D12 checks. In-game performance, long-session VRAM use, and the [camera-pan stutter report #23](https://github.com/DelusionalWizard/DelusionFix/issues/23) still need matched gameplay tests.

## Which Download Should I Use?

Download the portable Windows packages from **[Releases](https://github.com/DelusionalWizard/DelusionFix/releases/latest)**, or clone the repo and run `.\build.cmd` to build into `dist\` from [`template/`](template/):

| File | Best For | What It Includes |
| :--- | :--- | :--- |
| **`DelusionFix8GB.zip`** | **8 GB GPUs** (RTX 3060 Ti / 3070 / 4060, RX 6600 / 7600, etc.) | Same runtime, with `1920x1080` preset in `options.ini`. Use `series-s.cmd`; the tighter memory limits activate below a `10 GiB` GPU budget. Bundles `LarpGpuFixer.exe`. |
| **`DelusionFix.zip`** | **10 GB+ GPUs** | Full runtime with resolution left at the game's default, including 12 GB alias-pool sharing, shader warmup, upscaler support and controller fixes. Bundles `LarpGpuFixer.exe`. |
| **`LarpGpuFixer.exe`** | Quick standalone GPU / launch repair | Same tool bundled inside both zips. Diagnoses `-1073740791` / `0x887A0004`, forces Windows High-Performance GPU (fixes Intel iGPU crashes on laptops), verifies `bin\` files, and applies NVIDIA shader heap settings. |

`.\build.ps1 -NativeCpu` builds a local test package tuned for the build machine's CPU. Use the default build command for packages that need to run on other CPUs.

---

## Requirements

- **OS:** Windows 10 (`22H2+`) or Windows 11 (64-bit)
- **GPU:** DirectX 12 GPU supporting **Enhanced Barriers** (`D3D12_OPTIONS12`) with up-to-date drivers (WDDM `3.1+`)
- **Game files:** Your own folder containing `game_scarlett_master.exe`

---

## Step-by-Step Installation

### 1. Extract the Archive
1. Download **`DelusionFix8GB.zip`** (for 8 GB cards) or **`DelusionFix.zip`** (for 10 GB+ cards) from **[Releases](https://github.com/DelusionalWizard/DelusionFix/releases)**.
2. Extract **all** files into a clean folder on your PC (for example, `C:\Games\DelusionFix`).
   - Do **not** run `.cmd` files directly from inside the `.zip` preview window.
   - Make sure your antivirus does not delete or quarantine files inside `bin\` (`larp.exe`, `SDL3.dll`, `D3D12\D3D12Core.dll`).

### 2. Run `configure.cmd` (First-Time Setup)
Double-click **`configure.cmd`** and follow the prompts:
1. **Game Folder:** Enter or paste the full path to the folder containing `game_scarlett_master.exe`.
2. **Resolution:** Choose the render resolution (or leave `default`). On 8 GB GPUs, `1920x1080` is strongly recommended.
3. **Add-ons / Licenses:** Choose `none`, `all`, `ultimate`, or `vcp` (comma-separated).
4. **Runtime downloads:** Accept the Microsoft Agility SDK and SDL3 offers if those files are missing. Setup verifies the downloaded archives before installing the DLLs.
5. **Optional Upscalers / Frame Gen:** Confirm downloading from official GitHub repos if you want them:
   - **DLSS** (`bin\dlss`, ~59 MB) — Upscaling on NVIDIA RTX cards
   - **Streamline 2.14.16** (`bin\streamline`) — DLSS Frame Generation on RTX 40/50 cards, including the optional Skodar generator
   - **FSR** (`bin\fsr`, ~84 MB) — Upscaling and Frame Generation on any GPU
6. **Optional NVIDIA stability workaround:** If the driver profile still uses the default 512 MiB shader heap, `configure.cmd` offers to set 2048 MiB. This can help with `0x887A0005` device-removed errors. Skip it if the game is stable or the heap is already set. You can check the current value with `bin\larp.exe nv-profile` without administrator rights.

You can re-run `configure.cmd` anytime to change resolution/licenses or download any upscaler you skipped. Use `configure.cmd -GameDir D:\Path\To\Game` to switch game folders.

### 3. Run `LarpGpuFixer.exe` If You Have Launch Problems
Double-click **`LarpGpuFixer.exe`** inside your extracted `DelusionFix` folder (or drag-and-drop your `DelusionFix` folder onto `LarpGpuFixer.exe` if run from elsewhere). It automatically:
1. Unblocks Windows `Zone.Identifier` flags on downloaded files and checks that `bin\larp.exe`, `bin\SDL3.dll`, and `bin\D3D12\D3D12Core.dll` exist.
2. Forces Windows **High-Performance GPU** (`GpuPreference=2`) for `larp.exe`, `larp-switch.exe` (if present), and `game_scarlett_master.exe` so hybrid laptops do not launch on Intel integrated graphics.
3. Probes every GPU adapter for `D3D12` Enhanced Barriers support and reports any driver/OS blockers.
4. Checks the NVIDIA shader-heap profile and keeps an existing larger value. Where the workaround is missing, it can apply the profile setting (`nv-profile` / `nvprofile`).

*(Tip: Pass `--no-pause` when scripting `LarpGpuFixer.exe "C:\Games\DelusionFix" --no-pause`.)*

### 4. Launch the Game
- **Recommended for 8 GB GPUs:** Double-click **`series-s.cmd`** (lower console memory targets).
- **For higher-VRAM GPUs:** Double-click **`series-x.cmd`**.
- **Keep intro video:** Launch via `series-x.cmd -Intro` or `series-s.cmd -Intro`.

> [!NOTE]
> Translated shaders are saved into `cache\` on the first few runs, so initial loading screens will take longer until your shader cache builds up.

---

## Controls & In-Game Menus

- **Controllers:** Xbox controllers, DualShock 4, and DualSense work over USB or Bluetooth.
- **Mouse & Keyboard:** The game uses your existing `controls.ini` first, then the packaged `bindings.ini` beside `options.ini`. Set `LARP_CONTROLS=pad` for controller-only.
  - **Gameplay:** `WASD` move, Left Click shoots, Right Click aims, and `Shift` sprints with the packaged bindings. On the supported Xbox build, default mouse aim uses direct raw input; the weapon wheel still uses the mouse as a stick. Set `LARP_MOUSE_CAMERA=stick` if you prefer stick look.
  - **Menus & Map:** Hover selects, Left Click = `A`, Right Click = Back, Scroll Wheel scrolls/zooms, drag to pan map, click to set waypoint.
  - Edit the active bindings file or use **F10 → Controls**. New bindings take effect immediately. Key icons refresh when the game reloads them; a screen already loaded may need to be reopened or the game restarted.
- **In-Game Overlays:**
  - **`F9`** — Performance panel (FPS, frametime, VRAM usage)
   - **`F10`** — Graphics settings menu (DLSS / FSR upscaler, quality mode, sharpening, Frame Generation, NVIDIA Reflex). Saved automatically in `data\`. *(Render resolution is controlled only at launch via `options.ini`.)*

### Skodar DLSS Frame Generation

For RTX 40/50 cards with Windows hardware-accelerated GPU scheduling enabled, install Streamline and DLSS through `configure.cmd`. Select **Skodar** under **F10 → Frame generator**, choose a frame-generation multiplier, and restart. To go back, select **DLSS** and restart again. You can also set `LARP_FRAME_GENERATOR=skodar` before launch.

---

## Configuration (`options.ini` & Environment Variables)

`options.ini` is read on every launch and can be edited in Notepad:

```ini
game_dir = D:\Path\To\Game
frame_rate = 60        ; 30, 40, 60, custom integer (1-1000), or uncapped (overrides F10 cap)
resolution = default   ; default, 3840x2160, 2560x1440, 1920x1080, 1664x936, 1280x720
stream_budget = default; default, or lower MB (e.g. 2000-3000) to reduce VRAM pressure
licenses = none        ; none, all, ultimate, vcp
warm = all             ; all (precompile at menu up front), used (fast first boot), off
```

### Optional Environment Variables (Advanced)
- `LARP_STAGED_MEMORY_DIRECTORY` — `auto` (default) uses a CPU-mapped VRAM address table when available and otherwise stages it into device-local VRAM. `1` forces staged VRAM; `0` uses the previous path, which can fall back to system RAM.
- `LARP_EVEN_PACING=1` spaces out game frame starts after a late frame. `LARP_REFLEX_LIMIT=1` separately lets NVIDIA Reflex apply the active frame cap. Both are off by default; try one at a time.
- `LARP_RECORD_SIDE=1` and `LARP_SEND_AS_PREPARED=1` are optional thread-placement and early-submission experiments. Early submission stays off when the staged address table is active.
- `LARP_PIPELINE_WORKERS` *(or `LARP_PRELOAD_THREADS`)* — Set `1`–`32` (or `low` / `medium` / `high` / `max`) before launching to override shader/PSO compiler worker threads (defaults to capped `2`–`6` on AMD GPUs).
- `LARP_PIPELINE_WAIT_MS` — Per-frame wait budget in milliseconds for graphics pipeline compilation (e.g., `8`) to reduce mid-drive hitches (`LARP_PIPELINE_DROP_GRACE_MS` defaults to `2500` ms).
- `LARP_VIEW_SHAPES` — `report` logs transient descriptor demand and permanent shape counts; `1` uses reusable descriptor slots for transient placed buffer views. Off by default. Compare a long drive with the same save and settings; `expired` should stay zero.
- `LARP_DENORMALS` — Set `keep` to disable automatic MXCSR FTZ/DAZ denormal flushing on title/XMA threads (flushed by default to prevent 20–30 min CPU climbs & audio crackling).
- `LARP_SCOPED_COPY_BARRIER` — Set `1` to opt into scoped global barriers on buffer-only copies without draining `RENDER_TARGET` / `DEPTH_STENCIL` work (`0` by default).
- `LARP_LOW_VRAM` — Set `1` to force low-VRAM mode on larger GPUs or `0` to disable automatic `< 10 GiB` detection.
- `LARP_CONTROLS` / `LARP_PROMPTS` / `LARP_DS_TRIGGERS` / `LARP_HDR` / `LARP_EXPOSURE` — See [`larp-src/docs/environment-variables.md`](larp-src/docs/environment-variables.md) for the full list.
- `LARP_LOG` — Custom `tracing` filter (default logs to `logs\play.log`).

### Precompile recorded pipelines

After playing once to build a pipeline catalog, close the game. From PowerShell in the package folder, run:

```powershell
$env:LARP_CACHE_DIR = Join-Path $PWD 'cache'
.\bin\larp.exe precompile
```

Add `--used-only` to keep recorded compute pipelines and graphics pipelines previously drawn. This warms the recorded catalog for the current GPU and driver; scenes it hasn't seen can still need compilation during play.

---

## Troubleshooting

### Exits immediately after `series-s.cmd` / `series-x.cmd` (`-1073740791` / `0x887A0004`)
- Run **`LarpGpuFixer.exe`** — on laptops/desktops with an Intel iGPU + dedicated GPU, Windows often picks the iGPU by default, causing a fatal D3D12 swapchain/Enhanced Barriers crash (`-1073740791` / `0x887A0004`).
- Make sure `bin\D3D12\D3D12Core.dll` and `bin\SDL3.dll` were not quarantined by antivirus software.
- Update your GPU driver and ensure Windows 10 is on `22H2+` (or Windows 11).

### Stuttering or Out-of-VRAM Crashes on 8 GB GPUs
- Use **`DelusionFix8GB.zip`** and launch with **`series-s.cmd`**.
- Set `resolution = 1920x1080` (or `1664x936`) in `options.ini`.
- Lower `stream_budget` in `options.ini` (for example `2500` or `2000`).
- Enable **DLSS** or **FSR** in the `F10` menu and keep Frame Generation off if VRAM is near 100% in `F9`.

### Owned Ultimate Edition or Vice City Pack content missing
- v1.5.1 restores the add-on check that earlier builds ignored. Run `configure.cmd` and select the add-ons you own on your Xbox account. For Ultimate Edition, the corresponding `options.ini` setting is `licenses = ultimate`.
- This check runs at launch and is separate from your save. Keep your existing save files; you do not need to import them again.

### Blocky / Square Shadows (Sun or Interiors)
- **Sun shadows:** Set `rt_directional_shadows = high` in `F10` or `data\<hash>\settings.ini`, then restart the game. Another workaround is `rt_directional_shadows = low`, `directional_screen_space_shadow_quality = 0`, and `shadow_soft_shadows = low`.
- **Lamps and headlights:** If square shadows remain with local-light shadows above **Low**, try `rt_local_shadows = low`.
- **Blocks that return after restarting:** `v1.5.2` fixes the Windows NVIDIA static-sampler cache ordering issue. For a warm-restart comparison, leave `LARP_SKIP_STATIC_SAMPLER_PSO_BLOBS` unset so the build can use its newly compiled pipeline blobs.

### Upgrading to v1.6.0

**Extract into a new folder** so the previous install stays available for comparison or rollback. Shader rules changed in this release, so expect some recompilation. Use a clean shader rebuild if you're comparing versions or troubleshooting rendering.

1. Close DelusionFix and extract `v1.6.0`.
2. Copy your existing `data\` (saves and in-game settings), `options.ini`, and custom controls or bindings. If you want a clean rebuild, leave the old `cache\` in the previous install.
3. Run `configure.cmd` if setup or runtime dependencies are needed. Start the game and let shader compilation finish.

For Skodar, use the Streamline 2.14.16 files from `configure.cmd` rather than copying an older Streamline folder. To keep the recorded catalog but rebuild its compiled cache, move `cache\shaders` and `cache\pipelines\blobs-*` aside while the game is closed. Keep `data\` and the rest of `cache\pipelines`.

### Reporting Issues
Include **`logs\play.log`** (rename to **`play.txt`** or zip it—or run `bin\larp.exe zip-logs` to create a username-stripped archive) and the output of **`LarpGpuFixer.exe`** when reporting crashes.
For pacing reports, include the active frame-generation backend, multiplier, frame cap, and Series profile. Copy the log before restarting; each launch replaces it.

---

## Antivirus / VirusTotal Note

Unsigned, freshly compiled Windows binaries (`LarpGpuFixer.exe`, `larp.exe`) bundled inside `.zip` archives alongside `.cmd` launcher scripts (`configure.cmd`, `series-s.cmd`, `series-x.cmd`) can trigger generic heuristic false positives on several VirusTotal engines that share the same heuristic signature:

- **BitDefender / Arcabit / Emsisoft / eScan / GData / VIPRE:** `CMD:Heur.BZC.PZQ.Boxter.1174.60028F06` *(shared BitDefender archive/script heuristic)*
- **Bkav Pro:** `W32.Malware.94DD328`
- **CTX:** `Zip.unknown.boxter`

The complete Rust source code for both `larp-src/` and `larp-gpu-fixer/` is included in this repository so you can inspect everything or compile from source yourself.

---

## Summary of Fixes Included

### New in v1.6.0

- **VRAM and streaming:** DelusionUMFIX puts the 16 MiB GPU address table in CPU-mapped or staged VRAM. The runtime also caps retained mip textures based on the GPU budget, releases spare texture heaps under pressure, and discards queued uploads for freed geometry. The NVIDIA driver shader-cache trim now also handles late mappings and system-RAM pressure.
- **DLSS and presentation:** Added the restart-only Skodar Frame Generation option, fixed DLSS history reset after missed evaluations, and made Streamline recovery ignore deliberate background throttling. Even Frame Starts and the Reflex limiter are independent opt-ins.
- **Texture and shader processing:** Added runtime-detected AVX2 BCPack decoding with a scalar fallback, offline pipeline warmup, and shader translation fixes for selected local-light passes. Corrected shallow-water clears, default soft shadows, and the broken zero-motion-blur path. The alternate tiled-shadow translation is opt-in.
- **Audio, controls, and video:** Reassembles XMA audio frames split across input buffers, orders DSP work per stream, and adds gain and reverb controls. A held stick no longer repeatedly takes control from the keyboard, and skipping the intro no longer skips later movies.
- **Advanced controls:** Optional recording-thread placement, early command-list submission, GPU wait diagnostics, and record-set and watchdog guards. See the [environment-variable reference](larp-src/docs/environment-variables.md).

See the [CNF integration notes](larp-src/docs/cnf-integration.md) for the full port list and credits. The revised CNF water-tile and local-light replacement shaders were absent from the supplied source archive. This release keeps the DelusionFix launcher, settings, and bindings.

### New in v1.5.2
- **CPU overhead:** Searches already-queried write-watch ranges by address and processes only dirty spans in guarded views. Avoids repeated scans during descriptor retirement, keeps the streaming allocator's pending-block storage, and avoids allocation for shader replacement lookups.
- **Graphics submission and presentation:** Removes temporary submission allocations, skips re-indexing unchanged descriptor picks and deduplicates identical global barriers. The two graphics-heap upload paths share one drain. A scaled video plane and compatible UI overlay can be composited in one draw.
- **Windows NVIDIA shadow cache ([upstream #1858](https://github.com/larpcity/larp/pull/1858)):** Initializes the title's static samplers in a fixed order and gives their affected pipeline blobs new cache keys. Expect a one-time rebuild of those pipelines; subsequent launches can reuse the new blobs.
- **Wave32 lighting and reflections ([upstream #1691](https://github.com/larpcity/larp/pull/1691)):** Ports the reflection, probe and shadow-mask shader rules and preserves the title's default TAA value with external upscalers.
- **Shader startup and frame pacing:** Backports the applicable branch-region and boolean construction improvements from [#1769](https://github.com/larpcity/larp/pull/1769), defers warmup of previously drawn graphics pipelines until render phases exist, and leaves time for the real frame to present after a late frame-generation batch. Known bake pipelines are made on demand by default.
- **Audio and profiling:** `LARP_DSP_CONVOLUTION=0` bypasses convolution reverb for troubleshooting. `LARP_COPY_TIMINGS=1` shows CPU upload timing; `LARP_CARD_TIMES=1` includes separate GPU time for upscalers and frame-generation input copies ([#1135](https://github.com/larpcity/larp/pull/1135)).
- **Pipeline writes:** Caps queued compiled blobs to 128 MiB and 1,024 jobs; skips an optional cache write instead of blocking gameplay at the limit. If the native adapter identity is unavailable, blobs are no longer cached in RAM.
- **Descriptors and CPU views:** Stops retaining outdated heap snapshots, returns exited recording threads' unused staging slots, retires temporary readback layouts on destruction, and reuses identical sampler image refills.
- **Opt-in experiments:** `LARP_MEMORY_EXPERIMENT=1` tests idle reclamation of cache-only pipelines, shaders and eligible rebuildable textures. `LARP_HEAP_COPY_COMPACT=1` tests skipping overwritten bytes in upload batches.
- **Compiler crash recovery:** The compiler guard logs and quarantines bad shaders as before; after four abandoned workers in a session it exits instead of continuing to pile up blocked threads.

### New in v1.5.1
- **Owned add-ons:** Restored the per-add-on check for Ultimate Edition and Vice City Pack. Saves are unchanged.
- **Input:** Fixed the packaged bindings fallback and stale keyboard icons on reloaded screens. Direct mouse aim is now the default on the known game build, with a right-stick fallback.

### New in v1.5.0
- **Long sessions:** Adapted CNF extras' `VIEW_SHAPES` design to keep eligible per-frame buffer views out of the permanent shape table. Diagnostic counters show recycled names, ordinary-table fallbacks and expired records. Retired GPU buffers are released at normal priority, and kept mip textures have local cache ceilings.
- **Setup:** `configure.cmd` detects missing Agility SDK and SDL3 DLLs in source builds and offers to install version-pinned downloads ([#19](https://github.com/DelusionalWizard/DelusionFix/issues/19)).
- **Shadows:** Corrected integer tile-list bindings in the sun cascade and ported lane-pair translation for the local-light checkerboard shader. The opt-in Windows NVIDIA cache workaround targets shadows that return on a second launch.
- **Audio and display:** Pre-sized XMA voice buffers for their decode lead ([#17](https://github.com/DelusionalWizard/DelusionFix/pull/17)) and recreated the swap chain if the title destroys its window.

### New in v1.4.0 (Long-Session Stutter, Memory Decay, & Anti-Hitch Overhaul)
- **Eliminated 5-Second Periodic Stalls & Unbounded RAM Growth ([host.rs](larp-src/crates/larp-gpu/src/host.rs), [shadow.rs](larp-src/crates/larp-gpu/src/shadow.rs), [staging.rs](larp-src/crates/larp-gpu/src/staging.rs), [heapfeed.rs](larp-src/crates/larp-gpu/src/heapfeed.rs)):** Removed blocking `settle(WHY_SYNC)` GPU drains from `host::sweep` (`settle_for_suspend` kept for app suspend/resume), bounded `shadow.rs` `SNAPSHOT_POOL_KEPT` at `64 MiB` with out-of-lock freeing, added runtime-detected AVX2 diffing (`changed_runs_avx2`), added idle staging upload trimming (`Staging::trim`, `IDLE_MS = 5_000`), contiguous `Staging::try_extend` coalescing + `overlaps_own` `partition_point` fast path (`heapfeed.rs`), identical copy-span deduplication, `merge_release_ranges` coalescing, and `LARP_HOST_RAM_FLOOR_MB` (`2048 MiB`) pressure trimming.
- **Shadow Copy Slabs, Heap Ahead, & Buffer Ahead ([copyslab.rs](larp-src/crates/larp-gpu/src/copyslab.rs), [heaps.rs](larp-src/crates/larp-gpu/src/heaps.rs), [bufahead.rs](larp-src/crates/larp-gpu/src/bufahead.rs)):** Added pre-pooled `< 1 MiB` copy slabs + `LARP_ONE_MAKER` deduplication (`256 MiB` card cap on 8–12 GB GPUs), background `128 MiB` heap pre-allocation (`LARP_HEAP_AHEAD`, gated to 0 spare VRAM heaps when `over_target()` / 1 max when `low_vram()`), and async `LARP_BUFFER_AHEAD` pre-copying before draws.
- **Placed Descriptor Leak Fix, Black-Square Fix, & Contention Relief ([descriptor.rs](larp-src/crates/larp-gpu/src/descriptor.rs), [stage.rs](larp-src/crates/larp-gpu/src/descriptor/stage.rs), [descriptor/host.rs](larp-src/crates/larp-gpu/src/descriptor/host.rs), [rt.rs](larp-src/crates/larp-gpu/src/rt.rs), [draw.rs](larp-src/crates/larp-gpu/src/draw.rs)):** Capped ownerless placed views (`SHAPE_NUMBERS_KEPT`, `ownerless`) with `HostHeap::remake` to fix black squares on shape reuse, switched staging/shadow retirements to `retire_release` + immediate `let_go`, added opt-in `LARP_COPY_MEMO` weak per-list memoization, replaced global `uav_barrier()` in `rt.rs` with targeted `uav_barrier_for` + `RwLock` map lookups, stack-allocated `SetDescriptorHeaps`, gated `halves.rs` diagnostics atomics, and added early exit in `query::drawn`.
- **Dynamic Depth Bias Shadow PSOs, Frame Pacing, & Watchdog/FG/TAA Fixes ([pipeline/host.rs](larp-src/crates/larp-gpu/src/pipeline/host.rs), [make.rs](larp-src/crates/larp-gpu/src/pipeline/make.rs), [frame.rs](larp-src/crates/larp-gpu/src/frame.rs), [dlssfg.rs](larp-src/crates/larp-gpu/src/dlssfg.rs), [settings.rs](larp-src/crates/larp-hle/src/settings.rs)):** Shared shadow PSOs via `D3D12_PIPELINE_STATE_FLAG_DYNAMIC_DEPTH_BIAS` + `RSSetDepthBias`, skipped budgeted waits for fallback `quad_mask` variants, added `LOADING_UNTIL` (120 s post-phases watchdog feed), replaced coarse `std::thread::sleep` frame pacing with hybrid sleep/yield/spin (`precise_sleep`), fixed stale FG inputs via `dlssfg::discard_recording` on list reset/drop, bypassed redundant game TAA automatically when DLSS/FSR is active (`LARP_KEEP_GAME_TAA=1` to keep), added `LARP_VIEW_FINISH_GUARD` ([view_guard.rs](larp-src/apps/larp/src/heap_events/view_guard.rs)), thread-local `dstorage` scratch buffer reuse (`with_scratch_buf`) + 16-slot `QUEUE_VTABLE`, and opt-in `LARP_AUDIO_LOCK` / `LARP_REFLEX_SLEEP`.

### Included from v1.3.4 (Precompile Shaders Up Front + Launcher Env Passthrough)
- **Default to `Warm::All` (`warm = all` in `options.ini`, [make.rs](larp-src/crates/larp-gpu/src/pipeline/make.rs)):** Restores pre-warming all listed pipelines up front during initial menu load so subsequent runs start quickly from cached blobs and gameplay avoids continuous `"compiling pipelines"` popups/stutters (`used` and `off` remain selectable in `options.ini` or via `LARP_WARM`).
- **Preserve user `LARP_*` overrides in [`launch.ps1`](template/bin/launch.ps1):** Resets only launcher-managed variables instead of wiping all `env:LARP_*` switches before launching `larp.exe`.

### Included from v1.3.3 (12 GB GPU Alias-Pool VRAM Sharing)
- **Raise `SHARE_UNDER` to `12 GiB` while keeping `LOW_VRAM_UNDER` at `10 GiB` ([cardmem.rs](larp-src/crates/larp-gpu/src/cardmem.rs)):** 12 GB cards (~`10.7–11.2 GiB` Windows DXGI budget) previously sat just above the `10 GiB` threshold, leaving alias-pool VRAM sharing off until DLSS + Streamline FG hit the `over_target()` ceiling. Splitting `SHARE_UNDER` (`12 GiB`) from `LOW_VRAM_UNDER` (`10 GiB`) enables `poolheap` VRAM sharing on 12 GB cards automatically (reclaiming ~`700–1,170 MiB` of VRAM) without triggering 8 GB eviction caps.

### Included from v1.3.2 (Stutter, Micro-Freeze, Frame-Pacing & Audio Latency Fixes)
- **Bounded Descriptor Spin-Waits ([PR #497](https://github.com/gamingwithhomie/larp/pull/497), `descriptor.rs`):** Caps `read_record` at `32` `spin_loop()` retries before yielding (`sleep(1 ms)`) when a stripe writer is preempted on a busy core.
- **GPU Contention, Sparse Coalescing & Upscaler Reset Caches ([PR #615](https://github.com/gamingwithhomie/larp/pull/615)):** Batches idle sparse tile unmaps (`UNMAP_BATCH_US` / `IDLE_FLUSH_THRESHOLD`) and coalesces contiguous `UpdateTileMappings` runs (`coalesce_runs`, keeping `DelusionFix8GB`'s `250 ms` low-VRAM idle flush), moves heap/buffer allocations outside global locks (`sparse`, `mips`, `pieces`), adds `FreeRuns` size-class indexing + `LIVE_OBJECTS` fast-reject (`pieces.rs`), lock-free `HAS_OPS`/`KEPT_COUNT`/`TRIM_FRAME` mirrors (`mips.rs`), `O(N²)` `pack_members` layout + `gone` fast-reject (`poolheap.rs`), 1-slot reset caches across `ffxDestroyContext`/`ffxCreateContext` (`dlss.rs`, `fsr.rs`), and dynamic-resolution FG reuse + stack-batched pre/post barriers (`dlssfg.rs`).
- **DLSS-FG Frame Pacing ([PR #745](https://github.com/gamingwithhomie/larp/pull/745), [PR #803](https://github.com/gamingwithhomie/larp/pull/803), `dlssfg.rs`):** Fits 4× generated deadlines within the title's `Kept` deadline (`anchor_deadlines`), raises `clamp_step` ceiling to `160 ms` for low-FPS dips, and caps `pacer()` anchor waits via `anchor_wait_cap`.
- **Driving Shader Hitches & Long-Session Audio Crackling ([PR #763](https://github.com/gamingwithhomie/larp/pull/763)):** Adds `LARP_PIPELINE_DROP_GRACE_MS=2500` so budget-dropped graphics pipelines continue drawing without stalling mid-drive while compiling, pools deactivated `XApu` streams + decodes into shared `scratch` (`apu.rs`), pools `XMA` voice PCM/frame buffers (`audio.rs`), and flushes denormal floats via MXCSR FTZ/DAZ (`LARP_DENORMALS=keep` to disable, `placement.rs`).
- **Scoped Copy Barriers & Warmup OOM Recovery ([PR #771](https://github.com/gamingwithhomie/larp/pull/771), [PR #849](https://github.com/gamingwithhomie/larp/pull/849) OOM deferral):** Opt-in `LARP_SCOPED_COPY_BARRIER=1` avoids full `SYNC_ALL` graphics drains on buffer-only copies (`barriers.rs`, `list.rs`, `passrec.rs`, `rt.rs`), and `pipeline/make.rs` only defers speculative graphics warmup under real `< 6 GiB` commit pressure (with retry backoff) instead of permanently latching off on a single `E_OUTOFMEMORY` shader.

### Included from v1.3.1 (Direct-NGX DLSS Frame Generation Fix)
- **Fix `LARP_FG_BACKEND=ngx` `0xBAD00005` (`InvalidParameter`) Evaluation Failure ([dlssfg.rs](larp-src/crates/larp-gpu/src/dlssfg.rs), [dlss.rs](larp-src/crates/larp-gpu/src/dlss.rs)):** Added required `DLSSG.InputBackbufferSubrect*`, `DLSSG.OutputInterpolatedSubrect*`, `DLSSG.HUDLessSubrect*`, `DLSSG.UISubrect*`, `DLSSG.UIAlphaSubrect*`, `DLSSG.BidirectionalDistortionField*`, `DLSSG.OutputRealSubrect*`, `DLSSG.BackbufferFrameID` (`u64`), `DLSSG.AutomodeOverrideReset`, `DLSSG.MvecInvalidValue`, `DLSSG.MinRelativeLinearDepthObjectSeparation` (`40.0`), and `DLSSG.Width` / `DLSSG.Height` in `make_ngx` / `evaluate`, validated `HUDLess` size/format against the kept picture before tagging, and added `bin\streamline` as a secondary NGX model search path so `nvngx_dlssg.dll` downloaded by `configure.cmd` is found automatically.

### Included from v1.3.0 (Ported from DILIH 1.1)
- **DLSS Ray Reconstruction & Visual Post-FX:** Added `dlss-rr` upscaler option (`F10` / `LARP_UPSCALER=dlss-rr`, `LARP_DLSS_RR_PRESET`, G-buffer guide decode & camera matrices with seamless fallback to Super Resolution), AMD **FidelityFX CAS** sharpener (`LARP_SHARPEN_MODE=cas`) alongside NIS, **LumaSharpen** (`LARP_LUMASHARPEN`) & **Vibrance** (`LARP_VIBRANCE`), **`LARP_NO_VIGNETTE=1`**, and opt-in **`LARP_RT_FAST_TRACE`**.
- **Low-FPS Audio Continuity & XMA2 Polish:** Preserved DelusionFix's `PR #722` `VXO2` overlap carry while adding MMCSS `"Pro Audio"` + `THREAD_PRIORITY_TIME_CRITICAL` (`LARP_AUDIO_PRIORITY`), configurable `60 ms` lookahead buffer (`LARP_AUDIO_BUFFER_MS`), `50 ms` starvation holdover (`LARP_XMA_HOLD_MS`), and immediate starvation refills (`LARP_XMA_REFILL`).
- **Pipeline Warmup, Culling & Driver/AMD Stability:** Added `cullfirst` (`LARP_CULL_FIRST`), `LARP_WARM=used|all|off` (`used` shaders index + SDK-versioned blob scope), `LARP_COMPILE_ASYNC`, `LARP_FILLED_LEVELS` placed-texture mip readiness, conservative `retry_conservative` shader retries & AMD Windows lowering (`LARP_BVH_FENCES`, `LARP_JOIN_EDGES`, `LARP_LOOP_EXIT`, `LARP_MAD64_CARRY_DWORDS`, `unpinned_on` wave pins), `indirect` draw guard/bounds (keeping 4-way split), and `past_by_element` 4 GiB view guard.
- **Adapter Selection, Memory & Diagnostics:** Added `vendor::at_device` + `hostcaps` feature-tier/Pascal checks (`LARP_PRETEND_GPU=pascal`), discrete-over-integrated adapter auto-selection (`LARP_D3D12_ADAPTER`), NVIDIA `DXCache` `VirtualUnlock` working-set trim (`LARP_DRIVER_CACHE_TRIM`), `dred-next-start` automatic crash diagnostics marker, and topology-aware CPU thread pool sizing (`LARP_THREADS_AUTO`).

### Included from v1.2.0 (DelusionFix + Upstream Community Fixes)
- **Custom / Uncapped FPS (#5):** Added `90`, `120`, `144`, `240`, and `uncapped` presets to `F10` (`larp-game/src/settings.rs`) and enabled any custom integer cap `1..=1000` or `uncapped`/`unlimited`/`0` in `options.ini` & `LARP_FRAME_RATE`.
- **In-Repo Launcher Templates & Build Stager (#4):** Added non-binary runtime wrappers in `template/` (`configure.cmd`, `series-s.cmd`, `series-x.cmd`, `options.ini`, `bindings.ini`, `bin/*.ps1`) and root `build.ps1` so anyone can build from source straight into a runnable `dist\` folder without downloading a separate `release.zip`.
- **Audio & Range Allocator Stability:** Fixed host-side XMA2 overlap carry so small overlap buffers no longer drop voice/TV/phone audio seams ([PR #722](https://github.com/gamingwithhomie/larp/pull/722)), and serialized the title's 16-bit range-allocator `slot_ensure` with `-1` link guard to prevent long-session freezes and wild writes ([PR #709](https://github.com/gamingwithhomie/larp/pull/709)).
- **Shader & Descriptor Fixes (#597 / #704 / NVIDIA Shadows / Water / Indirect Tiles):** Fixed `v_interp_p2_f16` `omod`/`clamp`/`opsel` high-half writes (`lower.rs`) for blocky smoke/fire/blood, matched null SRV/UAV descriptor types & component classes (`descriptor/host.rs`) to fix GBV `RawBuffer`/`TypedBuffer`/`FLOAT`-vs-`UINT` mismatches on AMD, coalesced concurrent shader cache misses ([PR #687](https://github.com/gamingwithhomie/larp/pull/687)), split >1440p indirect dispatches into 4 parts ([PR #716](https://github.com/gamingwithhomie/larp/pull/716)), applied exact wave32 tiled shadows & tile-flag sync ([PR #432](https://github.com/gamingwithhomie/larp/pull/432), [PR #710](https://github.com/gamingwithhomie/larp/pull/710)), wave32 water tile-list allocation ([PR #714](https://github.com/gamingwithhomie/larp/pull/714)), and FG MVFG/cinematic-bar fixes ([PR #719](https://github.com/gamingwithhomie/larp/pull/719)).
- **AMD Compiler Guard, Low-Room Protection & DualSense PS5 Effects:** Added worker compiler-crash catch & `warm-bad.txt` quarantine ([PR #669](https://github.com/gamingwithhomie/larp/pull/669)), <4 GiB low-address room reservation for large AMD `DxcCache` ([PR #713](https://github.com/gamingwithhomie/larp/pull/713)), full PS5 DualSense adaptive trigger/R2 notch/rumble/lightbar/haptics support ([PR #708](https://github.com/gamingwithhomie/larp/pull/708), [PR #698](https://github.com/gamingwithhomie/larp/pull/698)), `LARP_D3D12_DEBUG=0` fix ([PR #701](https://github.com/gamingwithhomie/larp/pull/701)), and admin elevation hint for `nv-profile` `-137` ([PR #695](https://github.com/gamingwithhomie/larp/pull/695)).

### Upstream Community Enhanced Fork (`larp-main`) Merged (v1.1.0 Base)
- **Audio & Voice:** Phone-call/voice fix (`xapu.dll` / `acphal.dll` `DECODE_CONVERT_OPUS`, `CONVERT_PCM`, XMA2 overlap carry) and `chad.dll` partitioned FFT convolution reverb.
- **Display, Resolutions & HDR:** Ultrawide/custom output UI pool scaling (`1440p` = `0x05E0_0000`, `3440x1440`, etc.), native `HDR10`, `LARP_DISPLAY_MODE` / `LARP_DISPLAY_REFRESH`, and live `F10` Exposure slider.
- **Shaders, Drivers & Diagnostics:** `nv-profile --mb 1024|2048` + `advisor.rs` startup checks, `ziplogs` sanitized bundler, AMD `amdxc64` / `size_view_handle` / `cad3ecfdcdcf2a7d` fixes, `heap-2097152` shader variants, `DirectStorage`/`preload` tuning, and wave64 stall-guard retry.
- **Input, Mods & Localization:** Raw Input mouse look, native DualSense/DS4 adaptive triggers & lightbar, PlayStation/PC key prompts, built-in `mods\` DLL/ASI loader, `MVFG` / `DLSS` / `FSR` / `DittoSR` frame gen backends, and 9-language UI localization.

### DelusionFix & DelusionFix8GB Custom Patches Merged On Top
- **Settings & Startup:** Create missing `settings.ini` parent directories cleanly on save (`settings.rs`) and add `nvprofile` CLI alias compatibility in `main.rs` alongside `LarpGpuFixer.exe` (`nv-profile --mb 2048` / legacy fallback + UAC detection).
- **Pipeline Stalls & Panic Hangs:** Switched `quad_pipeline()` to non-blocking `make::ready_async()`, caught `p.make()` panics in `run_make` with RAII cleanup (`WAITING`/`DONE` always settle), supported `LARP_PIPELINE_WORKERS` alongside `LARP_PRELOAD_THREADS`, and capped AMD (`0x1002`) default PSO workers (`2`–`6`).
- **Memory & GPU Window Stability:** Freed cold descriptor `Built` buffers after 16 idle resets (`draw.rs`) and clamped `shadow::loose` windows against adjacent taken/owned GPU ranges (`regions.rs` / `shadow.rs`).
- **DSP & Frame Gen Pacing:** Generalized `chad.dll` FFT `ConvolutionState` for both `512`- and `1024`-sample mono convolution (`dsp.rs`) and paced `dlssfg::present()` when `catch_up()` presents a late kept frame.
- **F10 Menu Stick-Drift Fix:** Added `PadState::buttons_pressed()` (`gameinput.rs`) and bounded `swallow_until` (`400 ms` in `settings/menu.rs`) so analog stick drift cannot trap inputs after closing `F10`.
- **Low-VRAM Mode (`DelusionFix8GB`):** On `< 10 GiB` budgets (`LARP_LOW_VRAM=1`/`0`), tightened `cardmem::may_place` cap from 80% to 50%, capped carded copies (`384 MiB`) and mapped windows (`768 MiB`), used `1 MiB` loose windows, gated `Pool::Bind` scratch allocations, lowered `texheap` block size to `32 MiB`, shortened `let_go_idle` to `500 ms` over target (`1500 ms` > 75% budget), and shortened `sparse` idle tile unmap to `250 ms`.

---

## Building from Source

Requirements: Windows 10/11 x64, Rust (`1.98.1`, see `larp-src/rust-toolchain.toml`), a C++17 compiler (MSVC), and `dxc` (via `DXC`, Windows SDK, or `PATH`).

```powershell
# One-step build & stage into .\dist (includes wrappers + compiled replacement shaders, no release.zip needed):
.\build.cmd

# Then configure and launch from .\dist:
.\dist\configure.cmd
.\dist\series-x.cmd   # or .\dist\series-s.cmd
```

Or build the Rust binaries manually:
```powershell
# Build patched larp
cd larp-src
cargo build --release -p larp

# Build LarpGpuFixer.exe
cd ..\larp-gpu-fixer
cargo build --release
```

---

## Credits & License

- **CNF larp, larp-dilih, Skodar, and community contributors** — see the [v1.6.0 integration credits](larp-src/docs/cnf-integration.md#credits).
- **[gamingwithhomie/larp](https://github.com/gamingwithhomie/larp)** Community Enhanced Fork (merged as the `v1.1.0` base, GPL-3.0-or-later)
- **[VIctory](https://github.com/Marvisak/VIctory)** by Marvisak and contributors (GPL-3.0-or-later)
- **[XCL](https://github.com/ivall/xcl)** by ivall and contributors (GPL-2.0-only)
- **[Darner](https://git.gtahub.st/TrustNo1/Darner)** by TrustNo1 and contributors (GPL-3.0)

Licensed under **GPL-3.0-or-later**. See [LICENSE](LICENSE).
