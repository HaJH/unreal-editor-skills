# PCGToolset over the editor MCP

The toolset is `PCGToolset.PCGToolset` (source:
`Engine/Plugins/Experimental/Toolsets/PCGToolset/Source/PCGToolset/Private/PCGToolset.cpp`).
Calling tools, object references, `ObjectTools`, saving and batching scripts are editor-mcp's
topics; this file covers what is specific to PCG.

## Build loop

1. **Read before writing.** `GetGraphStructure` for an existing graph; `GetNativeNodeSchema` for
   every node type you may add; `GetGraphSchema` for a subgraph you will place.
2. **Create.** `CreateGraph` makes an asset and leaves it unsaved. Save it before placing it as a
   subgraph anywhere: `ListAvailableSubgraphs` lists only saved graphs.
3. **Add nodes with their settings in one call.** `AddNode(nativeNodeType, nodeName,
   jsonParams …)`. A node whose `jsonParams` fail is removed again, so a failed call leaves no
   half-configured node.
4. **Connect.** `ConnectNodePins` (see "Connecting").
5. **Parameterise.** `SetGraphParams`, then one Get Graph Parameter node per parameter, wired into
   override pins.
6. **Place once.** `SpawnGraphInstance` creates a PCG volume. It can report an error after the
   volume already exists (a parameter that failed to set); check `ListGraphInstances` before
   spawning again, or you get duplicates.
7. **Run.** `ExecuteGraphInstance`. It blocks until generation ends and returns the node warnings
   and errors as a list; an empty list means no messages.
8. **Inspect.** `GetNodeDataView` on the nodes whose output matters.
9. **Save** the graph and the level.

Build a whole graph in one `ProgrammaticToolset` script where possible (editor-mcp, scripting).
Any error raised inside the script fails the whole call, side effects included.

## Node types

- `nativeNodeType` is the node's **display title** as `ListNativeNodes` prints it ("Copy Points",
  "Attribute Maths Op"), not the class name. Only nodes from the PCG module itself can be added.
  `ListNativeNodes` without `bCommonOnly: false` shows a shortlist.
- **Get Graph Parameter:** add it with `jsonParams` `{"PropertyPath": "<parameter name>"}`; its
  output pin is `Out`. Two node classes share this title, and the tool makes the generic one, whose
  parameter is set by `PropertyPath`. Its output attribute is named `None` unless
  `OutputAttributeName` is set, so a node reading it selects `@Last` (Attribute Maths Op
  `InputSource2: "@Last"` for a parameter on `InB`), and the shared `Overrides` pin, which matches
  by name, needs `OutputAttributeName` set to the property name.
- **Subgraphs:** `AddSubgraphNode(graph, subGraphForNode, …)`. Its `jsonParams` set the
  subgraph's graph parameters, not node settings.

## jsonParams

- **`GetNodeInfo` lists only values that differ from the default.** A key you sent that is
  missing there was either refused or equal to the default; check the default in the schema before
  resending it.
- **Keys are C++ property names** (`bCopyEachSourceOnEveryTarget`, `PointsPerSquaredMeter`),
  matched without case. Display names do not work.
- **An unknown top-level key fails the call; an unknown key inside a struct is ignored silently.**
  Read the node back with `GetNodeInfo` — `paramOverrides` lists every value that differs from
  the default — and check nested values there.
- **Nested settings are objects:** `{"Parameters": {"PruningType": "SmallToLarge"}}` for Self
  Pruning, `{"SamplerParams": {...}}` for Spline Sampler.
- Enums by name (`"Operation": "Multiply"`). Arrays replace the whole array. Selectors as plain
  strings ([selectors](selectors.md)).
- **`Seed`** is missing from the node schema but can be written: `{"Seed": 1234}`.
- **Node comments** (`nodeComment`, `SetNodeComment`): put real line breaks in the string; `\n`
  escapes are stored as the two characters.

## Pins the schema does not show

`GetNativeNodeSchema` lists a node's data pins only. Every node also has:

- an `Overrides` pin, which takes one attribute set for several properties;
- one override pin per `PCG_Overridable` property, labelled with the C++ property name
  (`IntegerSelection`, `Seed`, `RowName`). When two nested properties share a name, the label is
  the full path `Struct/Property`.

`ConnectNodePins` accepts these labels like any other.

## Connecting

- Labels must match exactly.
- When the types need it, the tool inserts a filter or conversion node and returns the nodes it
  added. Read the return and include them in the layout.
- Connecting into a pin that takes a single connection silently removes the edge it had.

## Graph parameters

- `SetGraphParams` entries: `name`, `type`, `containerType`, `description`, `defaultValueJson`.
  Omit `defaultValueJson` for the type's zero value. Types: [design](design.md) "Graph
  parameters".
- `SetGraphInstanceParams` / `SpawnGraphInstance` values are a JSON object of name → value:
  numbers, booleans, strings, enum names; soft object paths as plain strings with the object name
  (`"/Game/Kit/SM_Slab.SM_Slab"`); arrays as JSON arrays of those. Names that are not parameters of
  the graph are skipped without error — read back with `GetGraphInstanceParams`.
