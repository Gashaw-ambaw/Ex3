# IDs
Each kind of item has a prefix and a running number, so one file can point to another by ID. The prefixes are ours; the lectures and the assignment do not give any.

| Prefix | Item | Where |
|---|---|---|
| A1-A12 | the 12 assignment items | `sow.md` section 2 |
| AC-1.. | acceptance criteria | `sow.md` section 5 |
| D1.. | decisions | `decisions.md` |
| FR-01.., NFR-01.. | requirements | `srs.md` |
| C1-C5 | constraints of the optimization problem | `srs.md` section 1 |
| Q-1.. | questions, all closed | `srs.md` section 7 |
| UC-01.. | use cases | `use_cases.md` |
| CMP-01.. | components | `sdd.md` |
| MSG-01.. | messages | `api.md` |
| TC-01.. | test cases | `std.md` |

Chain: A -> FR/NFR (the "Source" column in `srs.md`), then FR/NFR -> UC -> CMP -> TC (the table in `srs.md` section 8). Contract sections are cited as "contract 12"; roadmap steps are P1.2 and so on.

"Key points" in the documents are my own notes from the lectures; they are not in the repo. `config/example.config.json` is a copy of `docs/contract/example.config.json`: if the contract changes, update the copy too.
