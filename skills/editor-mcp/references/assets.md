# Saving, moving, deleting

## Where assets land

Assets are written into the checkout the editor has open. Plan commits around that tree, not the agent's
working copy.

## Saving

- `AssetTools.save_assets(asset_paths)` saves the listed packages; an empty list saves every dirty package,
  the user's unsaved work included.
- Confirm with `AssetTools.is_dirty(path)` and that the `.uasset` exists on disk.
- **`SceneTools.load_level` saves dirty packages.** It accepts the Save Content prompt by itself, so
  every unsaved package is written, the user's unsaved work included. Check the packages you touched
  with `is_dirty` before loading a level, and save or leave them on purpose.

## Moving and renaming

- `AssetTools.move(path, new_path)` renames and repoints referencers. Afterwards check that
  `exists(old_path)` is false (no redirector left) and that a referencer reads the new path, then save.
- Text that names the old path (config, data tables in csv, docs) is not updated — grep for it.

## Deleting

- Run `AssetTools.get_referencers(path)` first. A primary asset label (`AssetLabel_*`) lists every asset in
  its folder as a reference — that is bookkeeping, not use.
- `AssetTools.delete` takes an asset or a whole folder. Confirm with `exists` and `find_assets` on the folder.

## Creating to match an existing asset

Read the reference asset's settings with `ObjectTools.get_properties`, compare with the new asset, and write
only what differs. Hard-coded values drift when the reference changes.
