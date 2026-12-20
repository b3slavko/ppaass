# Engineering Standard — PPAASS Prototype

- **Status:** Accepted by the project owner on 2026-12-20.
- **Applies to:** Phase 0.5 prototype (W0.7), including work tracked by Issues #58–#64.
- **Decision baseline:** Pragmatic TDD; risk-based test coverage; CI with automatically built and published versioned artifacts (CD artifact).
- **Technology:** Tool- and language-neutral until the technology stack is selected and approved in Issue #59.
- **Owner:** Project owner; do not infer named technical or operational owners.

## 1. Purpose and principles

This standard defines how contributors design, implement, test, review, integrate and package prototype changes. Its purpose is to keep every increment demonstrably correct, architecture-aligned, reproducible and safe without imposing unnecessary enterprise process.

1. Prefer small, working increments over large batches.
2. Derive implementation from user-visible behavior, acceptance criteria and approved component contracts.
3. Preserve the accepted modular-monolith boundaries and ADR decisions.
4. Make quality evidence part of the change, not a final activity.
5. Automate repeatable checks; retain human approval for material decisions and merges.
6. Never claim a test, review, security property or delivery action that has not actually occurred.

## 2. Delivery workflow

Each substantial change follows this sequence:

1. **Understand:** identify the user need, acceptance criteria, affected C4/L4 components, contracts, dependencies, risks and explicit exclusions.
2. **Design:** describe the smallest coherent change. Record material architectural decisions through an ADR or obtain project-owner approval before implementation.
3. **Specify tests:** define expected behavior, examples, negative cases and relevant failure modes. For behavior with meaningful business or safety risk, write an executable failing test before production implementation.
4. **Implement:** make the smallest change that satisfies the specification and preserves module boundaries.
5. **Refactor:** improve design while keeping the relevant test suite green.
6. **Verify:** run the required local checks and inspect the diff, test output and generated artifacts.
7. **Review:** open a focused PR linked to its Issue; describe behavior, design, test evidence, risks and deviations. Resolve review feedback.
8. **Integrate:** merge only after required CI checks pass and human approval is obtained.
9. **Deliver:** CI builds and publishes a versioned, traceable artifact from the approved main-branch commit. Deployment is a separate action and is not implied by artifact publication.

For a change that is not well suited to test-first development (for example, exploratory UI layout, generated scaffolding or configuration wiring), contributors may implement a small spike first. They must then add appropriate automated tests or documented verification before the change is considered complete. Explain the exception in the PR.

## 3. Pragmatic TDD

TDD is the preferred approach for domain behavior and risk-bearing logic, not a mechanical rule that every line or file must have a test written first.

### Apply test-first by default to

- Domain rules, state transitions and workflow policies.
- Authorization decisions, project/resource isolation and tool execution policies.
- Quality gates, deterministic rules and evidence/provenance validation.
- Document identity, versioning, checksums and ingestion failure handling.
- Input validation, contract mapping and typed error behavior.
- Concurrency, idempotency and recovery behavior where included in prototype scope.

### Use pragmatic alternatives where appropriate

- UI composition, visual styling and layout exploration may start with a small implementation or prototype; add component/interaction tests and relevant accessibility checks before merge.
- Framework wiring, dependency injection and generated boilerplate may use integration/smoke tests rather than artificial unit tests.
- Exploratory spikes may be disposable and must not silently become production-path code. If retained, add tests and review the design before merge.

### Red-Green-Refactor expectations

- A test should fail for the intended reason before relying on it as evidence that the implementation works.
- Implement only enough behavior to make the test pass.
- Refactor with tests remaining green.
- Tests must assert externally observable behavior, not mirror private implementation details.
- Include meaningful negative and boundary cases; avoid testing only the happy path.
- Do not weaken or delete a test merely to make CI pass. If requirements change, update acceptance criteria and tests transparently.

## 4. Risk-based test strategy

