# Designing PCG graphs

Source paths below are relative to `Engine/Plugins/PCG/Source/PCG/`. Read them when a rule needs
its edge cases.

## Layers as subgraphs

- **Put each layer of a layout in its own subgraph** (ground slabs, edge trim, scatter, props) and
  wire the layers together in a parent graph. A layer in its own graph can be swapped, disabled or
  run alone, and its parameters stay local to it.
- **Define a subgraph's interface on its Input and Output nodes.** The subgraph node's pins mirror
  the pins of those two nodes (`Private/PCGSubgraph.cpp`, `Public/PCGInputOutputSettings.h`).
  Give each pin a name and a specific type (Point, Spatial, Param) instead of Any, so a wrong
  connection is refused when it is made. Mark an input Required when the layer is meaningless
  without it: an unwired required pin culls every task inside the subgraph.
- **A subgraph is static unless its `SubgraphOverride` pin is connected.** A static subgraph is
  inlined into the parent at compile time and takes part in culling. Connecting
  `SubgraphOverride` (choosing the graph asset from data) makes it dynamic: it is scheduled at run
  time and blocks static culling around it. Use dynamic only when the graph asset itself is data.
- **A subgraph does not see its parent's parameters.** A Get Graph Parameter node reads the graph
  it sits in. Pass values down instead: the subgraph node shows one pin per parameter of the
  subgraph, named after it; wire the parent's Get Graph Parameter output into that pin. A pin
  left unconnected keeps the subgraph's own default.
  - The generic Get Graph Parameter (`Source` = Upstream or Root) can read an ancestor's
    parameter by name. It ties the subgraph to the parent's naming and errors when the name is
    missing, so use it only when threading a pin through many levels is impractical.
- **A recursive subgraph stops only when the data passed down is empty.** Recursion is always
  dynamic and has no depth limit. For a fixed depth, read Get Subgraph Depth and stop with a
  Branch.

## Graph parameters

- **Expose:** the seed, the variant selector, densities, widths, spacings, counts, on/off
  toggles, and every mesh or material slot. Give each a default that produces a sensible result
  on its own.
- **Types `SetGraphParams` can create:** Float, Double, Integer32, Integer64, Vector2, Vector,
  Vector4, Quaternion, Transform, String, Boolean, Rotator, Name, SoftObjectPath, SoftClassPath.
  Enum, Struct, Object and Text parameters cannot be made through the tool. A variant selector is
  therefore an Integer32 or a Name.
- **Mesh slots are `SoftObjectPath`**, with container `Array` for a list. `Object` or
  `SoftObject` arrays come out as `PropertyBagMissingObject` and reject every override. After
  creating one, `GetGraphSchema` should show the items titled `/Script/CoreUObject.Object`.
- **Read each parameter with a Get Graph Parameter node** and wire its output into the target
  node's override pin of the same property (see "Values from outside"). Do not wire it into `In`:
  there it arrives as data, and the node's setting keeps its typed value. A graph parameter with
  no Get Graph Parameter node does nothing.
  - The output is an attribute set with one entry. An array parameter becomes one entry per
    element (`Public/Elements/PCGUserParameterGet.h`, `ContainerExtractorBehavior`).
- **Vary results per placement through the instance, not the graph.** Each PCG volume's component
  holds its own parameter overrides (`SetGraphInstanceParams`), so several volumes can run one
  graph with different seeds and variants. To keep a named variant, save a Graph Instance asset.

## Choosing a variant

- **Branch** routes its input to `Output A` or `Output B` by `bOutputToB`. **Switch** routes by an
  Integer, String or Enum selection to one pin per option, with a `Default` pin for values not in
  the options. Wire a graph parameter into the selection's override pin (`bOutputToB`,
  `IntegerSelection`, `StringSelection`).
- **The unselected side does not run.** With a constant selection the compiler removes the other
  branches; with a selection driven by a pin the executor culls them at run time
  (`Private/Elements/ControlFlow/PCGBranch.cpp`, `PCGSwitch.cpp`). A downstream node that also has
  another active input still runs, without the culled data.
