# W0.3 Owner Decision and Specialist Review Register

- **Status:** Phase 0 decision register; all unresolved items are explicitly deferred, not approved
- **Workstream:** W0.3 — [Issue #17](https://github.com/b3slavko/ppaass/issues/17)
- **Related baselines:** [Data inventory and trust boundaries](data-inventory-classification-trust-boundaries.md); [Evidence source, retention and deletion policy](evidence-source-retention-deletion-policy.md); [Authorization, audit and untrusted-content controls](authorization-audit-untrusted-content-controls.md)

## 1. Purpose and decision rule

This register closes the Phase 0 documentation gap between identifying unresolved security/data decisions and assigning each one an accountable owner role, impact, interim constraint and revisit trigger.

**Deferred does not mean approved.** The project owner must appoint a named individual to each accountable role before the relevant decision gate. Until then, the role listed below is the required decision owner, not a claim that a person has accepted the responsibility.

A deferred decision is acceptable for the Phase 0 handoff only when:
1. its accountable owner role is identified;
2. its impact and safe interim constraint are explicit;
3. the phase/event that forces reconsideration is explicit; and
4. affected implementation or data processing remains gated until approval.

## 2. Owner decision register

| Decision area | Accountable owner role (to be named) | Required specialist input | Impact if unresolved | Interim constraint | Revisit trigger |
|---|---|---|---|---|---|
| Data classification, data ownership and handling labels | Business information owner / data owner | Security, privacy, records management | Cannot determine permitted access, storage, sharing or processing by data class | Treat classification as provisional; do not claim formal labels or compliance | Before real/confidential data is ingested or any production data flow is approved |
| Personal, sensitive or regulated data and applicable obligations | Business data owner | DPO/privacy, legal, compliance; security as needed | Legal basis, notices, rights, DPIA/assessment and contractual obligations remain unknown | No legal basis, regulatory applicability or compliance status is assumed | Before collecting or processing personal/sensitive data and before pilot/production approval |
| Evidence source authority and reference/copy mode | Source-system owner plus business/data owner | Document owner, security/privacy, SharePoint service owner | Conflicts, revocation, freshness and deletion authority cannot be safely resolved | Use only approved source access; do not assume authority to modify/delete remote sources | Before implementing each source connector or enabling managed copies |
| Retention, deletion, legal hold and records schedule | Business data owner | Records manager, legal, DPO/privacy, security | Cannot implement final schedules or promise deletion/erasure | No numeric retention period or physical-erasure guarantee; honor only formally authorized holds | Before persistent data classes are enabled and before pilot/production data is retained |
| Backup lifecycle, recovery objectives and restore authority | IT/platform service owner | Security, records manager, business continuity | Recovery and deletion guarantees cannot be stated | Backups remain in the data lifecycle; restored data must not be exposed before policy/tombstone replay | Before production backup configuration or production data restore |
| SharePoint synchronization authority and conflict behavior | SharePoint/service owner | Document/source owner, platform operations, security | Risk of stale copies, overwrite, resurrection or unauthorized remote deletion | No sync direction or conflict winner is assumed; conflicts must not cause destructive overwrite | Before enabling SharePoint synchronization beyond a controlled test |
| Identity and membership authority, freshness and revocation | Identity service owner | IAM/security, application owner, business data owner | Project/resource authorization cannot be considered production-ready | Server-verified identity only; unknown/stale membership does not grant access | Before implementing authorization cache or enabling multi-project/production access |
| Audit durability, outage semantics, access and retention | Security owner | Audit/records, platform/application owner, privacy/legal | Protected actions may lack reliable accountability or over-retain sensitive audit data | Never silently ignore required audit failure; final fail-closed/outbox choice remains open | Before protected mutations or production operations rely on the audit sink |
| File formats, scanning, quarantine and extraction thresholds | Document ingestion service owner | Security, platform, process/document owners | Malicious or low-confidence content may be mishandled | Allowlist formats; unscanned/unsupported/suspicious content is not treated as clean evidence | Before accepting user uploads or enabling automated extraction |
| AI provider, processing location, contract and allowed data classes | AI service/provider owner | Data owner, security, DPO/privacy, procurement, legal | External disclosure, residency, retention and subprocessor risks remain unapproved | No data class is implicitly approved for provider processing; minimize/redact and block unapproved dispatch | Before sending any non-public or personal data to an external provider |
| Provider-side prompt/completion retention and deletion | AI service/provider owner | Procurement, legal, DPO/privacy, security | Application cannot promise provider-side erasure or retention behavior | Do not claim provider-side deletion; avoid unnecessary durable prompt/completion storage | Before approving provider use for each data class |
| Secrets, rotation and emergency access | IT/platform service owner | Security/IAM | Credential exposure or inability to revoke/recover safely | Server-side secret references only; no secrets in source, prompts or telemetry | Before provisioning production credentials or granting privileged access |
| Hybrid placement, network egress and environment separation | IT/platform service owner | Security/network, data owner, AI provider owner | Data location, trust boundary and operational responsibility remain ambiguous | Separate environment identities/stores/credentials; restrict egress to explicitly approved routes | Before selecting deployment topology, opening network routes or moving data between zones |
| Incident response, monitoring and operational ownership | Security service owner | IT operations, application owner, business continuity, privacy/legal as applicable | Failures may not be detected, escalated or recovered consistently | No production-readiness claim; monitoring and escalation owners must be assigned | Before pilot with real data and before production go-live |

## 3. Unresolved compliance and governance questions

The following questions require answers from the organization's accountable specialists. This register does not infer that a particular law, certification or regulatory regime applies.

### Privacy and personal data
- Which personal or special-category data types are expected in process documents and analyst inputs?
- Who is the controller and, where relevant, which parties act as processors or subprocessors?
- What lawful basis, transparency/notice, data-subject rights and DPIA or equivalent assessment obligations apply?
- Are there restrictions on international transfers, processing locations or remote support access?

**Required reviewers:** business data owner, DPO/privacy specialist, legal counsel; procurement/provider owner for processor terms.

### Records, retention and deletion
- Which corporate records schedules apply to source documents, derived process knowledge, findings, audit events and telemetry?
- Who can authorize legal holds, release them and approve source-system deletion?
- What exceptions apply to backups, immutable logs and provider-side retention?

**Required reviewers:** records-management owner, legal counsel, DPO/privacy specialist, business data owner.

### Security and enterprise IT
- Which organizational security policies, identity standards, approved hosting zones, vulnerability-management and incident-notification requirements apply?
- What security assessment, threat-model review, penetration testing or supplier assurance is required before pilot/production?
- What audit immutability, access review, incident escalation and recovery evidence is required?

**Required reviewers:** security architecture/service owner, IAM owner, IT/platform operations, audit/risk owner.

### AI provider and procurement
- Which provider, endpoint, processing region, contract terms and subprocessor list are approved?
- Are prompts/completions used for training or service improvement, and what retention/deletion commitments are contractually supported?
- What data classes may be transmitted, under what redaction and approval controls?

**Required reviewers:** AI/provider owner, procurement, legal, DPO/privacy, security and business data owner.

### Accessibility and user research boundary
- Which organizational accessibility standard and assistive-technology testing obligations apply to the eventual application?
- Which representative analyst groups and permitted process materials may be used for Phase 0.5 research?

**Required reviewers:** product owner, accessibility specialist, research/privacy contact and representative-user sponsor.

## 4. Phase 1 and validation-gate consequences

- Phase 1 may design provider-neutral interfaces, authorization boundaries, lifecycle contracts and operational hooks using the safe interim constraints above.
- Phase 1 must not activate a deferred data flow, source connector, external provider route, retention schedule, privileged operation or production recovery process until its accountable decision and required specialist review are recorded.
- Any unresolved item affecting real data use is a **go/no-go dependency** for the relevant Phase 0.5 prototype or pilot scenario. Prefer synthetic/anonymized data where approval is absent.
- The project owner must assign named individuals to the owner roles before the corresponding decision gate; the agent cannot appoint organizational owners or provide legal/security sign-off.
- Decisions and approvals must be recorded with decision date, approver, scope, evidence and review/expiry trigger. Material architectural changes follow the ADR process.

## 5. Acceptance boundary

This register, together with the three linked W0.3 baselines, is intended to satisfy the Phase 0 requirement to identify specialist review needs and explicitly bound unresolved compliance questions.

It is not evidence that the required specialists have reviewed or approved the design, that legal obligations have been determined, or that security controls are implemented. Issue #17 may close as a **Phase 0 design-baseline work item** only after the project owner accepts the documented deferrals and owner-role assignments. All production and real-data approval gates remain in force.
