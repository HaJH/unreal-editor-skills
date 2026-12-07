# Batching calls — `ProgrammaticToolset.execute_tool_script`

One script call runs many tool calls on the editor side and returns one dict. Use it when a task needs more
than a handful of calls or a loop over assets.

## Before the first script

Call `ProgrammaticToolset.get_execution_environment` once and read its `instructions`. The contract it
states, as seen on UE 5.8:

- The script defines `run()` returning a `dict`.
- `execute_tool(tool_name, json_string)` calls any registered tool and returns its result as a dict
  (`["returnValue"]` holds the value). Pass arguments as a JSON **string** (`json.dumps({...})`).
- Only `json`, `re`, `math`, `datetime`, `copy`, `time` import.

## What fails quietly or loudly

- **A tool error inside the script fails the whole call, even when caught.** The tool logs the error and
  the call comes back as an error with the logged lines, so whatever `run()` built is lost. Filter inputs so
  the risky call is never made: read `MaterialInstanceTools.list_parameters` before querying parameter
  names, `ObjectTools.list_properties` before reading property names.
- **`AssetTools.read_file` refuses files above 80 KB.** Split large inputs into chunks on the local side.
- **`read_file` reads only under the project's `Content/` and `Saved/` folders**, and the sandbox has no
  `exec` or `eval`: a script cannot load its own code from a file. Send the whole body in the call, and keep
  only data (JSON) in files the script reads.
- **`AssetTools.write_file` writes only `.csv`, `.html`, `.json`, `.md`, `.py`, `.txt`**, and only under
  `/Game/`, an enabled plugin's `Content/`, or the project `Saved/` folder. Write binary payloads (base64
  images) as `.txt`.
- Both file tools take a filesystem path (`<Project>/Saved/...`), which is how a script hands bulk output
  to the agent's own tools without passing it through the conversation.

## Pattern — helpers at the top, data through `Saved/`

```python
import json

def t(name, args):
    return execute_tool(name, json.dumps(args))["returnValue"]

def run():
    plan = json.loads(t("editor_toolset.toolsets.asset.AssetTools.read_file",
                        {"file_path": "C:/Proj/Saved/work/plan.json"}))
    done = []
    for mi in plan["instances"]:
        t("editor_toolset.toolsets.material_instance.MaterialInstanceTools.set_static_switch_parameter",
          {"instance": {"refPath": mi["path"]}, "name": mi["switch"], "value": True})
        done.append(mi["path"])
    t("editor_toolset.toolsets.asset.AssetTools.save_assets", {"asset_paths": [p.split(".")[0] for p in done]})
    return {"done": len(done)}
```

Split long loops into several calls (by index range) so one failure does not cost the whole batch.
