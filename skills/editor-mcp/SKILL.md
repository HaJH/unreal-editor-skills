---
name: editor-mcp
description: >
  Use when driving a running Unreal Editor through its MCP server (the engine's
  ModelContextProtocol plugin: call_tool, describe_toolset, execute_tool_script,
  SlateInspectorToolset, MaterialTools, MaterialInstanceTools, ObjectTools,
  AssetTools, CaptureAssetImage) to create or edit assets, paste T3D into an
  asset editor, change material instances, or confirm a material still renders.
  Also when an MCP edit reports success but the result is wrong: a material or
  its instances render black or flat grey, a script call fails although the
  error was caught, set_properties or a property read refuses a name, a pasted
  graph or a closed editor tab loses changes. Not for headless
  -run=pythonscript or Rider ue_execute_python, and not for authoring graph
  T3D (unreal-graph).
---

# Editor MCP

The editor MCP runs tools inside the user's live editor. Most of its failures are quiet: a call returns
`true`, the asset reads back correct, and the result is still wrong. **Read back every change, and check
renders and the output log yourself** — a successful return is not evidence.

## Rules that apply to every task

- **Find tools by schema, not memory.** `list_toolsets` → `describe_toolset` → `call_tool(toolset_name, tool_name, arguments)`.
  `describe_toolset` lists each tool under its full dotted name (`editor_toolset.toolsets.material.MaterialTools.recompile`,
  `EditorToolset.EditorAppToolset.CaptureAssetImage`); `call_tool` takes the toolset name plus the last segment,
  and `execute_tool` inside a script takes the full name. Argument names come from the schema.
- **Argument shapes that trip calls:** an object is `{"refPath": "/Game/Dir/Asset.Asset"}` (sub-objects append
  `:Name`). `ObjectTools.get_properties(instance, properties=[…])` returns a JSON string to parse.
  `ObjectTools.set_properties(instance, values)` takes `values` as a **JSON string** of property → value,
  e.g. `"{\"MaterialDomain\": \"MD_UI\", \"BlendMode\": \"BLEND_Translucent\"}"`.
- **Property names are the C++ `UPROPERTY` names** (`MaterialDomain`, `ParameterGroupData`), not Python names.
  Unknown names fail the call.
- **Save what you change** with `AssetTools.save_assets` (paths, or an empty list for every dirty asset), then
  confirm with `is_dirty` and on disk. An editor crash loses everything unsaved — the user's work included,
  so get their go-ahead before writing into their editor.
- **Keep an asset's editor closed while changing that asset through MCP.** An open asset editor holds its own
  copy and writes it back on Apply, discarding the MCP edit.
- **Import material graphs with `ImportGraph` when the AgentEditorTools plugin is there** — no asset
  editor, no Apply. Without it, after changing a material graph through MCP, re-apply it from the material
  editor. See [materials](references/materials.md).
- 나이아가라 모듈·동적 입력·함수 그래프도 같은 `ImportGraph`로 넣는다. 스크래치 패드 경로와 클립보드 형식은 [그래프 가져오기](references/materials.md#나이아가라-스크립트-그래프)에서 확인한다.
- **Verify renders by capture, read through a script, never by eye on a screenshot.** See
  [verification](references/verification.md).
- **When a call does not return, look for a modal dialog before calling again.** A dialog blocks the game
  thread, so every MCP call hangs behind it. With the AgentEditorTools plugin its title and text are logged
  to `<Project>/Saved/AgentEditorTools/ModalDialogs.jsonl`. Report the dialog to the user instead of
  closing it: its buttons can discard their unsaved work.

## Topics

| Topic | File | Read when |
|---|---|---|
| Batching calls in one script | [scripting](references/scripting.md) | More than a few calls, or a call that must not abort the batch |
| Clicking and typing in editor UI | [slate](references/slate.md) | Pasting T3D without the plugin, pressing Apply, closing tabs, anything only the UI can do |
| Material graphs and instances | [materials](references/materials.md) | Importing or pasting a graph, wiring the output, group order, instance switches |
| Checking the result | [verification](references/verification.md) | Before saying a material or instance "works"; comparing level captures before and after an edit; reading compile failures |
| Saving, moving, deleting assets | [assets](references/assets.md) | Renames, cleanup, finding what still references an asset |

## Common mistakes

| Mistake | What happens | Instead |
|---|---|---|
| Trusting `true` from a write | The value was refused or overwritten later | Read it back with the matching getter |
| Wiring a material output by MCP and stopping there | Material and instances render black, no error anywhere | Import with `ImportGraph`, or re-apply from the material editor |
| Reading only `bSucceeded` from `ImportGraph` | An unmatched root pin is a warning; the material renders black | Read `diagnostics` too |
| Calling tools in a script with try/except around a risky one | The whole script call still fails and its result is lost | Filter names first (`list_parameters`) |
| Judging a render from one capture of an animated material | Time alone makes captures differ | Capture reference → target → reference in one call |
| Reading only the failure line of the log | The cause sits on the indented lines below it | Read the lines after `[AssetLog] … Failed to compile` |
| Reading a Blueprint graph with `BlueprintTools.read_graph_dsl` or `get_node_type_pins`, or with the first `find_node_types` call after the editor starts | They create and delete nodes in the graph, so a Blueprint that was only read is marked modified and shows up in Save Content | Read with `AgentBlueprintReadTools.read_graph_dsl_unmodified` when the AgentEditorTools plugin is there, else with `find_nodes` and `get_node_infos`. `load_asset`, `list_graphs` and `list_variables` leave it unmodified. Keep `read_graph_dsl` for a script you will edit and write back |
