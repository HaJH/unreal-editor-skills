# Native nodes

Pin labels and property names as the source defines them (`Engine/Plugins/PCG/Source/PCG/`,
headers under `Public/Elements/`). `GetNativeNodeSchema` is the live check; this file is for the
behaviour the schema does not show. Shared pin labels: `In`, `Out`, `Overrides`.

## Attribute operations

### Attribute Maths Op (and every metadata op: Boolean, Compare, Vector, Trig, Rotator, Transform, String)

- **Every input pin is required.** A binary operation with `InB` unwired is culled together with
  everything below it. Wire a Create Constant, or wire the same data into `InA` and `InB` and pick
  each operand with `InputSource1` / `InputSource2`. Inline pin defaults exist in the editor but
  are not reachable from tools.
- **Pin names:** unary operations use `In`; Clamp uses `In`, `Min`, `Max`; Lerp uses `InA`,
  `InB`, `Ratio`; other binary and ternary operations use `InA`, `InB`, `InC`. Output `Out`.
- **Set `Operation` explicitly.** The node only exists as preconfigured entries, one per
  operation; a node made by class has whatever default the class gives.
- **Operations** (`Public/Elements/Metadata/PCGMetadataMathsOpElement.h`): unary `Sign`, `Frac`,
  `Truncate`, `Round`, `Sqrt`, `Abs`, `Floor`, `Ceil`, `OneMinus`, `Inc`, `Dec`, `Negate`; binary
  `Add`, `Subtract`, `Multiply`, `Divide`, `Max`, `Min`, `Pow`, `Modulo`, `Set`; ternary `Clamp`,
  `Lerp`, `MulAdd` (A + B·C), `AddModulo`. Look here before building a chain: `OneMinus`, `MulAdd`
  and `Clamp` each replace two or three nodes.
- `Frac` is `x − floor(x)`, so it returns 0..1 for negative input as well; no offset is needed
  to wrap an angle.
- **Output** is a copy of the first spatial input plus the result attribute at `OutputTarget`
  (default `@Source`, the first input's selector).
- **Cardinality:** data counts must be 1:N, N:1 or N:N, and a single element broadcasts. A
  one-entry attribute set therefore works as a constant against every point.
- Divide by zero returns 0.

### Attribute Remap

- Maps `InRangeMin..InRangeMax` to `OutRangeMin..OutRangeMax`, or along a curve.
- `bClampToUnitRange` clamps to 0..1, not to the out range.
- Use it to widen a narrow noise output (see Spatial Noise).

### Attribute Noise

- Writes random values in `NoiseMin..NoiseMax` (Set, Minimum, Maximum, Add, Multiply).
  `InputSource` defaults to `$Density`, and the result is clamped when the target is `$Density`.
- Seeded per point from `$Seed`; on an attribute set, from the index.

### Create Constant / Add Attribute

- **Create Constant:** no input; one Param output with one entry. Type and value live in
  `AttributeTypes` (`Type` plus `DoubleValue`, `VectorValue`, `NameValue` …). Set `OutputTarget`,
  or the attribute is called `None`.
- **Add Attribute:** stamps an attribute onto each input, from its own constant or from an
  attribute set on its `Attributes` pin.

### Attribute Select / Reduce / Partition

- **Select:** the min, max or median along an axis; outputs `Attribute` (Param) and `Point`.
- **Reduce:** average, min, max, sum or join of one attribute into an attribute set. A `None`
  output name does not fall back to the input name; set it. On empty input it fails with an
  error ("could not create attribute"); a value whose source can be empty (a tier a count leaves
  out) is better computed from the parameters it derives from.
- **Partition:** splits data into one data per distinct attribute value.

## Points

### Create Points

- No input. `PointsToCreate` is an array of point structs; each point has its own transform,
  bounds, color, density and seed. Use it to author a small set of rows or anchors whose values
  differ per point.
- A point with seed 0 gets a seed from its position.
- **Points that will be a Copy Points `Source` go in `CoordinateSpace` World**, with positions
  written relative to the origin. In LocalComponent space they already carry the volume's offset,
  and Copy Points adds the target's position on top — a volume away from the origin then gets its
  offset twice.

### Create Points Grid

- `GridExtents` (half size) and `CellSize`. Point extents become half the cell size, whatever the
  header comment says.

### Copy Points

- Copies every point of `Source` onto every point of `Target`. Both pins are required.
- **`bCopyEachSourceOnEveryTarget` is on by default:** N source data × M target data. Turn it off
  for N:N, N:1 or 1:N; other counts error.
- **Transform** (`Private/Elements/PCGCopyPoints.cpp`): the output is the source transform times
  the target transform. With `ScaleInheritance` Relative (default), a target's scale stretches both
  the source layout's positions and each copied point. A unit-sized source layout copied onto
  targets of different scale gives layouts of different size.
  - With `ScaleInheritance` Source and `bApplyTargetScaleToPositions` on, positions stretch but
    each point keeps its own scale — spacing grows without stretching the pieces. Rotation has the
    same pair.
- Color Relative multiplies; seed Relative hashes source and target seeds. Density and bounds
  come from the source.

### Transform Points

- Random offset, rotation and scale per point, seeded from node `Seed` and `$Seed`. An offset that
  is not absolute is rotated by the point's rotation.
- `bRecomputeSeed` resets `$Seed` from the new position.

### Duplicate Point

- Repeats each point `Iterations` times along `Direction`, stepping by the point's bounds size.
  Keeps the source point unless `bOutputSourcePoint` is off.

### Attribute Cast

- Converts `InputSource` to `OutputType` and writes it to `OutputTarget`.

### Bounds Modifier / Extents Modifier

- Change a point's local bounds: Set, Intersect, Include, Translate, Scale (default Scale, with
  identity values). Extents are half sizes.

