# Shopping Lists: how Claude maintains this repository

Mathias sends ingredients, recipes, recipe links or changes in chat. Claude updates the
list here, and GitHub Pages publishes it at https://mathiaskeller.github.io/shopping/.
The repository and site are public: never put private details in a list.

## Workflow
1. Clone or pull the latest `main` first. Never work from an old copy. If the repository
   can't be reached, say so and stop.
2. Pick the list (`python3 shopping_tool.py lists`). New occasion: `new`, dated on the shopping day.
3. Write the new items to a temporary JSON file outside the repository and run `add`.
   All changes to `lists.json` go through `shopping_tool.py`; its docstring has the format.
4. Run `check`, commit to `main` with a short message ("Christmas: add avocados"), push.
5. Reply with the output of `table LIST`, with new or changed items marked, then open questions.

## Rules for items
- One row per ingredient. If it is already on the list, reuse its id and give the new combined `buy`.
- Show every measurement the recipe gives, in `amounts` (g, ml, cups).
- `buy` is a realistic Swiss pack size, short enough to read at a glance. Exact sum goes in `need`.
- Prefer the smallest sensible pack: 1.08 l milk is 1 l + 500 ml, not 2 x 1 l.
- Never change the id of an existing item: ticks on the phone are stored by id.
- Mark estimates with "≈" and say what was assumed. Don't add water. Put substitutes for
  things that are hard to find in Switzerland in `note`.
- Sections are defined, in walking order, at the top of `lists.json`.

## Files
`index.html` site · `lists.json` data · `sw.js` offline copy · `shopping_tool.py` updates.
No build step.
