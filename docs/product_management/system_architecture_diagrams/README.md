# Architecture diagrams

C4-style diagrams for the Edge AI Node. Mermaid format so they live in git
and re-render automatically in PRs and READMEs.

| File | Level | Audience |
|------|-------|----------|
| `c4-context.mermaid` | L1 — System context | PMs, execs, "what is this thing?" |
| `c4-container.mermaid` | L2 — Containers (phases) | Engineers, "how do the parts fit?" |

To render to PNG/SVG:

```bash
npm i -g @mermaid-js/mermaid-cli
mmdc -i c4-context.mermaid -o c4-context.png
mmdc -i c4-container.mermaid -o c4-container.svg
```

Future additions:
- `c4-component-phase3.mermaid` — zoom into the LangGraph agent's nodes/edges.
- `sequence-vision-trigger.mermaid` — sequence diagram of a person-detection event waking the agent.
