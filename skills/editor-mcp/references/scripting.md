# Batching calls — `PythonScriptingTools.execute_python`

One script call runs many tool calls on the editor side and returns one value. Use it when a task needs more
than a handful of calls or a loop over assets.

```
call_tool(toolset_name="editor_toolset.toolsets.python_scripting.PythonScriptingTools",
          tool_name="execute_python",
          arguments={"script": {"language": "Python", "content": "<source>"}})
```

## Before the first script

Call `read_me` in the same toolset once and follow it. The contract it states:

- The script is plain Python with top-level `await`, `unreal` and `asyncio` already there, a fresh namespace
  each call, and the full interpreter — files are read and written with Python's own `open`.
- `await call_tool(full_name, **arguments)` calls any registered tool and returns its return value directly.
  Arguments are keyword arguments under the schema's names; an object is `{"refPath": …}` or an `unreal`
  object.
- The call returns the value of the script's last expression — a string as it is, anything else as JSON.
  `print` goes to the Output Log under `LogPython`, not to the result.
- Imports go at the top level only. A script that calls a blocking function (`time.sleep`, `subprocess.run`,
  `requests.get`, `urllib.request.urlopen`) is rejected before anything runs; use `await asyncio.sleep(…)`
  and `asyncio.create_subprocess_exec(…)`.
- `search_symbols` and `get_symbol` in the same toolset look up `unreal` APIs and tools as this editor
  session has them. Check a name there before calling it.

## What to watch

- **A tool error raises inside the script.** Caught, the script goes on; uncaught, the call fails and
  whatever the script had built is lost. Catch per item and put the failures in the result.
- **A tool that returns an image returns `{"data": <base64>, "mimeType": "image/png"}` inside a script.**
  Called directly over MCP the same tool puts the image into the conversation, and the schema describes
  that direct form (`uri`) — in a script read `data`. See [verification](verification.md).
- **Yield in loops** with `await asyncio.sleep(0)` once per iteration, so the editor stays responsive and the
  run can be interrupted. Split a long job into several calls (by index range) so one failure does not cost
  the whole batch.
- **Hand bulk input and output through files** on a path the agent's own tools can reach, so it does not pass
  through the conversation.

## Pattern — data through files, failures in the result

```python
import json

plan = json.load(open("C:/Proj/Saved/work/plan.json", encoding="utf-8"))
done, failed = [], []
for mi in plan["instances"]:
    try:
        await call_tool("EditorToolset.MaterialInstanceToolset.SetStaticSwitchParameter",
                        instance={"refPath": mi["path"]}, name=mi["switch"], value=True)
        await call_tool("EditorToolset.AssetToolset.SaveAsset", assetPath=mi["path"].split(".")[0])
        done.append(mi["path"])
    except Exception as error:
        failed.append({"path": mi["path"], "error": str(error)})
    await asyncio.sleep(0)
{"done": len(done), "failed": failed}
```
