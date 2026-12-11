---
name: editor-mcp
description: >
  Use when driving a running Unreal Editor through its MCP server (the engine's
  ModelContextProtocol plugin: call_tool, describe_toolsets, describe_tools,
  execute_python, SlateInspectorToolset, MaterialToolset, MaterialInstanceToolset,
  ObjectToolset, AssetToolset, CaptureAssetImage) to create or edit assets, paste
  T3D into an asset editor, change material instances, or confirm a material
  still renders. Also when an MCP edit reports success but the result is wrong:
  a material or its instances render black or flat grey, a call comes back
  "Not run", a script loses its result to a tool error, SetProperties or a
  property read refuses a name, a pasted graph or a closed editor tab loses
  changes. Not for headless -run=pythonscript or Rider ue_execute_python, and
  not for authoring graph T3D (unreal-graph).
---

# Editor MCP

The editor MCP runs tools inside the user's live editor. Most of its failures are quiet: a call returns
`true`, the asset reads back correct, and the result is still wrong. **Read back every change, and check
renders and the output log yourself** — a successful return is not evidence.

Tool names here are the UE 5.9 server's. UE 5.8 named them differently (`describe_toolset`,
`ProgrammaticToolset.execute_tool_script`, snake_case tools under `…Tools` toolsets); on another engine
version go by the schemas.

## Rules that apply to every task

- **Find tools by schema, not memory.** `list_toolsets` → `describe_toolsets` (tool names and descriptions) →
  `describe_tools` (argument and result schemas) → `call_tool(toolset_name, tool_name, arguments)`. A tool's
  full name is `<toolset>.<tool>` (`EditorToolset.AssetToolset.SaveAsset`): `describe_tools` and `call_tool`
  inside a script take the full name, `call_tool` over MCP takes the toolset name plus the last segment.
  Tools the server lists at top level are called without a toolset name. Argument names come from the schema.
  This skill writes names short (`AssetToolset.IsDirty`). The engine's editor toolsets sit under
  `EditorToolset.` (`EditorToolset.AssetToolset`), others under their own module (`Engine.LogSubsystem`,
  `SlateInspectorToolset.SlateInspectorToolset`,
  `editor_toolset.toolsets.python_scripting.PythonScriptingTools`); `list_toolsets` gives the exact toolset name.
- **`not connected` or a refused connection means no editor is listening.** The server comes up with the
  editor and goes away with it. Check that the editor process is running before trying again, and tell the
  user when it is not.
- **Argument shapes that trip calls:** an object is `{"refPath": "/Game/Dir/Asset.Asset"}` (sub-objects append
  `:Name`), while asset tools (`AssetToolset`, `CaptureAssetImage`) take a plain path string.
  `ObjectToolset.GetProperties(instance, properties=[…])` returns a JSON string to parse.
  `ObjectToolset.SetProperties(instance, values)` takes `values` as a **JSON string** of property → value,
  e.g. `"{\"MaterialDomain\": \"MD_UI\", \"BlendMode\": \"BLEND_Translucent\"}"`; a key may be a dotted path
  or subscript an existing element (`"OverrideMaterials[0]"`).
- **Property names are the C++ `UPROPERTY` names** (`MaterialDomain`, `ParameterGroupData`), not Python names.
  `ObjectToolset.ListProperties` lists them. Unknown names fail the call.
- **Save each asset you change** with `AssetToolset.SaveAsset(assetPath)` — one asset per call — then confirm
  with `IsDirty` and on disk. An editor crash loses everything unsaved — the user's work included, so get
  their go-ahead before writing into their editor.
- **A result that starts `Not run:` means the call did nothing.** The server refuses tool calls while the
  editor runs a slow task (startup, a long import or compile) or shows a modal dialog. For a slow task, wait
  and send the call again. For a modal dialog, stop and report it to the user: no tool call runs until it
  closes, so it cannot be answered through MCP, and its buttons can discard their unsaved work. With the
  AgentEditorTools plugin the dialog's title and text are logged to
  `<Project>/Saved/AgentEditorTools/ModalDialogs.jsonl` — read that file from disk.
- **When a call does not return at all, look for a dialog before calling again.** The call that opened a
  dialog waits until it closes, and a plain OS message box stops the server altogether.
- **Where the client runs a call as a background task, wait for its result before sending a call that
  depends on it.** The result arrives later as a notification; a second copy of the call sent meanwhile runs
  as well.
- **Keep an asset's editor closed while changing that asset with asset tools** (`ObjectToolset`,
  `MaterialToolset`, `MaterialInstanceToolset`, `ImportGraph`). An open asset editor holds its own copy and
  writes it back on Apply, discarding the tool's edit. `EditorAppToolset.GetOpenAssets` lists what is open.
  A change made through the editor's own UI is the reverse: it lives in the open editor until Apply
  ([slate](references/slate.md)).
- **Import material graphs with `ImportGraph` when the AgentEditorTools plugin is there** — no asset
  editor, no Apply. Without it, a root output wired through MCP can render black until the material is
  re-applied from its editor: [materials](references/materials.md) "Root output and MCP edits" says when.
- 나이아가라 모듈·동적 입력·함수 그래프도 같은 `ImportGraph`로 넣는다. 스크래치 패드 경로와 클립보드 형식은 [그래프 가져오기](references/materials.md#나이아가라-스크립트-그래프)에서 확인한다.
- **Verify renders by capture.** Read the capture through a script and judge by its numbers. Look at the
  decoded picture as well when the expected change covers only a small part of the image or the capture is a
  level viewport — a whole-image mean hides both. Details: [verification](references/verification.md).

## Topics

| Topic | File | Read when |
|---|---|---|
| Batching calls in one script | [scripting](references/scripting.md) | More than a few calls, a loop over assets, or output that should go to a file instead of the conversation |
| Clicking and typing in editor UI | [slate](references/slate.md) | Pasting T3D without the plugin, pressing Apply, closing tabs, anything only the UI can do |
| Material graphs and instances | [materials](references/materials.md) | Importing or pasting a graph, wiring the output, group order, instance switches |
| Checking the result | [verification](references/verification.md) | Before saying a material or instance "works"; comparing level captures before and after an edit; reading compile failures |
| Saving, moving, deleting assets | [assets](references/assets.md) | Renames, cleanup, loading a level, finding what still references an asset |

## Common mistakes

| Mistake | What happens | Instead |
|---|---|---|
| Trusting `true` from a write | The value was refused or overwritten later | Read it back with the matching getter |
| Sending a refused call again at once | The same `Not run:` text comes back | Wait out a slow task; report a modal dialog and stop |
| Wiring a material output by MCP and stopping there | Material and instances render black, no error anywhere | Import with `ImportGraph`, or re-apply from the material editor |
| Reading only `bSucceeded` from `ImportGraph` | An unmatched root pin is a warning; the material renders black | Read `diagnostics` too |
| Leaving a tool error uncaught in a script | The whole call fails and what the script built so far is lost | Catch it per item and return the failures in the result |
| Judging a render from one capture of an animated material | Time alone makes captures differ | Capture reference → target → reference in one call |
| Reading only the failure line of the log | The cause sits on the indented lines below it | Read the lines after `[AssetLog] … Failed to compile` |
