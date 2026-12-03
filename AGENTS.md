# Contributor AI Instructions

## Mandatory shared context workflow

Every AI coding agent working in this repository MUST follow this workflow:

1. Before making any change, read `AI_CONTEXT.md` fully and preserve its existing history.
2. Before finishing a task, update `AI_CONTEXT.md` with:
   - the date and agent/model name when known;
   - the files added, modified, or removed;
   - the purpose and behavior of each change;
   - validation commands run and their results;
   - any unresolved issues or follow-up work.
3. Never rewrite or discard prior entries in `AI_CONTEXT.md`; append a dated entry instead.
4. If multiple agents edit different areas, include separate entries or append after their work is complete so all changes remain visible.
5. If an agent cannot make a change, record the reason and any recommended next step.

The context file is authoritative for handoff state and is not a replacement for source control or tests.

## Project conventions

- This is a Pygame community edition application written in Python.
- Run the game with `python main.py`.
- Install dependencies with `python -m pip install -r requirements.txt`.
- Run tests with `python -m unittest discover -s tests`.
- Keep changes focused and preserve existing behavior unless the task explicitly requests a behavior change.
- Use the project's existing class, module, and test patterns.
- Audio must remain optional: the game should run when no physical audio device is available.
- Prefer built-in Pygame audio fallback and generated sounds rather than adding required binary assets.
- Do not commit local save data or preferences under `data/`.
- Validate changed behavior with relevant tests, then report the exact commands and results.
