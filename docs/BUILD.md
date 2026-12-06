# Build goal: technical-explainer-video

**Goal.** Implement the portable Codex skill in this scaffold, qualify an ephemeral worker, and produce a source-grounded narrated MP4 without letting a generative video model redraw technical information. Start with one reference scene. No persistent agent, live deployment, GitHub publication, new credentials or paid execution merely because this prompt mentions them. When asked to proceed, implement reversible local slices first and require exact target and budget for live work.

## Discovery and repository contracts

Read repository instructions and discover the actual Runspindle skill registration, work dispatch, artifact handoff, and trace interfaces. Reuse only observed contracts. The skill's local draft lives under `skill/`; install or link it into the verified target skill directory in a separately approved step. Record exact tool/schema digest, compatible versions, capability evidence date, execution restrictions and unresolved gaps in the profile. Discover ComfyUI MCP workflow schemas, content upload and retrieval, GPU/VRAM and cache disk, video codecs, raster/font stack, available voices and aligner. Use read-only introspection before submitting anything. If a provider is missing, expose a testable interface but fail an explicitly live request without a verified backend.

Use portable artifact references `{relative_path, sha256, media_type, size}`, resolve under the current run root, and copy only approved inputs between workers. Clean-room SVG ingestion: reject scripts, handlers, external assets, foreignObject and network resolution; enforce parser and raster resource limits. Avoid logging source text, full URLs with secrets, account data, or narration by default. Logs/trace spans contain IDs, timings, stage status, bytes and cache outcomes only. Credentials are injected by the existing authorized mechanism, not into job arguments, prompts, cache, or manifests.

## Delegate and compile

```text
A01 source/citations → A02 storyboard
                       ├─ A03 SVG per scene → A04 animation plan
                       └─ A05 text/cue scripts → A06 measured audio + alignment
A03 + A04 → A07 optional verified visual generation
A04 + A06 + asset/clip refs → A08 timeline/subtitles → A09 composition → A10 independent QA
```

A03 and A05 fan out per scene after storyboard freeze. A07 leases a GPU slot per job; bound retries and wall time. Every stage has declared inputs and outputs; the runner routes scenes and collects artifact hashes. A failed scene is not a success and does not invalidate unrelated scenes. Report chapter/blocker status even when the final video cannot be composed.

Use `scene-v1` before rendering and `scene-result-v1` afterward. Semantic checks beyond schema: unique chapter/scene/cue/element IDs, stable SVG coordinates/viewBox, resolved animation targets, referenced cues and safe relative paths. Build editing states from the same base vector scene. Render unsupported SVG inputs into lossless, layout-preserving frames with pinned fonts; accept transparency only with tested support. Start/end workflows get both states; validate orientation, dimensions and alpha. Keep formulas, labels, units, tables, counters and architecture in deterministic overlays. Use hybrid as default when helpful, never as a fallback reporting fake live generation.

Narration uses short direct technical English and cue-specific pronunciation for symbols and units; do not read slides word for word. Persist audio sample count and sample rate; align provider timestamps or use verified forced alignment. Compile in integer audio samples and rational frames; only round at frame boundaries. Support intentional silence, measured cue boundaries, chapter offsets, regeneration at scene granularity and WebVTT or SRT. Check spoken units, joins, visual/audio tolerances, clipping, subtitle ranges, exact overlays, independently recomputed math, and decodable audio/video. Narration or citations changes invalidate only dependent stages.

## Transient deployment and persistent caches

Proposed interface: `doctor --profile ...`, `run --spec ... --tier fixture|isolated-live`, `resume --run-id ...`, `regenerate --scene ... --stage ...`, `teardown --run-id ...`. Existing starter implements only `doctor` and the transient local `fixture` path. Implement the deployment plane rather than installing a permanent daemon.

1. Prepare an immutable worker image or verified env from a lockfile. Pin renderer version, codec build, trusted font bundle, and GPU model/workflow inputs. In a persistent private cache keep dependency packages/images and approved model weights separate from derived artifacts. Key deployments by platform/arch, image digest, dependency lock, renderer/fonts, and a declared provider revision; verify hashes before use. Reuse downloaded layers on redeploy. Never vendor weights into Git or auto-download unknown models.
2. Admit one short-lived owner-labeled worker per run or bounded stage group. Mount input read-only, isolated scratch/output writable, model cache read-only when possible, artifact cache via a scoped writer. Limit GPU, CPU, RAM, disk, time and network destinations. No Docker socket, persistent host ports, ambient secrets, or cross-run home directory mount. Attach an existing approved MCP endpoint without altering its config; retain only validated artifacts and receipts outside the worker. Fail closed if constraints cannot be verified.
3. Lease/lock cache by tenant/trust domain, stage schema and implementation, canonical inputs and upstream hashes, workflow/model/renderer/font/voice fingerprint, output contract, seed and relevant hardware/backend fingerprint. Separate fixture and real tiers and caches for source permissions. Verify integrity and artifact type before reuse. Cache render outputs, not approvals, resource grants, credentials or QA verdicts. Bound storage by quota and age; evict only expired, unleased entries. Do not assume GPU determinism: record the reviewed cached artifact and its backend, not a promise of byte-for-byte reproducibility after rerender.
4. Write a durable request record before provider submission. Record idempotency/request IDs and the actual provider job ID. On lost response reconcile via verified provider contract; if unsupported, mark uncertain and stop rather than double-submit. Record output digest and readback before marking success. Retry only classified safe failures within budget. A03/A05 independent outputs remain available if A07 fails.
5. Tear down only owned resources on success, failure and signals. Reconcile expired claims before rerun. Hash-verify recovered cache entries and require an explicit cleanup receipt; report an unreachable worker as unknown, not removed. Measure deploy cold/warm separately: dependency seed, startup, time-to-ready, render/cache, cleanup. Pin otherwise comparable samples and report the observed delta, not a promise.

