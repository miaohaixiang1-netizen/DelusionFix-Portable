# DelusionFix v1.6.0 — CNF integration

This integration uses `CNF-larp-source-2026-12-07.zip` (CNF larp with the
larp-dilih and community ports) on top of DelusionFix v1.5.2, DelusionUMFIX's
VRAM address table, and the Skodar Frame Generation port. DelusionFix retains
its own settings, launcher, pipeline-cache layout, and staged directory
synchronization.

## Runtime fixes

- BCPack AVX2 lanes and the scalar fallback, with the original byte-for-byte
  tests.
- Cancellation of queued uploads for released geometry allocations, keyed by
  allocation generation; a submission's upload budget retains bytes that
  recorders have reserved but not queued yet.
- DLSS history reset after a missed evaluation and an optional game TAA bypass.
- Even frame starts (`LARP_EVEN_PACING=1`), an optional Reflex frame limiter
  (`LARP_REFLEX_LIMIT=1`), and a foreground-aware recovery check in both
  Streamline backends.
- A cap on kept mip levels based on the effective VRAM budget; the existing
  `LARP_KEPT_MAX_MB` override takes precedence over `LARP_KEPT_MIPS_MB`.
- Retention of a bounded number of empty texture heap blocks, with trimming
  under VRAM pressure, without changing DelusionFix's smaller heap blocks.
- NVIDIA driver-cache working-set trimming across the whole session, with
  `LARP_DRIVER_CACHE_PRESSURE_MB=0` disabling repeat trims under RAM pressure.
- `larp precompile` and `larp precompile --used-only`, using the normal
  guarded workers and driver-scoped cache. The command needs a catalog from
  an earlier run and can resume from successfully saved pipeline blobs.
- Local-light whole-wave rules and the fast path for a resource descriptor
  joined after a per-lane branch; DelusionFix's existing shadow rules stay.
- Low soft shadows when the player leaves them at default, and minimum blur
  for the title's broken zero-blur path (`LARP_MOTION_BLUR_ZERO=1` overrides).
- Bink startup skipping that lets later mission and world movies play.
- GPU-side clearing for the shallow-water simulation.
- Controller ownership that responds to a new stick push but does not keep
  renewing priority while a stick is held; applies to XInput and native HID.
- XMA frame reassembly across input buffers (`LARP_XMA_CARRY=0` disables it),
  preserving DelusionFix's PCM reuse and context-to-context overlap carry.
- Audio gain and reverb controls, plus serialized DSP submissions within
  each stream. DelusionFix's stereo and 512-frame DSP paths remain.
- Opt-in watchdog feed during layer-owned stalls (`LARP_FEED_ON_STALL=1`;
  `report` records candidate stalls without writing the heartbeat).

## Optional experiments

- `LARP_RECORD_SIDE=1`: isolate title recording and rendering threads
  on the fast cores of a hybrid CPU. The prior floating-point setup and
  default placement remain available.
- `LARP_SEND_AS_PREPARED=1`: send safe groups of prepared command lists
  ahead. Grouping stays off when the staged address directory is active,
  so it does not alter its reader-fence boundaries.
- `LARP_CARD_WAIT=report|1`: measure release-build GPU waits or bound them
  and report device removal.
- `LARP_RECSET_GUARD=report|1`: measure or guard title record-set capacity.
  Installation requires the recognized title build and matching instruction bytes.
- `LARP_TILED_SHADOWS=pairs`: test the alternate tiled-shadow form on the
  affected shader hashes; leave the current rules at default otherwise.

## Already present

Stable sampler placement, dynamic shadow bias, the existing wave32
lighting rules, white-screen recovery, pipeline wait budgets, DLSS preset
selection by environment, oversize indirect dispatch splitting, the RAM floor,
the loading watchdog, first person, DualSense effects and denormal handling
were already present. Existing copies and shader-building optimizations are
retained.

## Remaining

- The archive does not contain the replacement shaders for the water-tile
  shader `1aa247ed3653b616` or the revised local-light shadow HLSL. The
  existing replacements cannot stand in for those revised files.
- DelusionFix retains its existing descriptor-shape ring and lifetime machinery.
- The CNF launcher, its updater, settings sharing, and alternate input
  bindings are separate interfaces from the DelusionFix launcher.

## Credits

- CNF larp and the CNF integration contributors for the December 7 source.
- MackarelGhost (`cnf-extras`), via larp-dan, for the record-set and GPU
  wait guards, stall watchdog feed, early submission, and recording-thread
  placement.
- RicerBoy (larp-dilih / DropItLikeItsHot) for driver-cache trimming and
  audio work, Texbirds (Foxhound) for BCPack AVX2, Bad3r for cancelling
  released geometry uploads, and Bruno Magalhães for spare texture heaps.
- fuzeofficial for per-stream DSP ordering, gamingwithhomie and the larp
  community for the audio and runtime groundwork, and larp-dan for the
  shallow-water clear.
- Zelbrad (VIda-LARP), via larp-frontier, for Even Frame Starts;
  larp-frontier for the foreground-aware Frame Generation recovery;
  Bellic for the alternate tiled-shadow path; and affluentlizard for the
  additional local-light shader rules.
- Skodar for the Frame Generation path and NVIDIA for the public Streamline SDK.
