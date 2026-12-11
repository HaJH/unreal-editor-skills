# Saving, moving, deleting

## Where assets land

Assets are written into the checkout the editor has open. Plan commits around that tree, not the agent's
working copy.

## Saving

- `AssetToolset.SaveAsset(assetPath)` saves one asset. Call it for each asset you changed.
- Confirm with `AssetToolset.IsDirty(assetPath)` and that the `.uasset` exists on disk.
- **`LevelToolset.LoadLevel(levelPath, unsavedChangesPolicy)` fails by default when the open level has
  unsaved changes** (`Fail`), naming them. `Save` and `Discard` act on the user's unsaved level work as
  well — pass one only when that is what the user wants.

## Moving and renaming

- `AssetToolset.Move(path, newPath)` renames and repoints referencers. Afterwards check that `Exists` on the
  old path is false and that a referencer reads the new path, then save. If a redirector is left at the old
  path, `FixUpRedirectors(path, bDeleteRedirectors=true)` on that asset path clears it — a folder path there
  fixes every redirector under the folder.
- Text that names the old path (config, data tables in csv, docs) is not updated — grep for it.

## Deleting

- Run `AssetToolset.GetReferencers(assetPath)` first. A primary asset label (`AssetLabel_*`) lists every
  asset in its folder as a reference — that is bookkeeping, not use.
- `AssetToolset.Delete(path)` takes an asset or a whole folder. Confirm with `Exists`, and with `FindAssets`
  on the folder.
- `FindAssets` sees only assets saved to disk; one created and not yet saved is missing from its result.

## Creating to match an existing asset

Read the reference asset's settings with `ObjectToolset.GetProperties`, compare with the new asset, and write
only what differs. Hard-coded values drift when the reference changes.
