# Material graphs and instances

Graph structure is best imported as T3D (unreal-graph emits it). MCP calls handle what T3D cannot carry
and everything on instances.

## Importing a graph — `ImportGraph`

When the project has the AgentEditorTools plugin (https://github.com/HaJH/AgentEditorTools), its toolset
`AgentEditorToolsToolset.AgentEditorToolset` has `ImportGraph(assetPath, t3DFilePath, bReplace, bSave)`.
Check with `list_toolsets`.

1. Build and save material functions before the material that calls them — a function call takes its pins
   from an existing asset.
2. Create the material, set its properties (domain, blend mode) to match the reference asset by reading
   both with `ObjectToolset.GetProperties` and writing only the differences. T3D carries the graph only.
3. `ImportGraph` with the T3D file's absolute path; `bReplace` to clear the existing graph first. It works
   without an asset editor, wires the root output from the T3D's root node, recompiles the same way the
   editor's Apply does, and saves only that asset. The material renders without opening or applying in the
   editor.
4. Read the returned JSON's `diagnostics` as well as `bSucceeded`. `UnmatchedRootPin`, `NoRoot` and
   `CompileError` are warnings that leave `bSucceeded` true; a material with an unmatched root pin renders
   black. `EditorOpen` means the asset's editor is open — close it and call again.
5. Capture and confirm it renders ([verification](verification.md)).

## 나이아가라 스크립트 그래프

1. `ImportGraph`의 `assetPath`에 모듈·동적 입력·함수 스크립트 에셋 경로를 준다. 시스템 또는 이미터에 속한 스크래치 패드는 실제 스크립트의 전체 하위 객체 경로를 쓴다. 예를 들어 시스템 소유 모듈은 `/Game/Effects/NS_Example.NS_Example:ReadValues`다.
2. `t3DFilePath`에는 `NiagaraClipboardContent` 래퍼의 절대 경로를 준다. `ExportedNodes`를 Base64로 인코딩하기 전에 노드 텍스트에 `NiagaraNodeOutput` 블록을 넣고, 대상 출력 핀 이름과 원본 핀의 `LinkedTo`를 적는다. 에디터의 복사는 출력 노드를 생략한다.
3. `bReplace`는 기존 출력 노드를 유지하고 그래프의 나머지 노드를 교체한다. 결과의 `bSucceeded`와 `diagnostics`를 함께 읽는다. `NoRoot`는 출력 블록 누락, `UnmatchedRootPin`은 출력 연결 실패, `CompileError`는 컴파일 실패를 뜻한다. 호출 시스템을 로드한 상태에서 컴파일 결과와 스택 입력을 확인한다.
4. 모듈이 읽을 데이터 인터페이스 사용자 파라미터가 필요하면 같은 타입의 스택 입력을 `Linked`로 설정하고 `User.<이름>`을 지정한다. 엔진이 연결한 타입으로 파라미터를 만든다.

## Pasting a graph — without the plugin

1. As step 1–2 above.
2. Open its editor, focus the graph, `Ctrl+A` + `Delete` when replacing, `Ctrl+V`, Apply, save, close
   ([slate](slate.md)).
3. Wire the output (below), then re-apply.

The pasted `MaterialOutput` is dropped — Unreal keeps one root per material — so the root is wired
separately.

## Root output and MCP edits

`ImportGraph` wires the root itself and needs none of this. It applies to wiring the root with
`MaterialToolset` calls.

- **After wiring the root through MCP (`ConnectToOutput` + `Recompile`) on a material that has been
  applied from its editor, re-apply it from the editor.** Without the re-apply the material reads back
  correctly (`GetPropertyInput` shows the wire), `Recompile` raises nothing, the log has no failure, and it
  renders black, together with every instance. Symptom: material and instances uniformly black with a clean log.
  The sequence:
  1. Editor closed. MCP edits (`ConnectToOutput`, …), `Recompile`, `SaveAsset`.
  2. Open the editor. In Details toggle a boolean twice so its value is unchanged — e.g. *Enable Tessellation*.
     Apply lights up ([slate](slate.md)).
  3. Apply, `SaveAsset`, close the editor (any later MCP edit needs it closed again).
  4. Capture and confirm it renders ([verification](verification.md)).
- Only root wiring was seen to need this. For other graph edits through MCP on an applied material, capture
  right after; if it is black, do steps 2–4.
- Keep the editor closed while making the MCP edits; an open editor writes its own copy back on Apply.
- `NamedRerouteUsage.Declaration` cannot be set through MCP (protected). To feed the root from a named
  reroute, connect the `NamedRerouteDeclaration` node itself — it passes its input through.
- `GetExpressions` returns each node as a `refPath` of the form `<Package>.<Material>:<ExpressionName>`.
  Comment boxes are not in the list.

## Group order — `ParameterGroupData`

- It lives on the editor-only data object: `<Package>.<Material>:<Material>EditorOnlyData`.
- Each entry is `{"groupName": "Effect | Mask", "groupSortPriority": 17}`. Write it with
  `ObjectToolset.SetProperties(instance={"refPath": "…:<Material>EditorOnlyData"}, values="{\"ParameterGroupData\": [ … ]}")`.
- `SetProperties` refuses to change an array's size and elements in one write ("insertion points are
  ambiguous"). Write `[]` first, then the full list.
- It is not graph structure — it needs no re-apply of its own — but compiling rebuilds the list (groups
  without parameters drop out). Read it back after the next compile or Apply; if the priorities came back
  reset, write the list again.

## Material functions

- A material function opened in its editor gets a default output `Result`. Delete it when the function
  declares its own outputs; left in place it fails the preview with `Missing function output 'Result'`.
- Function editor previews of a function with StaticBool inputs fail to compile (`Missing Preview connection
  for function input …`). That is the preview only; the calling material is what counts.
- Drive a StaticBool function input from a `StaticBool` constant or a `StaticBoolParameter`. A
  `StaticSwitchParameter` there fails with `(Node StaticSwitchParameter) Missing A input` once an instance
  turns that path on — unreal-graph:material-graph covers the authoring side.

## Instances

- `MaterialInstanceToolset.ListParameters(material)` gives the names and types the parent exposes, as
  `[{"type": "Scalar" | "Vector" | "Texture" | "StaticSwitch", "name": "…"}]`. Query only those: a getter on
  a name that is not a parameter of that type errors. The getters and setters take a
  `MaterialInstanceConstant` and refuse a plain material. The list has no filter and a large master
  returns hundreds of entries — call it from a script and return only the names the task needs.
- `SetParent` keeps overrides whose names still exist in the new parent.
- `SetStaticSwitchParameter` recompiles that instance's permutation each call; shaders arrive
  asynchronously, so captures right after show the default material (see [verification](verification.md)).
- Overrides of parameters the parent no longer has are dropped. When a parent's switches are renamed or
  split, dump every instance's values first, then write them onto the new names.
