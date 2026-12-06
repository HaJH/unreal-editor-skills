# Unreal Editor Skills

Driving a running Unreal Editor from an agent: the editor MCP server's tools, their quiet failure modes, and how to check that an edit really landed.

## Skills

| Skill | Use when |
|---|---|
| `/unreal-editor:editor-mcp` | Creating or editing assets in a running editor through its MCP server (the engine's ModelContextProtocol plugin), pasting T3D into an asset editor, changing material instances, or checking that a material still renders — and whenever an MCP edit reports success but the result is wrong. |
| `/unreal-editor:pcg-graph` | Designing, building, running or inspecting a PCG graph: subgraph layers, graph parameters, choosing variants, deterministic seeds, native node behaviour, attribute selectors, and the PCGToolset tools over the editor MCP. |

## Install

Clone into your skills directory and the plugin loads on the next session:

```
git clone https://github.com/HaJH/unreal-editor-skills.git ~/.claude/skills/unreal-editor
```

To try it without installing: `claude --plugin-dir ./unreal-editor-skills`.

## Related

- [unreal-graph](https://github.com/HaJH/unreal-graph-skills) emits the material and Niagara T3D that this skill pastes into the editor.
