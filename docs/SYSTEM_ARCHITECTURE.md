# System architecture

FastAPI owns job coordination and the local SQLite database. The browser receives presentation data through the HTTP API. Provider credentials belong in the backend environment. The execution boundary must keep those credentials and the database away from arbitrary generated Python. The relationships below describe the logical data model. Consult the database models for the physical schema.

The backend processes benchmark work sequentially and the dashboard polls for progress. SQLAlchemy persists the run observations. Provider adapters use compatible chat-completion endpoints, including Gemini's compatibility API. The development environment uses Python 3.11.18, Qiskit 2.6.3 and Qiskit Aer 0.18.4. Enable the isolated Docker worker with `QISKITBENCH_DOCKER=1` after building the worker image. The offline Bell demonstration uses explicitly bundled code.

## Component boundaries

```mermaid
flowchart LR
  UI[React dashboard] --> API[FastAPI]
  API --> Jobs[Benchmark and repair service]
  Jobs --> Provider[LLM adapter or offline templates]
  Jobs --> Check[Static validator]
  Check --> Worker[Isolated execution worker]
  Worker --> Aer[Qiskit Aer]
  Jobs --> DB[(SQLite)]
  API --> Reports[Analytics and exports]
  Reports --> DB
```

## Data flow

```mermaid
flowchart TD
  Metadata[Public contract] --> Prompt[Generation prompt]
  Prompt --> Model[Selected provider]
  Model --> Raw[Raw response and source]
  Raw --> Tests[Public evaluation]
  Tests --> Feedback[Permitted diagnostic feedback]
  Feedback --> Model
  Raw --> Archive[(Experiment records)]
  Tests --> Archive
  Final[Final candidate] --> Hidden[Held-out evaluation]
  Hidden --> Archive
  Archive --> Dashboard[Charts and exports]
```

## Code generation

```mermaid
flowchart LR
  Task[Task contract] --> Template[Prompt strategy]
  Template --> Call[Provider request]
  Call -->|Response| Parse[Extract Python]
  Call -->|Provider failure| Log[Record infrastructure event]
  Parse --> Validate[Validate syntax and interface]
  Validate --> Evaluate[Evaluate public behavior]
```

## Failure analysis

```mermaid
flowchart TD
  O[Observed outcome] --> P{Provider response?}
  P -->|No| I[Infrastructure failure]
  P -->|Yes| V{Static checks pass?}
  V -->|No| A[Parse or validation category]
  V -->|Yes| R{Worker completed?}
  R -->|No| W[Record runtime or resource evidence]
  R -->|Yes| S{Tests pass?}
  S -->|No| F[Record failed observable and comparison]
  S -->|Yes| OK[Pass]
```

## Repair workflow

```mermaid
flowchart LR
  Initial[Shared initial source] --> P{Public tests pass?}
  P -->|Yes| H[Final held-out evaluation]
  P -->|No| B{Repair budget left?}
  B -->|No| H
  B -->|Yes| F[Select feedback allowed by mode]
  F --> M[Request revision from same model]
  M --> V[Validate and run public tests]
  V --> P
```

## Batch workflow

```mermaid
flowchart LR
  C[Freeze configuration] --> V[Verify references]
  V --> S[Select task and model]
  S --> G[Draw independent initial sample]
  G --> Modes[Evaluate each selected arm]
  Modes --> Save[Persist results]
  Save --> Next{More uncancelled work?}
  Next -->|Yes| S
  Next -->|No| Metrics[Summarize completed observations]
```

## Logical entity relationships

```mermaid
erDiagram
  RUN ||--o{ GENERATION : contains
  TASK ||--o{ GENERATION : specifies
  MODEL_CONFIGURATION ||--o{ GENERATION : configures
  GENERATION ||--o{ REPAIR : seeds
  GENERATION ||--o{ EXECUTION : evaluates
  REPAIR ||--o{ EXECUTION : evaluates
  EXECUTION ||--o{ TEST_RESULT : records
  EXECUTION ||--o{ FAILURE : yields
  RUN ||--o{ METRIC : summarizes
```

The actor diagram appears in [Proposed system](PROPOSED_SYSTEM.md).

## Use cases

Mermaid has no dedicated use-case notation, so actors are drawn as rounded nodes and use cases as stadium nodes.

```mermaid
flowchart LR
  Student([Student / researcher])
  Examiner([Examiner / viewer])
  LLM([LLM provider])
  Aer([Qiskit Aer worker])

  subgraph QiskitBench AI
    UC1([Browse benchmark tasks])
    UC2([Generate Qiskit code])
    UC3([Execute and test a circuit])
    UC4([Inspect circuit, histogram and statevector])
    UC5([Run automated repair])
    UC6([Configure and run a benchmark])
    UC7([Monitor live progress / cancel])
    UC8([Analyse failures and compare models])
    UC9([Export CSV, JSON, report or PNG])
    UC10([Run offline demonstration])
  end

  Student --> UC1 & UC2 & UC3 & UC5 & UC6 & UC7 & UC10
  Examiner --> UC4 & UC8 & UC9 & UC10
  UC2 --> LLM
  UC5 --> LLM
  UC6 --> LLM
  UC3 --> Aer
  UC5 --> Aer
  UC6 --> Aer
```

## Static validation policy

`backend/quantum/validation.py` runs before any worker. It is a pre-filter, not a sandbox.

| Check | Accepted | Rejected and category |
|---|---|---|
| Syntax | Any parseable Python | Parse errors become *Python syntax error* |
| Imports | `QuantumCircuit`, `QuantumRegister`, `ClassicalRegister` from `qiskit`/`qiskit.circuit`; common gate classes from `qiskit.circuit.library`; `math`; `numpy` (as `np`) | `execute`, `Aer`, `BasicAer`, `qiskit.providers.aer` become *Unsupported or deprecated Qiskit API*; `os`, `subprocess`, `sys` and other modules become *Invalid or unsafe generated code* |
| Names used but not imported | — | `np`, `pi`, `QuantumRegister`, ... become *Missing import* |
| Structure | One top-level `build_circuit` with the exact task signature, optional helper functions, constants, docstrings | Wrong name or parameters become *Incorrect function signature*; module-level calls, decorators, lambdas, `try`, classes become *Invalid or unsafe generated code* |
| Members | Current `QuantumCircuit` methods (`h`, `cx`, `mcx`, `if_test`, `append`, `compose`, ...) and `math`/`numpy` functions | Removed APIs (`c_if`, `cnot`, `u3`, `cu1`, `bind_parameters`, ...) become *Unsupported or deprecated Qiskit API* with a specific message; dunder or private access becomes *Invalid or unsafe generated code* |
| Size | ≤ 32 KiB source, ≤ 3000 AST nodes, exponents ≤ 64 | *Resource limit violation* |

The allowlist is deliberately broad enough for idiomatic model output. If a benchmark failure came only from validator strictness, it would measure the policy rather than the model.

## Live progress

`GET /api/benchmarks/{id}/events` is a Server-Sent Events stream. It emits a `progress` event whenever status or the completed count changes, and a final `done` event. The experiment detail page subscribes with `EventSource` and falls back to polling `GET /api/benchmarks/{id}/progress` if the stream cannot be held.