- `ResetGraphInstanceParams` returns a parameter to the graph default.
- **An override stays an override after you set it back to the default value.** The volume keeps
  it, so a later change of the graph default does not reach that volume. Symptom: the graph
  default changed and the output did not. After trying values on a volume, end with
  `ResetGraphInstanceParams` on the names you touched, and check `GetGraphInstanceParams`.

## Static Mesh Spawner meshes

`MeshSelectorParameters` is a read-only sub-object to `jsonParams`. To set the mesh list:

1. Leave `MeshSelectorType` at the weighted selector, or set it with a class path
   (`"/Script/PCG.PCGMeshSelectorWeighted"`), which rebuilds the sub-object.
2. `GetNodeInfo` on the node; `paramOverrides.meshSelectorParameters` holds the sub-object's
   `refPath`.
3. `ObjectTools.set_properties` on that path:
   `{"MeshEntries": [{"Descriptor": {"StaticMesh": "/Game/Kit/SM_Slab.SM_Slab", "OverrideMaterials": ["/Game/Kit/MI_Grey.MI_Grey"]}, "Weight": 1}]}`.
4. Read it back with `ObjectTools.get_properties`.

For meshes that change per volume, use a `SoftObjectPath` parameter and the ByAttribute selector
instead of rewriting entries.

The category selector: set `"MeshSelectorType": "/Script/PCG.PCGMeshSelectorWeightedByCategory"`
in `AddNode`'s `jsonParams`, then `set_properties` on its sub-object with
`{"CategoryAttribute": "Tier", "Entries": [{"CategoryEntry": "0", "WeightedMeshEntries": [{"Descriptor": {...}, "Weight": 1}]}]}`.

## Inspecting output — GetNodeDataView

- **The first call turns inspection on and returns an error** ("No execution data … call this
  tool again"). Run `ExecuteGraphInstance`, then call it again.
- **It shows the last execution, not the current parameters.** After `SetGraphInstanceParams`
  run `ExecuteGraphInstance` before reading, or the view still holds the previous values.
- **Finding where points disappear:** read the element count of each node along a chain in one
  script and lay them side by side; the node after which the count drops is the one to inspect.
- **Inspection belongs to the graph asset.** When several volumes use one graph, inspect one
  volume at a time and wait for each call; overlapping calls on volumes of the same graph freeze
  the editor.
- Narrow the result: `attributeName` (`"$Position"`, `"MyWidth"`) and `startIndex` / `endIndex`.
- Output: JSON with `data_version` and `element_0`, `element_1` … keyed by selector; vectors as
  arrays; several data on the pin come as a JSON array.
- A node that ran more than once in one generation (inside a loop, or a subgraph used twice)
  cannot be inspected this way.
- `pinLabel` defaults to `Out`; nodes with other outputs (`InsideFilter`, `Output A`) need it set.

## Execution problems

- **Check the open level before touching a volume.** `SceneTools.get_current_level` first. Running
  or editing a volume of a level that is not open loads that level's package and marks it
  modified; opening the level afterwards asks to discard a package that cannot be unloaded, and
  closing that dialog can crash the editor with "World Memory Leaks". Open the volume's level
  with `EditorAppToolset.OpenEditorForAsset` before any call on the volume.

- **"Failed to call Execute on instance …"**: generation did not start. Most often a generation is
  still running — a volume regenerates after a graph edit — and calling again succeeds. In a
  script, `ExecuteGraphInstance` right after `UpdateNode` or `ResetGraphInstanceParams` in the same
  call fails this way; put it in the next call. Right after `SetGraphInstanceParams` it works. If
  it keeps failing, the component is deactivated, has no graph, or has invalid bounds.
- **Messages in the result** name a reporter node. Epic's bundled skill warns that they are an
  unreliable guide to a fix: inspect the reporter node's inputs with `GetNodeDataView` before
  changing the graph.
- **No output and no messages:** look for a required pin without an active connection (culled
  chain) or a filter that removed everything — inspect from the top of the chain down.

## Other tools

- `AddCommentBox` returns the box's id, a GUID string; `RemoveCommentBox` and `UpdateCommentBox`
  take it. Keep the ids with whatever records a build, so a rebuild can replace its own boxes.
- `UpdateCommentBox` resets the box color to white unless `color` is passed every time.
- A box's comment is its title. Zoomed out, the editor draws comment titles large and unwrapped,
  so long titles of neighbouring boxes run into each other: keep the first line short.
- `DrawSpline` waits for a person to draw in the viewport; it does not work unattended.
- `PCGSpatialToolset.RunPCGInstantGraph` runs a graph once into the level without a volume, with
  parameters as a string map.
- Example and primitive graphs (`/PCGPrimitives/...`) exist only when the PCGPrimitives plugin is
  enabled. The directories the toolset scans are set in Project Settings > Plugins > PCG Toolset.
