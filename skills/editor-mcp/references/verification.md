# Checking the result

Check every change with something that would show it failing: a read-back, a capture, the log. Before
trusting a check, run it once on an asset whose answer is known — a plain constant-colour material and an
instance known to render — so a broken check is not mistaken for a broken asset.

## Captures

- `EditorToolset.EditorAppToolset.CaptureAssetImage` with `assetPath="/Game/Dir/Asset"` renders the asset
  thumbnail (256×256). Call it from a script ([scripting](scripting.md)): there it returns
  `{"data": <base64 PNG>, "mimeType": "image/png"}`. Write `data` to `<dir>/<name>.txt` with Python's `open`
  (the directory must exist), then compare locally with `python scripts/pngdiff.py`, which reads those base64 `.txt` files as they
  are — the image never enters the conversation. A direct call returns the picture as an image in the result instead.
- **Flat mid grey (at most two colours, every channel about 96) is the default material**: the shader is
  still compiling or failed. `pngdiff.py stat` reports it as `default_material`. Look for a failure in the
  log; if there is none, capture again after other work — a recompile right after a switch change takes
  seconds to minutes, and the first capture of an asset after the editor starts comes back grey while its
  shaders load. A material that is meant to be flat grey cannot be judged this way.
- **Flat black where content should be** is not a capture artefact: the material's output is not reaching
  the renderer. See [materials](materials.md) "Root output and MCP edits".

## Comparing two renders

Materials driven by time differ between any two captures. Capture reference → target → reference in one
script call and compare per pixel (mean absolute RGB difference):

- **Same** when `diff(ref1, target)` and `diff(target, ref2)` are both no larger than `diff(ref1, ref2)`
  (or 1.0, whichever is larger — capture noise).
- **Not judged** when any of the three is the default material — recapture once shaders finish.
- The test is a whole-image mean. A change confined to a small area can hide inside an animated
  material's noise; when the expected change is local, look at the decoded PNGs as well.

`python scripts/pngdiff.py triples <dir>` does this for files named `<name>__o1.txt` (first reference),
`<name>__s.txt` (target), `<name>__o2.txt` (second reference).

**Keep a reference that will not change.** When the edit is in place (the asset you will compare is the one
you change), duplicate it first and compare against the untouched copy, or capture the reference before
editing and accept a cross-time comparison only for materials that do not animate.

## Viewport captures of a level

A level seen through the viewport changes between captures with nothing edited: auto exposure adapts over
time, and animated materials (water, foam) move. A whole-image mean or a per-pixel count then reports a
change that is not there.

- Capture the same views before and after the edit, and judge per object: a change shows as a whole object
  that moved, appeared or vanished in the difference image, not as scattered pixels or a shift in brightness.
- Compare exposure on a few fixed sample points before blaming the edit for a brightness difference.

## The output log

Compile failures go to the editor log, `<Project>/Saved/Logs/<Project>.log` in the checkout the editor
has open — the material editor's own error list can be empty at the same time. Read it with the agent's own
file and search tools, or ask the editor: `Engine.LogSubsystem.GetLogEntries(pattern, logCategory,
maxEntries)` returns the matching entries from the end of the current session's log. After an editor restart
the earlier session's log is the newest `<Project>-backup-*.log`.

```
LogMaterial: Warning: [AssetLog] …\MI_Card.uasset: Failed to compile Material Instance with Base M_Card for platform PCD3D_SM6, Default Material will be used in game.
	(Node StaticSwitchParameter) Missing A input
	(Node StaticSwitchParameter) Missing B input
```

- The cause is on the indented lines **after** the `[AssetLog]` line. Grep the failure line, then read on.
- `/Engine/Transient.PreviewMaterial_N` failures come from editor previews, not from saved assets.
- Note the log's line count before a step and read only what follows it.
