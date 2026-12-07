# Technical Explainer Video

Reviewable starter repository, not a deployed service. The executable starter proves a local, network-free cold and warm run with the same results. It does not synthesize speech or generate video.

## Layout

- `skill/technical-explainer-video/SKILL.md`: portable Codex skill draft; registration is explicit and target-specific.
- `docs/BUILD.md`: copy-ready implementation goal, artifact contracts, verification gates and Runspindle integration.
- `agents/roles.json`: delegated stages, inputs, outputs and QA routing.
- `schemas/`: scene, measured result and invoke contracts.
- `profiles/capabilities.draft.json`: evidence register; no guessed MCP tools.
- `examples/`: nine-chapter reference brief, YouTube six-scene executable input and unrelated input.
- `video.py`: transient local fixture process and persistent, content-addressed filesystem cache.
- `tests/`: cold/warm, corruption, concurrency, isolation and scene-specific invalidation checks.

## CI boundaries

Pull requests use GitHub-hosted fixture tests only. The optional Strix qualification runs the same dependency-free fixture tests, manually from trusted main in an admitted disposable guest. It does not contact MCP, TTS or a GPU service.

## Run the offline starter

```sh
python3 -m unittest discover -s tests -v
python3 video.py doctor
python3 video.py fixture --input examples/youtube.json --output runs/yt-cold --cache .cache/video
python3 video.py fixture --input examples/youtube.json --output runs/yt-warm --cache .cache/video
python3 video.py fixture --input examples/unrelated.json --output runs/unrelated --cache .cache/video
```

Use a new output directory for each fixture run. Compare manifests: first run all misses; second all hits. The child process builds into a temporary workspace and atomically publishes a complete run folder; cache outlives both processes. This is not an OS sandbox or a GPU deployment. Keep cache and output private; never commit media, credentials, logs, source PDFs or private inputs.

The actual deployment target, ComfyUI MCP schema, workflows, available GPU, TTS and registration route are not yet verified. The user-named PDF is not bundled or cited as read; fixtures are authored examples, not excerpts. No provider job has been created.

# Candidate fleet qualification

The manual `candidate-fleet-qualification` workflow exercises this repository's
implemented tests on the isolated Strix repository queue. It uses the ordinary
Strix labels and therefore permits repository-wide assignment while active.
The existing `fleet-qualification` workflow keeps its run-specific direct label.
A passing candidate job is workload evidence only; image acceptance and runner
rollout require the platform's separate qualification gates.