## Invocation examples (target interface, not implemented here)

```text
$technical-explainer-video
source_document=system_design_bottleneck_first.pdf
output=runs/bottleneck-series; audience=experienced engineering interview candidates
language=en; narrator=approved profile; theme=dark-vector; resolution=1920x1080
frame_rate=30; target_duration=35m; mode=hybrid; seed=1729
gpu_budget=approved host profile; concurrency=2; max_retries=1; resume=resume
```

```text
$technical-explainer-video
source_prompt="Explain rotating a versioned key without breaking in-flight readers"
output=runs/key-rotation; audience=backend engineers; language=en
narrator=approved profile; theme=light-vector; resolution=1280x720
frame_rate=24; target_duration=3m; mode=deterministic; seed=7
gpu_budget=0; concurrency=2; max_retries=1; resume=new
```

## Acceptance and delivery

| Gate | Evidence required |
|---|---|
| M0 Discovery | Exact capability/profile evidence and blockers, including authorized reference source location and provider artifact transport. |
| M1 Scaffold | Registered callable skill on the named host; staged role output contracts and JSON Schema plus cross-reference validation. |
| M2 Deterministic | Render the YouTube workload scene with editable states and narration, verify `1,000,000 / 86,400 = 11.574…` and display 11.6 or ~12 average uploads/s. Fixture-only SVG output does not pass M2. |
| M3 Live ComfyUI | One real MCP job using A03 artwork; exact workflow schema/revision, seed, uploaded hashes, tracked provider ID, retrieved playable clip/hash. |
| M4 Narration | One stable voice, actual WAV sample counts, cue/alignment provenance and rerendered timeline after audio change. |
| M5 Hybrid | Six-scene YouTube output with coherent upload/control-data split, no regenerated technical overlays, retry-safe transcoding, and QA on the playable MP4. |
| M6 Series | All nine chapters from verified source plus documented assumptions and citations; edge-case oracles in examples/series.json. |
| M7 Generality | Unrelated source accepted without changing core orchestration, with valid media and subtitles. |
| M8 Reliability | Cold/warm deployments, per-scene invalidation, stale/corrupt cache, duplicate-ACK uncertainty, failure cleanup, GPU bounds, partial resume and artifact integrity. |
| M9 Release | Independent numerical and media QA; technical overlays, clipping, missing frames and caption sync checked; repository-policy publication only after approval. |

BDD essentials:

- Given the same pinned pipeline and input, when two isolated workers run in sequence, then the second deployment reuses verified layers/artifacts, produces identical deterministic hashes, and submits zero duplicate remote jobs.
- Given an edited SVG or a changed measured narration duration, when resuming, then only its descendants are invalidated and unaffected scene hashes stay unchanged.
- Given an accepted job whose response is lost, when the worker restarts, then it reconciles the original job or blocks; no second submit without safe provider evidence.
- Given a fixture receipt or corrupted entry, when a production gate reads it, then the gate rejects it and does not report live success.
- Given a timeout or invalid SVG, when the worker terminates, then the harness cleans up only its owned resources, leaves the verified cache intact and declares any uncertainty.

Publish narrow commits to a working branch of the selected repo only after the owner requests implementation there. Keep `runs/<id>/{manifest.json,content,storyboard,svg,animation,narration,audio,comfyui,frames,timeline,subtitles,chapters,final,qa,logs}` out of Git. Return exact code branch/source, all test commands and results, accepted artifact hashes/paths, and what was not run. Do not substitute fixture evidence for registration, live generation, actual narration, or final media.


### Offline fixture lease recovery

The publisher and its transient worker share a nonblocking OS-level lock on a
stable local-filesystem inode. Do not delete lock files between runs. A live
worker keeps the lease if its publisher dies; once both exit, the same output
can be retried without clearing the lock file. An already published run is never
replaced. An abrupt process death may leave an unpublished private staging
directory, which is not reused or automatically removed. This is fixture-only
recovery; it is not a live GPU-job cancellation or reconciliation test.