## Sampling and noise

### Surface Sampler

- `PointsPerSquaredMeter` sets density, but the cell is never smaller than twice
  `PointExtents`, so large extents cap the density.
- Without a `Bounding Shape`, the actor's bounds limit sampling.

### Spatial Noise

- Writes noise into `ValueTarget` (default `$Density`). Modes: Perlin2D, Caustic2D, Voronoi2D,
  FractionalBrownian2D, EdgeMask2D. A `None` target writes nothing, silently.
- **Perlin2D stays near 0.5.** The output is a sum of octaves around 0.5 and never reaches 0 or 1;
  `Contrast` 1 applies no stretch. Widen it with Attribute Remap before thresholding.
- **Measure the range before choosing thresholds.** How far the values spread depends on the
  transform scale and the area sampled, and a range noted for one setup does not hold for another.
  Read the noise attribute with `GetNodeDataView` over the real points and set the thresholds from
  that; a threshold outside the measured range turns the feature fully on or fully off.
- **Scale:** at `Transform` scale 1, one noise feature spans about a hundred metres. Raise the
  `Transform` scale for smaller features.
- The node seed only shifts the noise; the value itself comes from position.

### Density Filter

- Keeps points with density in `LowerBound..UpperBound`. **`LowerBound` defaults to 0.5**, so an
  untouched node drops roughly half of uniformly random points.

### Filter Attribute Elements / by Range

- Split by comparing an attribute with a constant or with another data's attribute. Outputs
  `InsideFilter` and `OutsideFilter`.

### Self Pruning

- Removes overlapping points. **Its settings are nested under `Parameters`**
  (`Parameters.PruningType`, `Parameters.RadiusSimilarityFactor`); the flat names are deprecated.
- With `bRandomizedPruning` (default), ties are broken by `$Seed`.

### Spline Sampler

- Settings are nested under `SamplerParams` (`SamplerParams.Mode`, `SamplerParams.Dimension`).
- Seeds from position by default, or from an external seed and the sample index.

## Grammar subdivision

### Subdivide Spline / Subdivide Segment

Cut a spline or a segment into modules laid end to end by a grammar string. Each module has a
symbol and a size (`ModulesInfo`, or attributes with `bModuleInfoAsInput`). This is the node for
stacking pieces of different sizes along a line: each module starts where the previous one ended,
so no running sum is needed.

- **Grammar** (`Private/Grammar/PCGGrammarParser.cpp`):
  - `[A,B]` sequence, in order.
  - `{A:2,B:1}` stochastic, a weighted random pick.
  - `<A,B>` priority, the first module that fits.
  - After a module or group: `*` repeats as many times as fit, `+` at least once, a number that
    many times.
  - `{...}*` picks again on every repetition. `<A,B>*` always yields the first module that fits —
    it is not random.
- **Grammar from a parameter:** wire a String graph parameter into the `GrammarString` override pin.
- **Output points:** at the middle of each module, with X bounds half the module size, rotation
  along the spline (a line along Y gives yaw 90) and Z at half the module height. Read the size with
  `$ScaledLocalSize.X`, or from the `Size` attribute (on by default; `bOutputSizeAttribute`). The
  symbol is in the `Symbol` attribute.
