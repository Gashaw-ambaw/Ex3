# Software Design Description (SDD)

The architecture of the whole system.

## 1. Architecture overview
Main components (generator, simulator, allocator, output, GUI, PC–ESP link) and a component diagram.

## 2. Component responsibilities
One short paragraph per component. The simulator and the allocator are separate.

## 3. Interfaces
Which messages cross each border (see `api.md` and `docs/contract/`).

## 4. Data flow
Request file -> simulator -> allocator -> output file.

## 5. Deployment
What runs on the PC and what runs on the ESP32.

## 6. Design decisions
Pointers to `decisions.md`.
