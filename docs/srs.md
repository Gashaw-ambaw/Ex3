# Software Requirements Specification (SRS)

What the system must do. Short, testable, numbered.

## 1. Purpose and optimization problem
Formal definition of online elevator allocation and the objective (total time `DROPOFF − ASSIGN`).

## 2. Scope
In and out of scope.

## 3. Definitions
Building, elevator, request, ASSIGN / PICKUP / DROPOFF, virtual time, seed.

## 4. Functional requirements
FR-01, FR-02 ... (generator, simulator, allocator, output file, GUI, PC–ESP link).

## 5. Non-functional requirements
NFR-01 ... (reproducibility by seed, response time, runs on Windows and macOS).

## 6. Constraints
The class contract in `docs/contract/` (no extra keys; it is not edited here).

## 7. Open questions
Questions not decided yet. Settled decisions go to `decisions.md`.

## 8. Traceability
Requirement -> use case -> test case.
