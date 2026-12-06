# Patterns

Recipes for layout mechanics that come up repeatedly. Each names the nodes and the attribute names
that must line up; node details are in [nodes](nodes.md). Recipes marked *not run* are assembled
from engine source and have not been executed — run them once and inspect with
`GetNodeDataView` before building on them.

## Derived values: one size, the rest as ratios

Expose one absolute size (a radius, a length) and express the dependent boundaries as ratios of
it; keep the sizes of individual pieces absolute. Then the layout scales by one parameter, and the
pieces keep their real-world size.

1. Get Graph Parameter for the size and for the ratio.
2. Attribute Maths Op `Multiply`: size into `InA`, ratio into `InB`, with `InputSource2` `@Last`
   (the parameter's attribute is named `None`; [toolset](toolset.md) "Node types"). Both are
   one-entry attribute sets, so the result is one entry.
3. Wire `Out` into the target property's override pin.

A property's own pin accepts any attribute name only when the set holds a single attribute. With
the default `OutputTarget` (`@Source`) the result overwrites the `InA` attribute and the set keeps
one attribute. A named `OutputTarget` adds a second attribute beside the `InA` one; then give it
the target property's name, or the pin finds nothing to apply.

## Bands by distance, without a loop

Number concentric bands (steps, rings, zones) by computing an index per point:

1. **Distance:** `Source` = the points, `Target` = a single centre point (Create Points). Writes
   `Distance`.
2. Attribute Maths Op `Divide`: `InA` = points (`InputSource1` = `Distance`), `InB` = band width
   (attribute set). `OutputTarget` = `BandF`.
3. Attribute Maths Op `Floor` on `BandF` → `Band`.
4. Use `Band`: multiply by a step height into `$Position.Z`, or split with Filter Attribute
   Elements by Range for per-band treatment.

Any number of bands comes out of one chain; the band count follows from the size and width
parameters. Bands of unequal width need a running sum (next section).

## Running sums (stacking rows of different width)

Most nodes see each element on its own and cannot add up the widths before it. Choose by where the
widths come from:

- **Pieces laid end to end along a line:** Subdivide Spline or Subdivide Segment ([nodes](nodes.md)
  "Grammar subdivision"). Each module starts where the previous one ended; the grammar picks the
  sizes, in order or at random. Try this first.
- **Widths known when authoring:** precompute the offsets outside the graph and feed them in — as
  point positions in Create Points, or as rows of a data table (one offset column). Simplest and
  fully deterministic.
- **Widths drawn inside the graph that no grammar can express:** a **Loop** node (*not run*). Loop runs a
  subgraph once per data on its loop pin; a pin marked as a feedback pin receives the previous
  iteration's output of the same name (`Public/Elements/PCGLoopElement.h`, `FeedbackPins`). Carry
  the running offset as a one-entry attribute set on the feedback pin, add the row's width in each
  iteration, and output it again. Split the rows into one data each first (Attribute Partition on
  the row index).
- **Heavy or reused logic:** a custom node — a Blueprint element run by the Execute Blueprint
  node, or a C++ settings class. PCGToolset can add only nodes from the PCG module itself, so a
  custom node has to be placed by hand or by editor scripting.

## Mesh slots as parameters

**One mesh per slot (*not run*):**

1. Graph parameter `SlabMesh`, type `SoftObjectPath`.
2. Get Graph Parameter `SlabMesh` → **Add Attribute** `Attributes` pin; Add Attribute's `In` = the
   points. It writes the path onto every point (set `InputSource` `@Last` — the parameter's
   attribute is named `None` — and `OutputTarget` `MeshPath`).
3. Static Mesh Spawner with `MeshSelectorType` ByAttribute, `AttributeName` `MeshPath`.

**A pool of meshes with weights:** keep the Weighted selector and write its `MeshEntries` per graph
(see [toolset](toolset.md) "Static Mesh Spawner meshes"). A `SoftObjectPath` array parameter gives
one entry per mesh (Get Graph Parameter flattens arrays), which Match And Set Attributes with
`bMatchAttributes` off can assign at random per point (*not run*); weights then need their own
attribute on those entries.

Material slots work the same way: a path attribute per point plus the spawner's
`bUseAttributeMaterialOverrides` and `MaterialOverrideAttributes`.

## Presets and variants

A preset is a set of parameter values; a variant is a different structure. Keep them apart:
presets vary values in one graph, variants switch branches inside it.

- **Variant structure:** an Integer32 or Name parameter wired into a Switch's selection; each
  option pin leads to that variant's layers ([design](design.md) "Choosing a variant").
- **Presets as volumes:** one PCG volume per preset, each with its own overrides
  (`SetGraphInstanceParams`). Fully reachable through PCGToolset; switch by toggling which volume
  is visible or generated.
- **Presets as data-table rows:** a table whose columns are named after the graph's derived
  properties, picked by a Name parameter on Data Table Row To Attribute Set's `RowName`, wired into
  `Overrides` pins. Presets live in one reviewable table; adding a preset adds a row.
- **Presets as Graph Instance assets:** a `PCGGraphInstance` asset points at the graph and stores
  only the parameters it overrides; instances can point at instances. The editor creates them from
  the graph's context menu (factory `UPCGGraphInstanceFactory`). PCGToolset has no tool to edit an
  instance asset's overrides — its parameter tools act on volumes — so create and tune these in the
  editor, then assign one to a volume's component.
