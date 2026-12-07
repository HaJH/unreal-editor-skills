---
name: pcg-graph
description: >
  Use when building, changing, running or inspecting a PCG (Procedural Content Generation) graph
  in Unreal Engine 5.8: splitting a layout into subgraph layers, exposing graph parameters (seed,
  variant choice, density, width, mesh slots), choosing a variant with Switch or Branch, feeding
  values from a data table or attribute set, keeping placement deterministic, wiring native nodes
  (Attribute Maths Op, Create Points, Copy Points, Spatial Noise, Static Mesh Spawner and others),
  writing attribute selectors ($Position.Y, @Data, .Length), or driving the PCGToolset over the
  editor MCP (AddNode, ConnectNodePins, SetGraphParams, SpawnGraphInstance, ExecuteGraphInstance,
  GetNodeDataView). Also when a PCG node silently produces nothing, a parameter override is
  ignored, the layout changes between runs or looks the same for every seed, or GetNodeDataView
  or ExecuteGraphInstance returns an error. Not for generic editor MCP mechanics (refPath,
  set_properties, saving, batching scripts) - that is editor-mcp - and not for PCG BiomeCore,
  Shape Grammar or MeshPartition, which have their own engine-bundled skills.
---

# PCG Graph

Build a PCG graph as a template: one subgraph per layer (a part of the layout generated and tuned
on its own: ground slabs, edge trim, scatter), every tunable value a graph parameter,
every random node with a seed of its own. PCG fails quietly — a node with an unwired required
pin is culled with everything below it, an override that finds no attribute it can apply is
ignored, a filter's default drops half the points — so **read node output with `GetNodeDataView` after
every structural change.** A viewport that shows nothing does not say which node lost the points.

## Rules that apply to every task

- **Look pins and properties up by schema.** `GetNativeNodeSchema` for a native node,
  `GetGraphSchema` for a graph's parameters and Input/Output pins. The node schema leaves out
  override pins and `Seed`; see [toolset](references/toolset.md) "Pins the schema does not show".
- **Feed every required input pin.** The graph compiler removes a node whose required pin has no
  active connection, and every node that depends only on it — no error, no message. Symptom: a
  chain produces no data although each node looks configured.
- **Expose what a user may tune as a graph parameter and read it with a Get Graph Parameter
  node.** A value typed into a node can only be changed by editing the graph; a parameter can
  differ per volume. A node setting takes the value through its override pin; a value each point
  carries (a mesh path for the spawner) goes onto the points as an attribute. →
  [design](references/design.md) "Graph parameters", [patterns](references/patterns.md) "Mesh
  slots as parameters"
- **Give every seeded node a seed value of its own.** Same-type nodes start with the same seed, so
  their random draws move together. How each kind of data gets its per-element randomness is in
  [design](references/design.md) "Determinism".
- **When changing a graph that already runs in a volume, change one thing, execute, inspect.** A
  new graph is first run once it is wired and placed (→ [toolset](references/toolset.md) "Build
  loop"). `ExecuteGraphInstance` returns node warnings and errors as its result, not as a failed
  call — read the list every time.
- **Save what you change.** No PCGToolset tool saves; `CreateGraph` leaves an unsaved asset, and
  unsaved graphs do not appear in `ListAvailableSubgraphs`. Save with editor-mcp's
  `AssetTools.save_assets`.
- **Epic ships its own PCG agent skill with the engine.** Read it with
  `AgentSkillToolset.GetSkills` (`/PCGToolset/Skills/Skill_PCGGraphGeneration.Skill_PCGGraphGeneration_C`).
  Its primitive-subgraph and example-graph advice applies only when the PCGPrimitives plugin is
  enabled. Where it disagrees with this skill on selector strings, this skill follows the
  toolset source.

## Topics

| Topic | File | Read when |
|---|---|---|
| Graph design | [design](references/design.md) | Splitting layers, exposing parameters, choosing variants, feeding values from tables, making results repeatable |
| Native nodes | [nodes](references/nodes.md) | Using a node for the first time in a task, or a node's output is not what its settings suggest |
| Attribute selectors | [selectors](references/selectors.md) | Writing `InputSource`, `OutputTarget`, `ValueTarget` or any `$`/`@` string |
| PCGToolset over MCP | [toolset](references/toolset.md) | Creating, wiring, running or inspecting a graph through the editor MCP; any toolset error |
| Patterns | [patterns](references/patterns.md) | Sizes as ratios of one parameter, bands by distance, running sums, mesh slots as parameters, presets |

## Common mistakes

| Mistake | What happens | Instead |
|---|---|---|
| Leaving `InB` of a binary Attribute Maths Op unwired | The node and everything below it are culled, silently | Wire a Create Constant, or the same input as `InA` |
| Wiring Get Graph Parameter into a node's `In` pin | The value arrives as data, not as the setting | Wire it into the override pin named after the property |
| Choosing which layer to build with Select | Every input chain runs; Select only forwards one | Branch or Switch, which cull the unselected side |
| Two Transform Points (or two Attribute Noise) with default seeds | Both draw the same random sequence | Give the nodes different `Seed` values; when seeds come from parameters, wire a different value into each node |
| Mesh-list parameter typed `Object` or `SoftObject` | Instance overrides are rejected | `SoftObjectPath` with container `Array` |
| Setting a Static Mesh Spawner's meshes through `jsonParams` | `MeshSelectorParameters` is read-only to the tool | Set `MeshEntries` on the selector sub-object with `ObjectTools.set_properties` |
| Taking the first `GetNodeDataView` error as a graph fault | The first call only turns inspection on | `ExecuteGraphInstance`, then call it again |
| Sending selectors as `PCGBegin(name)PCGEnd` | The tool reads the plain string form | `$Position.Y`, `MyAttr`, `@Data.MyAttr`; read back with `GetNodeInfo` |
| Filtering Subdivide Spline output on `$Color` | `$Color` is never set there; the result changes from run to run | `bOutputDebugColorAttribute` and the `DebugColor` attribute ([nodes](references/nodes.md) "Grammar subdivision") |
| Copy Points onto authored targets that share one seed | Every random node after the copy repeats the same draw on each target | A distinct `seed` per target point ([design](references/design.md) "Determinism") |
| Trying values on a volume and setting them back by hand | The overrides stay; later graph defaults never show on that volume | `ResetGraphInstanceParams` ([toolset](references/toolset.md) "Graph parameters") |
