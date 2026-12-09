# Hermlings

One board, three little agents. Drag a card into **To Do** and the dispatcher hands it from agent to agent until it is ready for you.

![[forge.svg|60]] ![[lens.svg|60]] ![[scout.svg|60]]

```mermaid
flowchart LR
    A[To Do] --> B[Forge plans]
    B --> C{Open questions?}
    C -- yes --> D[Scout answers as a user]
    D --> E[Forge builds and opens a PR]
    C -- no --> E
    E --> F[Lens reviews]
    F -- changes requested --> E
    F -- approved --> G[Human Review]
    G --> H[Done]
```

## Where things are

- [[Board]] is the kanban board.
- [[Agents/Forge]], [[Agents/Lens]] and [[Agents/Scout]] describe each agent.
- `Tasks/` holds one note per card: spec, plan, questions, build log, review and handoffs.
- [[Log/Activity]] is the running log of every handoff.
