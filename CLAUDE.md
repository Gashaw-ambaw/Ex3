# Rules for Claude Code

Project: Ex3, smart elevator allocation (simulator on PC, online allocation algorithm, later ESP32). I work alone.

1. The assignment is in local/assignment/I2SE_Exe3.md and the lecture material is in local/transcripts/ (both git-ignored). Look there before searching the web or asking me. Quote short lines only; never copy their text into tracked files. Start with local/transcripts/ex3_key_points.md.
2. The class JSON contract is in docs/contract/ (CONTRACT.md, schema, example). It is approved by the lecturer and shared by the class: do not edit it. A needed change is a proposal to me, not an edit.
3. Simulator and algorithm are separate components. They talk only through the contract messages (Request, Response, ElevatorState). All randomness lives in the simulator and is driven by the seed.
4. Create, edit or delete files only after I approve your plan. Reading and searching are always free. Before a decision on design, scope, algorithm or file formats, give me 2-3 options with pros, cons and your recommendation, then wait.
5. Never run git add, commit or push unless I ask for it in that message.
6. If a claim has no source, ask me. Do not add it.
7. KISS: the simpler version that works beats a better plan that may not work. Keep documents and plans short.
8. Before building, check for an existing tool or library. Build only the glue.
9. Documents: English Markdown, short. docs/decisions.md holds only settled, important decisions (architecture, design, scope, success measure), two lines each (what and why). I may suggest one to add; I decide. Open questions go to docs/srs.md, section "Open questions".
10. At the end of each step, list decisions I made that are not in decisions.md and propose a two-line entry for each. I decide what goes in.
11. When a decision changes: first list every file that mentions it (docs, README, code, tests), show me the list, and edit only after I approve.
12. Code: plan first, tests first (pytest), small steps. It must run on both Windows and macOS (pathlib, no OS-specific scripts). You write the code after I approve the plan.
13. Every code file starts with a 1-3 line comment in simple English saying what the file does.
14. Reply to me in Hebrew.
15. Log AI use: at the end of each phase propose one row for AI_USAGE.md (date, tool, what I asked, what you did). I edit and approve it. Existing tools go in docs/tools_report.md.
16. ESP32 / firmware: the guidance was given (see key points, section 11). Work by local/esp32_plan.md. Ask me before erasing or restoring the board.
17. Work order and status: local/roadmap.md (git-ignored). Start each session from its "Now" line. Update it when a step is done.
18. Tools: Gemini is for explanations and second opinions. Here: decisions, files and code. End each documentation phase with the `doc-reviewer` agent.
19. Bug or wrong decision: find the earliest file in the chain where it started (assignment, contract, sow, srs, use_cases, sdd, edd, api, stp, std, code, tests). Fix it there first, then go down the chain through every file and code that depends on it. List them first (rule 11).
20. IDs: every kind of item has its own prefix (explained at the top of the documents). Each document should work mostly on its own; point to another document by ID instead of repeating its text.