Choose test depth based on impact, likelihood, exposure and difficulty of detecting failure. Record the rationale for high-risk changes in the Issue or PR.

### Risk tiers

| Tier | Typical characteristics | Minimum verification expectation |
|---|---|---|
| Critical | Authorization/security boundary, evidence integrity/provenance, quality gate, analyst approval boundary, destructive or irreversible behavior | Test-first where applicable; focused unit tests; integration/contract tests at affected boundaries; negative/abuse cases; regression test; explicit PR review |
| High | Core workflow, persistence/versioning, AI response validation, document ingestion, concurrency or failure handling | Unit tests for rules; integration/contract tests for dependencies; error and boundary cases; regression coverage |
| Normal | Standard application behavior, mapping, UI interactions and non-critical integrations | Relevant unit or component tests; integration tests where a boundary is crossed; smoke/regression checks |
| Low | Static content, low-risk presentation or non-executable documentation | Appropriate Markdown/link/build validation; manual review where automation adds little value |

These tiers guide proportional verification; they do not waive mandatory security or acceptance requirements.

### Test levels

- **Unit:** fast, isolated tests for domain rules, policies, validators, transformations and state logic.
- **Component:** test one component through its public interface, using controlled dependencies.
- **Contract:** verify that providers and consumers honor documented L4/API/data contracts, including schemas, errors and compatibility expectations.
- **Integration:** exercise real interactions between selected modules and infrastructure adapters, using disposable/local test dependencies.
- **End-to-end:** verify the critical analyst journey across the integrated prototype. Keep the suite small and representative.
- **Security and abuse:** test authorization denial, cross-project/resource access, untrusted input, prompt-injection boundaries and unsafe tool requests as relevant.
- **AI evaluation/regression:** assess representative prompts and outputs against versioned cases and explicit rubrics; distinguish deterministic schema/policy checks from probabilistic quality assessment.
- **Manual exploratory/usability:** record the scenario, environment, observations, result and unresolved issues. Manual checks supplement but do not replace automatable regression tests.

### Coverage policy

- Do not impose one arbitrary repository-wide line-coverage percentage as the definition of quality.
- Use coverage reports as diagnostic evidence to find untested code and changed paths, not as a substitute for assessing assertions and scenarios.
- Critical and high-risk behavior must have explicit tests for relevant success, denial, invalid input, boundary and failure paths.
- For each Issue, identify the important behaviors and risks that must be covered. For each PR, explain any material uncovered risk.
- Coverage thresholds may be introduced for a specific module or risk tier when a baseline and rationale exist and the threshold does not incentivize low-value tests.

## 5. AI-specific testing and controls

- Unit and ordinary CI tests must not require network access to an external model provider. Use deterministic fakes, mocks or recorded fixtures.
- Test prompt/request construction, schema validation, normalization, missing/extra fields, malformed output, refusal, timeout and provider errors.
- Treat model-generated findings as untrusted candidates. Tests must verify evidence linkage, uncertainty and analyst confirmation boundaries.
- Deterministic mandatory rules must have reproducible tests for pass, fail, not-applicable and insufficient-evidence outcomes. Insufficient evidence must never pass.
- Maintain a versioned evaluation set for representative quality cases when the LLM quality slice is introduced. Record model/provider, prompt, schema and evaluation-set versions for each evaluation run where available.
- Probabilistic quality scores are evaluated against an agreed rubric and reviewed as trends; do not make a flaky single LLM response a mandatory deterministic CI assertion.
- External AI dispatch remains disabled in local/CI workflows unless separately approved under project data/security/provider gates. The approved prototype can be developed and tested using mock providers and synthetic/local fixtures.

## 6. Continuous Integration

Every PR must trigger an automated CI workflow. The exact tools and job definitions are selected after the technology stack is approved in Issue #59.

### Required CI stages