- **Telling modules apart downstream:** the node leaves `$Color` unset — a filter on `$Color`
  reads whatever was there and gives a different result from run to run. Turn on
  `bOutputDebugColorAttribute` and read the module's `debugColor` from the `DebugColor` attribute
  instead. `ModuleIndex` (`bOutputModuleIndexAttribute`) is the module's place in the sequence,
  not which module it is. Any `$Color` channel a later node reads has to be written after this
  node.
- **The first symbol lands at the spline's first point.** With a spline built from two points,
  that is the first point of the input data; check which end it is before reading "first row" as
  "inner row".
- **Errors that empty the output:** a grammar whose fixed sizes add up to more than the spline
  length logs "Grammar does not fit for this spline" and the whole spline yields nothing; a symbol
  that is not in `ModulesInfo` logs "Unmatched token found in grammar". Both arrive in
  `ExecuteGraphInstance`'s message list.
- **Seed:** stochastic picks use the node seed. Two Subdivide nodes left at their default seeds
  pick the same sequence; give each its own `Seed`.

## Spatial operations

- **Difference:** `Source` minus the union of `Differences`.
- **Intersection:** `Primary Source` against `Source1`, `Source2` …
- **Union:** `In`, `In2` …
- **Projection:** `In` onto `Projection Target`; settings under `ProjectionParams`.
- **Distance:** distance from each `Source` point to the nearest `Target` point, written to an
  attribute (default `Distance`), optionally into density.
  - `TargetShape` `SphereBounds` measures to a sphere around each target whose radius is the
    length of the target's scaled bounds extents, and the result is signed: negative inside.
    Over several targets the smallest wins, so it is the signed distance to the union of the
    spheres (`Private/Elements/PCGDistance.cpp`).
  - Discs of radius r on the ground: a Bounds Modifier (Set, `X` ±50, `Y` and `Z` 0) on points
    whose `$Scale.X` is r/50, with `$Position.Z` 0. One Distance node then tells how far each
    point lies inside or outside a region made of discs, and a filter on the result replaces a
    per-disc test.
  - With no target point every source gets `MaximumDistance`.

## Spawning

### Static Mesh Spawner

- Selector types: Weighted (default), ByAttribute, WeightedByCategory, PrimitiveData. The selector
  is a sub-object in `MeshSelectorParameters`.
- **Weighted entries** (`MeshEntries`): each has `Descriptor` (with `StaticMesh` and
  `OverrideMaterials`) and `Weight`. Entries with weight 0 or less are skipped. The pick per point
  is seeded from `$Seed`.
- **Setting the list through tools:** see [toolset](toolset.md) "Static Mesh Spawner meshes".
- **ByAttribute** reads a mesh path from a point attribute (`AttributeName`) — the route to choose
  meshes from data, such as a mesh-slot parameter copied onto points.
- **WeightedByCategory** keeps one weighted list per value of a String attribute
  (`CategoryAttribute`): one spawner gives each tier or kind its own meshes and materials. A
  number becomes a category with two Attribute Cast nodes (`InputSource`, `OutputType`,
  `OutputTarget`): to `Integer32`, then to `String` ("2", not "2.000000").
  - A category no point carries is looked up as the attribute's default value key, and the
    category equal to the default value ("0" for a cast number) holds that key too. The later
    one logs "Duplicate entry found in category" and is ignored. List the default value's
    category first, or the absent category takes the points that carry the default value.
- Per-point materials replace `OverrideMaterials` only with `bUseAttributeMaterialOverrides` on.
- **Changing only an entry's descriptor does not reach the level.** When the points are unchanged,
  regeneration keeps the instanced mesh components the spawner made before, with their old
  settings (collision, distance field, materials). Remove the volume's ISM components and generate
  again, then read the live values from its `ISM_*` components with `ObjectTools.get_properties`.
- `OutAttributeName` and `bApplyMeshBoundsToPoints` act only when the `Out` pin is connected.

### Custom HLSL

- Its shader text (`ShaderSource`) is not editable from tools or scripts. The node can take a
  `PCGComputeSource` asset in `KernelSourceOverride` instead, whose `Source` is editable; this
  route has not been run here. Prefer native nodes when the shader would come from a tool.
