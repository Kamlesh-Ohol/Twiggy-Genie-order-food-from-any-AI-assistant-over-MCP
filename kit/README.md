# Twiggy Genie · 19.3–19.9

Extract the kit folder into the repository root beside backend, frontend and evals. In PowerShell from the root, with the backend virtual environment active, run

    python kit/install19.py
    python kit/install19.py --apply
    python evals/verify19.py
    python evals/check_local.py

The installer backs up changed files before writing. Keep the backup outside your submission. For rollback copy the backed-up files to their original paths and remove the newly added evals/verify19.py and evals/cases19.json. The installer replaces the three parser/search files, patches controller routing and adjusts the known frontend and cart patterns where present. Check any warnings. Hard-refresh the browser and reset conversation memory.

## Interpretation

sample-report19.json is a service-level run with bundled seed data, 40 distinct prompts and a separate confirmation test. The runner uses SQLite in memory, a small conversation-state fixture, real commerce functions and an independent scan of seeded rows. It checks eligibility and counts, quantities, totals, exclusions, four refusal and alternative flows and menu description isolation. The high-value test uses 12 × D1250 and assumes the bundled Mumbai pricing. The injection checks only cover the seeded text and local search path. This does not measure model security, conversational API accuracy or live deployment. Use the original check_local.py separately for those original API cases. Never combine the two scores.

Cuisine uses restaurant tags with additional dish classification for Chinese food. Light and dessert use curated name lists. Restaurant matching expects an exact name after "from". For an exclusion conflict send "show alternatives" to clear the requested dish, restaurant and category while keeping diet, quantity, budget and allergens. Ingredient filtering depends on supplied metadata and recognized phrases. Portions assume one item per person. Recheck matching when menus change. This update leaves Gemini unchanged.
