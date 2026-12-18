# Claude kept

Library › Show › **Claude kept** lists the flakes Claude would keep in a run. Each card has a **Claude** badge, and the
reason is in its hover title. The 100x window shows the same badge. Claude's picks are never keep / discard decisions:
they don't change kept/, the screening counts, or Show › kept.

## Getting picks for a run

Ask Claude Code, for example: "go through BN22_27_run_1 and put the flakes you would keep in Claude kept". Claude then:

1. learns what the run's person keeps from that person's own keep / discard decisions in their past runs:
   `python tools/claude_screen.py history "Z:\Microscope Images\<Person>" --out <dir>`
   This writes a table, a summary (keep rates by material, thickness and size, and a check of a small model on runs
   it was not fitted to) and contact sheets of kept and discarded 100x pictures;
2. goes through the run: `python tools/claude_screen.py run <run folder> --history <dir> --out <dir2>`
   This gives every flake's numbers, the model's keep probability and contact sheets of the 100x pictures. Claude
   looks at the pictures and decides;
3. writes the picks: `python tools/claude_screen.py write <run folder> picks.json --yes`
   The picks go into `<run folder>/_designer_data/review/Claude.jsonl`. A later write replaces the earlier picks.

Every designer reads the picks with the run's other decisions.