- **Select and Select (Multi) run every input chain** and forward one of them. Use them only to
  pick between cheap data, never to choose which layer to build.
- **Switch options are not overridable.** The set of variants is fixed in the node; adding a
  variant means editing the node and wiring its new pin.
- **Filter Data By Tag / Attribute / Index split data** into pins and run both sides. They select
  data, not work.

## Values from outside

- **Every property marked `PCG_Overridable` has an override pin named after its C++ property
  name.** Properties without the mark have no pin and can only be set on the node. The pin tooltip
  in the editor shows the exact name and type.
- **How a value is matched** (`Private/Metadata/Accessors/PCGAttributeAccessorHelpers.cpp`):
  - On a property's own pin, an attribute set with a single attribute applies whatever that
    attribute is called.
  - On the shared `Overrides` pin, the attribute name must equal the property name. One attribute
    set can then drive several properties.
  - Only the first attribute set and its first entry are read, unless the property is an array.
  - An Attribute Maths Op on attribute sets keeps its first input's attributes and adds the result,
    so its output carries two attributes and the pin looks the property name up. Write the result
    to an attribute named after the property (`OutputTarget` = `InRangeMin`) when it feeds a pin.
    Symptom: "Override pin 'X' is connected, but attribute 'X' was not found".
  - A missing name logs a warning and the property keeps its node value. Symptom: the parameter
    changes and the output does not.
- **Data Table Row To Attribute Set** turns one row into one entry; each struct field becomes an
  attribute of the same name. Its `RowName` is overridable, so a Name parameter wired there picks a
  row — a table of variants, each row naming the properties it sets through `Overrides`.
- **Create Constant** makes a one-entry attribute set of one typed value. Use it for a constant
  operand (Attribute Maths Op `InB`) or a fixed override.
- **Several rows of values** (one width per lane, one offset per band): put them on points. Create
  Points authors each point's position, scale, color, density and seed; copy a unit layout onto
  those points with Copy Points (see [nodes](nodes.md) "Copy Points"). An array graph parameter
  read by Get Graph Parameter also gives one entry per element.
- **Get Actor Property** reads a property of an actor in the level into an attribute set.

## Determinism

- **Seed of a node** (`Private/PCGSettings.cpp`, `GetSeed`): for a node that uses a seed, a hash of
  its own `Seed` and the PCG component's `Seed`. A node that does not use a seed gets a constant,
  so changing the component seed does not change it.
- **Same-type nodes start with the same `Seed`.** A new node's seed is a hash of its class name.
  Two Transform Points in one graph draw the same random sequence for the same point and move
  together. Give each its own `Seed`, or wire one from a parameter (`Seed` has an override pin).
- **Copies inherit their randomness from the target seeds.** Copy Points hashes each copy's seed
  from its source and target point seeds, so targets that share a seed give identical copies: every
  random node after the copy draws the same values on each target, and a pattern repeats once per
  target. Authored targets (Create Points rotated into sectors, all at the origin) easily share
  one: give each target point its own `seed`.
- **Point `$Seed` carries randomness per point.** Samplers set it from the cell or the position;
  Create Points sets it from the position when the authored seed is 0. Points at the same position
  get the same seed, and position seeds use whole centimetres, so points within one centimetre
  share a seed.
- **Order-independent nodes combine the node seed with each point's `$Seed`:** Transform Points,
  Select Points, Attribute Noise on points, the Static Mesh Spawner's weighted pick. Their result
  for a point does not depend on where it sits in the list.
- **Order-dependent nodes:** Random Choice (seeded from the first point) and Attribute Noise on an
  attribute set (seeded from the index). An upstream change in order changes their result. Give
  them a custom seed source made by Generate Seed with `HashEachSourceAttribute`.
- **Moving points does not change their seeds.** After Transform Points, downstream randomness
  still follows the old positions. Turn on `bRecomputeSeed`, or reseed with Mutate Seed.
- **Check it:** execute twice with one seed and compare `GetNodeDataView` output — it must match.
  Change the component seed — the seeded layers must change and the unseeded ones must not.
