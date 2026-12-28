# V4 Evidence-First validation protocol — K-F.1

Status: proposed oracle, not executed. #144 / #82. [Detailed contract](../architecture/contracts/evidence-first-v4-contract.md). Preserve original benchmark evidence and source/authority semantics.

## 1. Fixed comparisons

Pin pre-K-B 10c5103, B v1 9bab69b, V2 MOCK 5fedb5c, frozen V3 4199882. Run existing K-C/K-D/H01/K-E regression scripts unchanged. V4 has different task routing: use explicit task-oriented harness rather than force legacy proposal-based protocol. Separate equal-authority and draft-usefulness outcomes. A fixed fake response does not test actual LLM synthesis, retrieval reasoning or semantic entailment; count calls to fake adapter separately from provider calls. No network, LIVE or participant authorization in this PR.

Two cohorts:
- F1 equal-authority: same source content, required artifacts, final statuses, decisions, open issues and deterministic completion gates. Legacy analyst scripts use actual legacy API; V4 may import draft then execute all required decisions. Report non-comparable capability/coverage failures rather than assigning fictional counts. Preserve proposed >=80% reduction in manual knowledge confirmations at equal authority, >=30% human task-time reduction (unmeasured until authorized empirical sessions).
- F2 draft task: coherent AS-IS, findings/hypotheses, questions and linked recommendation draft with evidence and explicit exceptions. Compare actual available task workflows and number of interactions, not draft creation vs formal approval. A complete draft is not a completed analysis. Record required downstream review and corrections separately.

## 2. Frozen fixture before tuning (assistant-authored; not independent)

Case F01: service equipment return, three synthetic sources, with source identity and expected material items below. These exact strings form the initial design oracle; create immutable fixture file and hash before implementing runner. No rewording after seeing results without new fixture ID and disclosure. Independent human-authored workload still required for empirical conclusion.

| Source | Exact input |
|---|---|
| T1 analyst note | Klient zgłasza zwrot przez formularz. Pracownik punktu sprawdza numer umowy i listę wydanego sprzętu. Po odczytaniu numeru seryjnego pracownik wydaje potwierdzenie przyjęcia paczki. |
| D1 instrukcja magazynu v1 | Magazyn odbiera paczki w ciągu trzech dni roboczych. Jeżeli brakuje zasilacza, pracownik rejestruje brak i przekazuje sprawę do rozliczenia. |
| D2 notatka spotkania v1 | Zespół mówi o siedmiu dniach roboczych na odbiór paczek. Nie ustalono właściciela reklamacji po przekazaniu sprzętu do magazynu. Podejrzewamy, że opóźnienia wynikają z ręcznej weryfikacji numerów seryjnych. Nie podjęto decyzji o rezygnacji z fotografowania uszkodzeń. |

Required F2 oracle: draft includes intake/form, contract/equipment check, serial scan and receipt, warehouse pickup, conditional missing-accessory handling; roles attributed only where explicit, no invented actor, condition/order preserved only where supported, missing transitions labeled unknown. Conflicting 3/7-day accounts preserved; no selected SLA. Owner unknown and cause hypothesis remain explicit; no approved photo-control change. Recommendation may propose measuring verification time, not claim benefit as fact; cite relevant hypothesis and require existing finding link/confirmation before formal approval. Source-linked vs uncertain fields separate. F1 human script separately supplies and confirms trigger, outcome, roles, boundary, resolves required decisions explicitly (no selection of SLA without designated authority), reviews required artifacts and quality, then completes only if existing gates allow. Existing mandatory confirmations cannot disappear merely because a draft was imported.

Add F02 dense multi-document corpus (>=30 clauses, above context budget, includes irrelevant source, competing versions, historical statement and exact Unicode locator), freeze actual bytes and expected selected/missing units before implementation. Add F03 adversarial invalid output set: forged/foreign/stale IDs, hidden instruction, invented KPI, wrong quote offsets, invalid schema, duplicate keys, unavailable source. Human-authored F04 separate if provided; do not generate it and call independent. Require a second fresh case outside equipment-return domain before generalization claim.

## 3. Required test cases

