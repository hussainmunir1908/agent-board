# Hermlings

An agent project board. Cards live in an Obsidian vault, and three small agents running on the free, open-source [Hermes](https://hermes-agent.nousresearch.com) harness pick them up, hand them to each other and leave them ready for a human to review.

<<<<<<< HEAD
[Hosted vault](https://hussainmunir1908.github.io/agent-board/) · [Write-up (PDF)](docs/hermlings.pdf) 
=======
![Hermlings](docs/screenshots/cover.png)

[Hosted vault](https://hussainmunir1908.github.io/agent-board/) · [Write-up (PDF)](docs/hermlings.pdf) · [Slides (PPTX)](docs/hermlings.pptx)
>>>>>>> f01c7ec (One last change ;))

![The board](docs/screenshots/board.png)

| Agent | Job | Lane |
|---|---|---|
| **Forge** | Plans the work, then writes the code and tests on a branch | In Progress (Agent) |
| **Scout** | Answers open questions the way a real user would | In Progress (Agent) |
| **Lens** | Reviews the pull request against the spec and gives a verdict | Review (Agent) |

```
To Do -> In Progress (Agent) -> Review (Agent) -> Human Review -> Done
          Forge plans            Lens reviews      you decide
          Scout answers           |
          Forge builds            +-- changes requested -> Forge reworks
          dispatcher opens PR
```

Nothing is copied between apps. Each task is a note in the vault and the agents read and write that note directly. The dispatcher moves the card and publishes the branch.

![A finished task note](docs/screenshots/task-note.png)

## How it works

- `vault/` is the Obsidian vault. `Board.md` is a [Kanban](https://github.com/mgmeyers/obsidian-kanban) board and `Tasks/` has one note per card: spec, plan, open questions, build log, review and handoffs.
- `config/profiles/` holds the three agent personas. Each becomes a Hermes profile with its own model settings and memory.
- `config/prompts/` holds the instruction each agent gets for each step.
- `dispatcher/` is a small Python program with no dependencies. It reads the board, picks the next card, calls the right agent with `hermes chat`, checks the result and moves the card. Every handoff is appended to the task note and to `vault/Log/Activity.md`.
- The work happens in a separate sandbox repository ([pocket-todo](https://github.com/hussainmunir1908/pocket-todo), set in `config/board.json`). Open pull requests there show the finished tasks.

Safeguards the dispatcher adds around the agents:

- **Section guard.** An agent may only edit the sections of the note it owns. Anything else, including the handoff log and front matter, is restored after each call.
- **Publishing.** Agents commit locally. The dispatcher pushes the branch and opens the pull request, with a body built from the commits.
- **Review loop.** If Lens asks for changes, the card goes back to Forge for up to two rounds.
- **Quota aware.** Calls are spaced out and retried. If a model's free quota runs out, Hermes falls through a chain of Gemini models. If all are exhausted, the dispatcher stops without blocking the card and `run --watch` resumes later from the same step.

## Setup

You need Python 3.11+, Git, the [GitHub CLI](https://cli.github.com) signed in with `gh auth login`, and [Obsidian](https://obsidian.md).

1. Install Hermes.

   ```powershell
   irm https://hermes-agent.nousresearch.com/install.ps1 | iex
   ```

   On macOS, Linux or WSL use the shell installer from the Hermes docs.

2. Add a free Gemini API key from [AI Studio](https://aistudio.google.com/apikey), create the profiles and pick the model.

   ```
   cp .env.example .env        # set GEMINI_API_KEY
   python -m dispatcher setup  # creates forge, lens and scout; downloads the Kanban plugin
   python -m dispatcher model gemini
   ```

3. Open the `vault/` folder in Obsidian and trust the vault so the Kanban plugin runs.

Presets live in `config/models.json`: `gemini` uses `gemini-3.5-flash-lite` with `gemini-3.1-flash-lite` as the fallback, and `local` points at an Ollama model. Small local models (tested with `qwen3:8b` on a 6 GB GPU) were too unreliable at tool calling for the build step, so Gemini is the default.

## Use

```
python -m dispatcher new "CSV export" --spec "Let people export their list to a spreadsheet."
python -m dispatcher run             # moves every card as far as it can go
python -m dispatcher run --watch 60  # keep polling the board
python -m dispatcher status
```

A card stops in **Human Review**. Review the pull request, then drag the card to **Done**.

## Layout

```
config/       board settings, model presets, prompts, agent personas
dispatcher/   board parser, agent runner, pipeline, CLI
vault/        the Obsidian vault (board, tasks, agent cards, log)
assets/       pixel character generator
scripts/      window screenshot helper (Windows)
tests/        pipeline tests using stub agents
docs/         screenshots and the write-up (hermlings.pdf)
```

Run the tests with `python -m unittest`.

## Cost

$0. Hermes, Obsidian, the Kanban plugin, the Gemini free tier, GitHub and GitHub Pages (the vault is published with Quartz) are all free.
