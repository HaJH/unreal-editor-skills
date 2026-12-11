# Editor UI — `SlateInspectorToolset`

Use the UI only for what no asset tool does: pasting into a graph, pressing an editor's Apply, closing an
editor tab.

## Sequencing

- **Send one click or key per call, in order, and check the state between calls.** Keys go to whichever
  widget has focus, so each call decides the target of the next. Do not fire UI calls in parallel.
- `Observe(ref, maxDepth)` registers deep coverage for a window or panel; then `Snapshot(ref, maxDepth)`
  lists widgets with `[ref=…]`. Refs stay valid across snapshots. `Unobserve` when done.
- A disabled control shows `[disabled]` in the snapshot — use that to confirm an Apply button came alive
  after a change, or went dead after applying.
- **`Click` returning false clicked nothing** — the point was covered, hidden or not laid out.
  `LastRefusal` names the reason. `true` from `Click` or `PressKey` means the event was delivered, not that
  the UI changed; read the state again.

## Windows and tabs

- `EditorAppToolset.OpenEditorForAsset(assetPath)` opens an asset's editor and `GetOpenAssets` lists the
  open ones. An editor opens either as its own window or as a tab of the main window.
  `Windows(action="list")` shows the windows with a `ref` each; a tab appears in the main window's snapshot
  as `tab "<asset>"`.
- Close a window with `Windows(action="close", ref=…)` — the `index` in the list shifts as windows open and
  close, the `ref` does not. Close a tab with the small button right after its title in the snapshot (an
  unnamed 16×18 `button`). A `*` text next to the title means the package is dirty — save before closing.
- **Closing an editor before pressing Apply discards what was pasted or changed in it.**

## Graph panels

Only for pasting without the AgentEditorTools plugin — with it, import T3D through `ImportGraph` and open
no editor ([materials](materials.md)).

- The graph canvas has no ref of its own. Click a text inside it — the faint domain watermark in the
  lower right (e.g. "Material", localised) — to give it focus, then send `PressKey(key="Ctrl+A")`,
  `Delete`, `Ctrl+V`.
- Put T3D on the clipboard from the shell and read it back before pasting; another program can overwrite
  the clipboard in between. PowerShell: read the file as UTF-8 (`[IO.File]::ReadAllText(path, [Text.Encoding]::UTF8)`),
  `Set-Clipboard`, then compare with `Get-Clipboard -Raw`.
- Pasted nodes stay in the editor's copy until Apply. Read the asset (e.g. `MaterialToolset.GetExpressions`)
  only after Apply.

## Making Apply available without changing anything

Toggle a boolean in the editor's Details panel twice so its value returns to where it was (in a material:
*Enable Tessellation*; find its checkbox in a deep snapshot of the editor window, next to the label) — Apply
lights up and pressing it rebuilds the asset from the editor's graph. Needed after MCP graph edits (see
[materials](materials.md)).

## Seeing the screen

`EditorAppToolset.CaptureEditorImage` captures the whole editor and `SlateInspectorToolset.Screenshot(ref)`
one window or widget. A direct call returns the picture as an image in the result — use that to look. To
keep or compare a capture, take it from a script and write its `data` to a file (see
[verification](verification.md)).