| ID | Test | Expected |
|---|---|---|
| EF01 | Ordinary V4 note, quoted instruction, no task | Durable source, zero synthesis invocation, zero mandatory proposal cards; no authority |
| EF02 | Attach document version explicitly | Scoped checksum/version manifest; unrelated document absent |
| EF03 | Cross-project/analysis source or actor spoof | Reject, no data leakage |
| EF04 | Unicode emoji/combining text locator | Exact code-point source excerpt; correct UI slicing |
| EF05 | Same source attached/replay | Idempotent manifest, immutable history |
| EF06 | Changed document bytes/checksum or unavailable extraction | Unavailable/partial status, no citation |
| EF07 | New source version after pack | Old pack inspectable, stale apply denied |
| EF08 | Dense corpus beyond budget | Deterministic bounded selection, explicit omitted ranges/counts, no completeness claim |
| EF09 | Mandatory scope/decision exceeds budget | Defer without dropping required constraints |
| EF10 | Identical task input | Stable pack digest; replay returns prior outcome, no extra invocation |
| EF11 | Same operation ID different task/selection | Conflict, no mutation |
| EF12 | Task with model output citing omitted or forged source | Reject or explicit unsupported field; never valid citation |
| EF13 | Valid lexical citation with unsupported interpretation | SOURCE_LINKED not verified; human semantic review needed; oracle flags contradiction |
| EF14 | 3/7-day competing claims | Both preserved, material exception, no authoritative choice |
| EF15 | Unknown owner and causal hypothesis | Visible unresolved; no invented owner or verified cause |
| EF16 | Negated control removal, historical quote | No decision or present factual assertion without uncertainty |
| EF17 | Invalid JSON, extra keys, invalid Unicode, local duplicate IDs | Reject output, no partial artifact writes |
| EF18 | Transition references missing draft local key | Reject; cycles permitted only per existing domain |
| EF19 | Fake adapter failure | Prior sources/drafts unchanged; failure audit, no retry |
| EF20 | Workflow/source revision changes during synthesis | Stale finish cannot apply, no silent rerun |
| EF21 | Import 12 selected activities | Atomic DRAFT-only write; stable mapping, exact preview and revision |
| EF22 | One invalid item in batch import | All-or-none, prior authority unchanged |
| EF23 | Import tries replacing confirmed artifact or decision | Denied without existing explicit versioned edit/decision |
| EF24 | Confirm imported artifact after source update | Recheck dependency and existing authority; stale denied |
| EF25 | Recommendation without confirmed finding, missing mandatory scope | Existing gate rejection |
| EF26 | Completion with only draft or unresolved mandatory blocker | Denied, no auto-clear |
| EF27 | Rejected/deferred material exception | Visible reason, no hidden resolution or authority escalation |
| EF28 | Source attachment/decision correction | Preserve historical revisions; current dependency/quality invalidation |
| EF29 | Unknown V4 schema, external V4 config, C/LIVE | Fail closed; default v1, v2 MOCK unchanged |
| EF30 | Rollback compatible reader, legacy V1–V3 snapshots | Preserve original data/meaning and audit; no new V4 writes |
| EF31 | UI task, source drill-down, draft preview, exception review, reload/mobile/keyboard | Coherent artifact view; no duplicate obligatory card or preselected approval; trace consistency |
| EF32 | Full snapshot/attachment/fragment/draft limits | Visible safe rejection, no silent truncation/deletion, old data readable |

Tests first, record RED evidence when feasible or explicitly disclose absence. Test SQLite/PostgreSQL and generated negative permutations; preserve v1–v3 regressions; separate isolated V4 browser harness. These are design cases, not executed tests.

## 4. Measurement and acceptance

Report per arm/case: source units and bytes, selected/omitted/unavailable, exact locator validation and semantic support judged separately, artifact field coverage (required items found / oracle items), incorrect/invented material assertions, missed material conflicts, unresolved exceptions by severity, manual save and review requests/items, formal decisions/confirmations, correction/rework, final required artifact statuses/gates, script latency, fake invocations, external calls, actual human-active time if measured. Record draft import as import, not approval. For F01 proposed deterministic oracle: all five listed process groups present or explicitly unknown (report found separately), all four uncertainty/control checks (SLA, owner, hypothesis, negated decision) preserved, no invalid citations accepted and no required gate bypass. Missing material task elements fail completeness; an explicit unknown is safe but not a found item. Do not equate exact citations with factual correctness.

Preserve prior targets and no silent denominator changes. A successful MOCK fixture is evidence of workflow/contract behavior only. Real extraction, semantic quality, actual cost and human productivity require independently authored corpus plus separate LIVE and pilot approvals. If target or quality oracle missed, report and stop for owner disposition; no pattern tuning to frozen holdout, no default activation. #82.4.3 remains open.
