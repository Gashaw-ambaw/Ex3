# AI Usage

Every use of an AI tool in this project. The "What I did" cells are mine to edit.

## Rules
- Claude Code reads the repo and edits files only after I approve its plan; it runs git only when I ask for it in that message.
- AI output is checked before it is used: against the assignment, the class contract (`docs/contract/CONTRACT.md`) and by running the tests.
- Files in `local/` (assignment, lecture transcripts) are not committed.

## Log
| Date | Tool | What I asked | What the AI did | What I did (checked, changed) | Commit |
|---|---|---|---|---|---|
| 04/12/2026 | Claude (chat, project thread) | Plan the start of Ex3; analyze the lecture transcripts for Ex3 | Extracted the Ex3 parts of 4 lectures into excerpt files and a key-points summary; proposed the folder layout and the document set | Reviewed and approved; copied files into `local/` and `docs/contract/` | see git log |
| 04/12/2026 | Claude Code | Build the repo skeleton (no logic) | Created the folders, stubs, smoke test and empty documents | Reviewed the plan and the result | see git log |
| 05/12/2026 | Claude Code | Plan the phases, build a local roadmap and a review agent, write the SOW | Drafted the roadmap, the `doc-reviewer` agent and `docs/sow.md`; ran the review and applied 7 small fixes | Corrected scope and wording (client-facing, shorter); chose what to apply from the review | see git log |
| 15/12/2026 | Claude Code | Explain the assignment and the SOW; update the milestones; write the SRS; trim `decisions.md`; add an ID scheme; add an empty risks list; review the SRS and SOW | Searched the transcripts for answers to open questions; updated `sow.md`, `srs.md`, `decisions.md`, `README.md`, `CLAUDE.md`; wrote a porting guide in `local/`; ran `doc-reviewer` on `srs.md` and `sow.md` | | see git log |
| 15/12/2026 | Claude Code | Explain use cases; plan and write `use_cases.md`; review all documents again | Explained use cases and drew flow charts in chat; wrote `use_cases.md` (5 actors, 7 UC, 4 in detail) and the SRS traceability table; ran `doc-reviewer` on `use_cases.md`, `srs.md` and `sow.md`; applied fixes 1-9 | | see git log |
| 16/12/2026 | Claude Code | Re-review `srs.md` and `use_cases.md`; fix the gaps | Ran `doc-reviewer` on both; after my choices added D7, FR-16, FR-17, updated D4, small fixes | | see git log |
| 21/12/2026 | Claude Code | Plan and write `sdd.md` with guided questions on the components | Read the lectures for the design definition; ran a grilling round on 7 components, the Simulator/Allocator border, GUI and ESP32; wrote `sdd.md`, D8-D10, the CMP column and Q-5; ran `doc-reviewer` and applied 5 fixes | | see git log |
| 21/12/2026 | Claude Code | Plan and write `edd.md` and `api.md` (P4+P5 merged) from the grilling summary; apply the review fixes | Planned and wrote `edd.md` and `api.md`, closed Q-4, added Q-6, updated `srs.md`, `sdd.md`, `use_cases.md`, `sow.md`, `tools_report.md`, README and the local roadmap; ran `doc-reviewer` (twice) and `traceability-checker`; applied the fixes I approved | | see git log |
| 21/12/2026 | Claude Code | Plan and write `stp.md` and `std.md`; set up the CI | Wrote both documents with 43 test cases, filled the traceability table in `srs.md`, added D15 and the GitHub Actions workflow; ran `doc-reviewer` and `traceability-checker` and applied fixes | | see git log |
| 29/12/2026 | Claude Code, Claude Desktop | P7.1 with tests first and code comments; new deadline 7/1 | Wrote the loader, `model` and tests (39 pass), ran `code-review`; updated the schedule | | see git log |
| 29/12/2026 | Claude Code | Grill the design before the rest of P7 | 7 questions; found two design bugs (stop order, full-elevator loop); agreed the fixes, tests and P7 order | | see git log |
| 29/12/2026 | Claude Code | P7 step 1a with tests first: requests loader, motion, stop order, `Elevator` | Wrote the code and tests (179 pass), fixed the stop-time text in `edd.md`, found why the macOS CI does not run | | see git log |
| 29/12/2026 | Claude Code | P7 step 1b with tests first: simulation loop, `output.csv`, Nearest, command line | Wrote the code and tests (208 pass), ran the sample file, updated D13 (no `heapq`) and the documents | | see git log |
| 29/12/2026 | Claude Code | P7 step 2a with tests first: full elevator, retries, late calls | Wrote the code and tests (223 pass), checked the retry id rule, updated the document lines on grouping and weight | | see git log |
| 29/12/2026 | Claude Code | P7 step 2b with tests first: the allocator's own model, "expected full" in Nearest | Wrote the code and tests (253 pass), compared Nearest before and after on 720 random runs, updated edd.md | | see git log |
| 29/12/2026 | Claude Code | P7 step 3 with tests first: request generator with four patterns | Proposed options, wrote the code and tests (286 pass), ran Nearest on each pattern, updated the documents | | see git log |
| 29/12/2026 | Claude Code | P7 step 4 with tests first: Metrics and the longest allocate time | Proposed options, wrote the code and tests (301 pass), checked that all numbers in results.md stay the same | | see git log |
| 29/12/2026 | Claude Code | P7 step 5 with tests first: two fixes in the allocator's model, comparison script, Insertion, comparison on 10 seeds | Wrote the plan, code and tests (378 pass), compared the model with the simulator on 3,000 random runs, measured both allocators and Insertion without the D4 filter, updated the documents | | see git log |
| 29/12/2026 | Claude Code | P7 step 6 with tests first: minimal GUI and `--speed` | Asked about the GUI, wrote the plan, code and tests (407 pass), checked that `output.csv` is the same with and without the window, fixed random `tkinter` failures in pytest, updated the documents | | see git log |
| 29/12/2026 | Claude Code (`dataviz` and `frontend-design` skills) | New look of the GUI window: readable on a projector and for color-blind viewers | Showed options as screenshots, wrote the chosen look in `window.py`, checked the colors with a script, checked that `output.csv` is the same with and without the window (407 pass) | | see git log |
| 29/12/2026 | Claude Code | P7 step 7: full review before submission | Ran 4 read-only review agents (code, assignment, traceability, documents), re-checked the serious findings, listed 16 findings | | see git log |
| 29/12/2026 | Claude Code | P7 step 7: fix review findings 3, 4, 5, 14, 15 with tests first; close Q-1 and Q-6 | Wrote check_output, the CSV error message and the new tests (432 pass, 1 skipped), broke the window code in 5 ways in a copy to prove the tests, updated the documents | | see git log |