1. Checkout and reproducible dependency installation using the committed lockfile or equivalent.
2. Formatting and lint checks.
3. Static analysis and type checking where supported by the selected stack.
4. Unit and component tests.
5. Contract and integration tests relevant to the change.
6. Security/dependency and secret checks appropriate to the stack.
7. Application build and artifact validation.
8. Publish test reports and build metadata as CI artifacts where supported.

### Merge gate

- All required, applicable checks must pass.
- A skipped or unavailable check must be explicitly explained; it is not a pass.
- No unresolved critical/high-risk defect or failing required test may be hidden by marking a check optional.
- PR review and owner approval remain required according to repository rules.
- Protect `main` against direct feature changes and require PR-based integration. Configure branch protection/rulesets when repository permissions and selected CI setup allow it.

## 7. Continuous Delivery — artifact-first

For Phase 0.5, CD means producing a versioned, traceable build artifact, not deploying automatically.

- A successful main-branch pipeline builds the application from the exact merged commit.
- Each artifact is associated with repository, commit SHA, build/run identifier and version/tag where applicable.
- Keep build outputs reproducible to the extent supported by the chosen toolchain; pin dependencies and record build/runtime versions.
- Publish artifacts to the repository's approved artifact location with access controls appropriate to the project.
- Do not embed secrets, real/confidential data, local environment files or test corpus content in the artifact.
- Do not automatically deploy to production. Test-environment deployment may be proposed separately after the prototype build and operational prerequisites are understood.
- Failed builds must not publish an artifact as a successful release.

## 8. Branches, pull requests and change size

- Use a dedicated short-lived branch per coherent Issue/task.
- Keep PRs small enough to review, test and revert independently.
- Link every substantial PR to its Issue and state the user-visible change, affected components/contracts, design decisions, tests run, CI result, risks and known limitations.
- Prefer squash merge, consistent with current repository practice.
- Do not merge without required checks and explicit human approval.
- Avoid unrelated refactoring. If a necessary discovery requires scope expansion, update the Issue and obtain approval before broadening the change.
- Update contracts, architecture, tests and user/developer documentation in the same logical change when behavior or interfaces change.

## 9. Definition of Done

A change is done only when all applicable items are true:

- [ ] Issue acceptance criteria are met and evidenced.
- [ ] Implementation respects approved architecture, component responsibilities and contracts.
- [ ] Test strategy is proportionate to documented risk.
- [ ] Tests cover important success, negative, boundary and failure behavior.
- [ ] Relevant unit/component/contract/integration/E2E/security/AI checks have run as applicable.
- [ ] Formatting, lint, static analysis/type checks and build pass where configured.
- [ ] No known failing test is concealed or silently skipped.
- [ ] Documentation and traceability are updated.
- [ ] CI is green and PR review is complete.
- [ ] Known gaps, residual risks and unrun checks are disclosed.
- [ ] Artifact is produced from the merged commit when the change participates in a deliverable build.

A feature is not complete merely because code exists or a PR is open.

## 10. Phase 0.5 implementation constraints

- Preserve the approved 42 Core / 4 Light / 10 Out component allocation.
- Keep the implementation a modular monolith; logical component boundaries do not require separate deployable services.
- Use synthetic/local fixtures and mock AI provider behavior until applicable data, security and provider approvals explicitly permit otherwise.
- Do not implement Out components or silently expand scope to depend on them.
- Do not claim production readiness, compliance, security certification or accessibility conformance based solely on prototype checks.
- The final technical verification and dry run in Issue #64 must provide evidence before the project owner decides whether to proceed to the three analyst sessions.

## 11. Adoption and change control

This standard was explicitly approved by the project owner on 2026-12-20 and is mandatory for Phase 0.5 prototype work (W0.7). `AGENTS.md` contains the concise agent operating requirements. Tool-specific implementation details may be maintained in CI configuration and contributor documentation, provided they remain consistent with this standard.

Material changes to this standard require project-owner approval. Tool-specific implementation details may be maintained in CI configuration and contributor documentation, provided they remain consistent with this standard.
