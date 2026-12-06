# Attribute selectors

Every `InputSource`, `OutputTarget`, `ValueTarget` and similar field is a selector string. Parser:
`Engine/Plugins/PCG/Source/PCG/Private/Metadata/PCGAttributePropertySelector.cpp`.

## Form

```
[@Domain.] ($Property | AttributeName) [.Extractor[.Extractor...]]
```

`$Position.Y`, `$Scale.XY`, `$Rotation.Yaw`, `MyWidth`, `@Data.MyFlag`, `MyVec.Length`.
Because `.` separates parts, an attribute name must not contain a dot.

## `$` properties of a point

| Property | Type | Writable |
|---|---|---|
| `$Position`, `$Rotation`, `$Scale`, `$Transform` | vector, quaternion, vector, transform | yes |
| `$Density`, `$Steepness` | float | yes |
| `$Color` | vector4 | yes |
| `$Seed` | int32 | yes |
| `$BoundsMin`, `$BoundsMax`, `$Extents`, `$LocalCenter` | vector | yes |
| `$LocalSize`, `$ScaledLocalSize` | vector | **no** |
| `$Index` | int | **no** |
| `@Data.$NumElements` | int | **no**, `@Data` only |

`$Position`, `$Rotation`, `$Scale`, `$Extents` and `$LocalCenter` are computed from the stored
transform and bounds, so writing one rewrites those. Writing a read-only selector is an error.

## Domains

- No domain: the elements — points of point data, entries of an attribute set.
- `@Data`: one value for the whole data. It holds a single entry only.
- `@Elements`: the entries of an attribute set, named explicitly.
- Spline control points and polygon vertices have their own domains; read their names from
  `PCGSplineData` / `PCGPolygon2DData` before using them.

## Extractors

- Vectors and quaternions: `.X` `.Y` `.Z` `.W`, multi-letter swizzles (`.XY`, `.XYZ`) or the RGBA
  letters — never mixed; `.Length`, `.SquaredLength`, `.Normalized`.
- Rotations: `.Pitch` `.Yaw` `.Roll` `.EulerAngles` (writable); `.Forward` `.Right` `.Up`
  (read-only).
- Transforms: `.Location` (or `.Position`), `.Rotation`, `.Scale`.
- Strings and names: `.Length`.
- There is no array-index extractor.

## Reserved names

- `@Last` — the default for an input: the attribute most recently written on that data (a fresh
  point data starts at `$Position`).
- `@LastCreated` — the attribute created most recently.
- `@Source` — the default for an output: the same selector as the node's input.
- `@SourceName` — the input's attribute name without its extractors.

Defaults depend on what ran upstream, so an unset selector can read or write a different attribute
after an upstream edit. **Set input and output selectors explicitly**, and make every node that
reads an attribute use the exact name the writing node set. An output left `None` creates an
attribute called `None`, or, on some nodes (Spatial Noise), writes nothing.

## Through PCGToolset

Send the plain string form in `jsonParams` (`"InputSource": "$Position.Y"`). The tool converts
plain strings; the `PCGBegin(name)PCGEnd` form is the editor's text export and is not unwrapped.
Read the node back with `GetNodeInfo`: a selector set correctly reads back as the same plain
string.
