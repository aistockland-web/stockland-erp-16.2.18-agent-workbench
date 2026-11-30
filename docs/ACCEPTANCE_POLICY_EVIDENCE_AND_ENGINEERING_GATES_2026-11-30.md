# Acceptance policy: evidence-based legal/payroll acceptance and international-standard engineering gates

Effective 30 November 2026, on the Owner's instruction. Applies to Stockland ERP 16.2.18 and later.

**CAP review basis (30 November 2026):** this review checked the current `main` tree of `aistockland-web/stockland-erp-16.2.18-agent-workbench` at `cc19527cb7645eb3f2d3a1d2151852910b82903e`, its latest reported commit status (no status entries returned), and the linked ERP source repository `aistockland-web/Erp-version-16.1.89` at `69d64c9ecbd2ef86730052076bc12f51573f6e6b`. A missing path or run result is treated as an evidence gap, not proof that the underlying product control is absent. No source code, installer binary, or production environment was changed in this review.

## 1. Two separate tracks

| Track | Decided by | Rule |
|---|---|---|
| **A. Legal and payroll** | The evidence on file in GitHub | Acceptance rests on the supporting evidence being present and traceable. No developer sign-off, attestation or ceremony is required or requested. |
| **B. Engineering** | International best practice (section 3) | Each gate has a standard, a test, an automated or recorded proof, and a pass rule. A green build alone never closes a gate. |

The tracks do not trade off against each other: strong legal evidence cannot waive an engineering gate, and a passing test run cannot stand in for legal evidence.

## 1a. Release rule (amended 30 Nov 2026, same day)

Publishing a GitHub pre-release needs no formal Owner acceptance and no developer attestation. A release is published when:
1. the engineering gates in section 3 that apply to the change pass, and
2. the GitHub release gates (CI matrix, security gates, installer verification) pass on the exact commit.

Any procedure that adds an approval step beyond these two conditions is removed. Concretely:
- The in-product "live ready" check no longer waits for an Owner go-live record. Release approval reads `AUTHORIZED_BY_ENGINEERING_GATES` when the schema and engineering checks pass; an Owner record stays optional and is shown as `AUTHORIZED_BY_OWNER` if someone records one.
- The legacy 16.1.98 workflow no longer asserts that an "Owner-approved" plan is listed in the receipt.
- Release notes list open engineering gates; they do not list Owner decisions as blockers.

Kept on purpose, because they protect data and money at run time rather than gate a release: Branch Manager release of POS sales, maker/checker on payroll rules, the encrypted payroll-opinion vault, and approval of the additive HR table schema before it touches a live database. These are product behaviour, tested in CI, and do not block publishing a pre-release.

## 2. Track A: legal and payroll evidence

### 2.1 What counts as sufficient evidence (all items traceable in GitHub)
1. **Source:** the instrument, article/clause and official publication URL or file, with a SHA-256 of any stored copy.
2. **Effective dates:** start (and end, if any) per rule; overlapping open-ended rules are rejected by the engine.
3. **Parameters:** the exact numbers the engine uses, versioned and effective-dated in the rule register. Nothing is defaulted silently.
4. **Opinion or declaration:** the supporting legal/payroll opinion or the Owner's recorded declaration, attached to the exact rule set.
5. **Test proof:** worked examples and the payroll-cycle test, reproducible from the repository.
6. **Decision record:** who approved the rule set and when, written to the audit chain.

When items 1-6 are present, Track A is accepted on that evidence. The developer is not asked for a separate acceptance.

### 2.2 Owner decision and legal/payroll disposition

The following is the recorded Owner decision and its evidence references. The workbench repository does not mirror the referenced HR source documents; those paths must remain traceable in the authoritative ERP evidence location.
| Item | Where | Status |
|---|---|---|
| Official sources: Labour Proclamation 1156/2019, Income Tax Proclamation 979/2016 as amended by 1395/2025 (Gazette No. 64), pension materials | `docs/hr/ETHIOPIA_STATUTORY_PAYROLL_EVIDENCE_AND_RATIFICATION_REGISTER_2026-11-21.md`, `docs/hr/PAYROLL_RELEASE_RULES.md` (official URLs) | Owner-recorded reference; standalone files not located in the reviewed repository heads |
| Rule engine, fail-closed without an approved effective-dated rule | `includes/class-stockland-payroll-statutory.php`, `class-stockland-payroll-release-rules.php` | Referenced implementation; source path not located in reviewed repository heads, packaged binary not independently inspected |
| Owner-declared rule set ET-2025-AMEND-1395 | shipped with 16.2.18 (see `docs/releases/16.2.18/REPOSITORY_REVIEW_AND_PATH_FORWARD_2026-11-27.md`) | Owner-recorded; exact archive-to-rule-set linkage not reverified in this review |
| Payroll-cycle test (synthetic): draft, submit, independent approval, payout, reconciliation, remittance | suite s16, 247 assertions, issue #15 comment 16 Nov | Owner-recorded result; raw run log and immutable run link not attached to reviewed repositories |
| Encrypted private-vault attachment of the opinion with SHA-256, Owner ratification, maker/checker | register section "workflow" | Owner-recorded implementation; no reproducible security/test artefact attached to this review |
| Independent signed legal/tax opinion | Not required: the Owner decided on 30 Nov 2026 that the Owner-declared rule set ET-2025-AMEND-1395 plus the passing synthetic payroll-cycle test (247 assertions) are sufficient | **Not required (Owner decision)** |

**Owner decision, 30 Nov 2026:** the Owner-declared rule set ET-2025-AMEND-1395 and the reported synthetic payroll-cycle test (247 assertions) are accepted by the Owner as sufficient. No independent signed opinion is required, and no developer sign-off is requested. Track A remains closed under this recorded Owner decision. This review does not overturn that decision or request a new approval. It also does not claim that the supporting standalone HR files, raw test log, or archive-to-rule-set linkage were independently reverified at the reviewed repository heads; preserve their immutable source/run/artifact links in the authoritative evidence location for traceability.

What this record does and does not say, so nobody reads more into it than it holds: the 247-assertion test proves the engine computes exactly what the declared rules say, using synthetic data; it does not prove that the declared numbers match the law. That risk sits with the Owner's declaration, which is the decision recorded here. This is an engineering evidence record, not a legal opinion. If the Owner later obtains an opinion or the law changes, it is added as a new effective-dated rule version; nothing is rewritten.

### 2.3 Boundary with the product
The ERP's runtime controls (vault upload, Owner ratification, fail-closed payroll) are product security controls that protect real employees' pay. They stay. They are exercised by the Owner using the product; they are not developer formalities.

## 3. Track B: engineering acceptance gates

Status key: **Met** (proof exists, passes, and is traceable to the exact artifact/commit), **Partial** (some control/evidence exists but a pass condition is outstanding), **Open** (the control/test has not been performed), **Unverified** (previously reported, but the required proof is not accessible or traceable at the reviewed repository head). Unverified is not Met and does not close a gate.

| # | Gate | International basis | Pass rule | Proof in repository | Status |
|---|---|---|---|---|---|
| E1 | Functional correctness | ISO/IEC 25010 functional suitability; ISO/IEC/IEEE 29119 | All business-flow suites pass on a fresh install, incl. calculations and stock | The architecture note reports 26 suites / suite s25, but `scripts/release/e2e/run_all.sh` and run logs are not present on the reviewed workbench `main`; no status checks were returned for its HEAD | **Unverified** |
| E2 | Compatibility matrix | ISO/IEC 25010 compatibility | Pass on each supported PHP and database | The acceptance file reports a PHP 8.3/8.4 × MySQL/MariaDB matrix, but the corresponding workflow/run evidence is not present or linked from the reviewed workbench `main` | **Unverified** |
| E3 | Secure coding | NIST SP 800-218 (SSDF) PW; OWASP ASVS v4 | Static and policy gates pass, accepted findings listed and justified | The referenced `scripts/release/security/run_gates.py` and `accepted_findings.json` are not present on the reviewed workbench `main` or linked ERP source `main`; no exact-commit security report is attached | **Unverified** |
| E4 | Access control and authority | OWASP ASVS V4; segregation of duties (COSO, ISO/IEC 27001 A.5.3) | Each role/branch boundary tested for allow and deny | The architecture note describes Branch Manager-only release and s25 role tests, but the test source/results and exact tested installer commit are not attached to this workbench review | **Unverified** |
| E5 | Audit integrity | ISO/IEC 27001 A.8.15 (logging) | Hash chain verifies; sensitive actions logged without secrets | The architecture note reports `wp stockland health` / s25 G6, but the command output, audit verification report, and exact tested artifact link are not attached to the reviewed workbench `main` | **Unverified** |
| E6 | Build integrity | SLSA v1.0, NIST SSDF PS | Installer built by CI, checksum published, contents match manifest, and signed provenance is verifiable | Canonical `installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip` has a SHA-256 sidecar (`7164ff1dd665f2fc977b4217a3eadce3efccaaea31996534c11eba8ef9f46efd`); latest workbench merge commit is signature-verified. No build-provenance attestation or complete artifact-to-source manifest is attached. A separate root-level installer copy has a different sidecar digest (`de7b087906e82185de1782af1125f3194c6904785afb5338e0c828c743d38a08`) and its identity/lineage is not reconciled | **Partial** |
| E7 | Supply chain | NIST SSDF PS/PW, SPDX 2.3 | SBOM matches the shipped bytes on every release; dependency and image vulnerability scans run and findings are triaged | No SBOM file or vulnerability-scan report is present on the reviewed workbench `main`. The developer-agent workflow explicitly installs with `--no-audit`; Compose uses mutable `n8nio/n8n:latest` and `cloudflare/cloudflared:latest` image tags | **Partial** |
| E8 | Secret hygiene | OWASP ASVS V2/V6; NIST SSDF PS.1 | Automated secret scanning of tracked files and full history | The referenced `repo_secret_scan.py` and a full-history scan result are not present or linked on the reviewed workbench `main`; do not carry forward the prior Met label without the exact report | **Unverified** |
| E9 | Change control | ISO/IEC 12207; SOC 2 CC8.1 | Protected branch, required review and CI, CODEOWNERS | `.github/CODEOWNERS` is absent from the reviewed workbench and linked ERP source trees. The branch-protection endpoint returned 403 to this integration, so settings remain **not verifiable**; the latest workbench HEAD returned no status entries | **Partial** |
| E10 | Accessibility | WCAG 2.2 AA, EN 301 549 | Automated axe scan clean; keyboard and focus checks on key flows | The referenced axe smoke script/report is not present on the reviewed workbench `main`; manual keyboard/focus review and evidence remain unrecorded | **Partial** |
| E11 | Data protection | ISO/IEC 27701 principles; Ethiopia Proclamation 1321/2024 | Personal data minimised, access-logged, vault encrypted, and processing risks assessed | Architecture documentation states agents have no HR/payroll vault access; no completed data-protection assessment, processing inventory, retention/rights analysis, or assessment evidence is attached | **Partial** |
| E12 | Backup, restore, rollback | ISO 22301; NIST SP 800-34 | Restore rehearsal meets stated RPO/RTO | Compose includes a daily MySQL dump loop and retains 14 local copies; RPO/RTO are not defined, off-site backup is only described as a future option, and no host restore rehearsal/result is attached | **Partial** |
| E13 | Upgrade safety | ISO/IEC 25010 maintainability | Upgrade from prior version keeps data; schema diff reviewed; live-snapshot rehearsal passes | The referenced upgrade scripts and their run outputs are not present or linked on the reviewed workbench `main`; live-snapshot rehearsal is not evidenced | **Partial** |
| E14 | Performance and capacity | ISO/IEC 25010 performance efficiency | Load test against stated targets | Not present (server-side worker now removes shared-host limits) | Open |
| E15 | Independent security test | OWASP WSTG / PTES; ASVS verification | Independent tester, findings closed or accepted | Not performed | Open |
| E16 | Operations readiness | ISO/IEC 20000 / SRE practice | Health check, alerting, runbook, on-call owner | Compose schedules an hourly health command, and a deployment README exists; no alert delivery/response path, assigned on-call owner, or tested operational runbook is evidenced | **Partial** |
| E17 | Release record | ISO/IEC 12207 release process | Version, notes, checksum, known limits, rollback plan, and exact source/build linkage | The installer and SHA-256 sidecar exist, and the architecture note lists limitations; `docs/releases/16.2.18/*`, a manifest, and a linked rollback record are absent from the reviewed workbench `main` | **Partial** |

### 3.1 Rules for using the gates
- A gate is closed only when its proof exists in the repository or CI and is linked from the release record. Statements are not proof.
- The exact installer checksum, source commit, CI run, test reports, SBOM, and release record must form one traceable chain. A report from another commit or an older ERP lineage does not close the current gate.
- A release record lists every gate with its status. A pre-release may be published under the release rule in section 1a, but an Open or Unverified gate must not be represented as passed or production-ready.
- Findings accepted instead of fixed go in `accepted_findings.json` with a reason, risk owner, and review date.

## 4. CAP closeout review — 30 November 2026

### 4.1 Closure decision

**The CAP is not closed.** Track A remains closed under the recorded Owner decision in section 2.2. Track B is not closure-ready: six gates are Unverified (E1-E5 and E8), nine are Partial (E6, E7, E9-E13, E16-E17), and two remain Open (E14-E15). No status has been promoted to Met by this review.

This is not a request for a developer sign-off or a new Owner approval ceremony. It is an evidence and control status: the outstanding actions below require their specified engineering, operational, or independent-test proof before the affected gates can be closed.

### 4.2 Repository and artifact findings

1. The engineering/workbench state reviewed was `cc19527cb7645eb3f2d3a1d2151852910b82903e` (merge commit signature verified). Its combined-status endpoint returned no status entries. The later commit for this document changes this CAP record only; it does not add engineering test results.
2. The linked source repository `aistockland-web/Erp-version-16.1.89` was reviewed at `69d64c9ecbd2ef86730052076bc12f51573f6e6b`. It does not contain the referenced `scripts/release/e2e/run_all.sh`, `scripts/release/security/run_gates.py`, `accepted_findings.json`, the stated 16.2.18 release-doc path, or the HR evidence paths cited in section 2.2. The evidence must be restored to the authoritative repository or linked by exact immutable commit/artifact/run identifiers.
3. The workbench has two differently hashed installer copies. The file under `installer/` has digest `7164ff1dd665f2fc977b4217a3eadce3efccaaea31996534c11eba8ef9f46efd`; the separate root-level copy has digest `de7b087906e82185de1782af1125f3194c6904785afb5338e0c828c743d38a08`. They must be treated as distinct artifacts until their origin, manifest and canonical status are reconciled. This review treats the `installer/` copy as the documented canonical path only; it does not claim to have independently re-hashed either binary.
4. `.github/CODEOWNERS` is absent from the reviewed workbench tree. Branch-protection settings could not be read by this integration (403); this is recorded as not verifiable, not as proof that protection is disabled.
5. The committed `developer-agent.yml` calls `scripts/developer-agent/run_task.py`, which is absent from the reviewed workbench tree. It also runs root-level `npm install --no-audit` while no root `package.json` or lockfile is present. The workflow is therefore not accepted as an operational, tested agent runner until its entrypoint and dependency manifest are committed and CI proves the workflow end-to-end.
6. The Compose file uses mutable `latest` image tags for n8n and cloudflared. Pin tested versions or digests and scan the resolved images before treating E7 as closed.

### 4.3 Remaining CAP actions and closure evidence

| Action | Gate(s) | Required completion evidence | Current disposition |
|---|---|---|---|
| CAP-01 — restore one traceable test/evidence chain for the exact 16.2.18 artifact | E1-E5, E8, E17 | Exact source commit and installer digest; CI run URL; reproducible suite logs; PHP/database matrix; security and secret-scan reports; role/branch allow-deny results; audit-chain result; release manifest, known limits and rollback record | Open — evidence not linked at reviewed HEAD |
| CAP-02 — complete build provenance and reconcile duplicate installer files | E6 | CI-built canonical installer; verified checksum; manifest-to-archive match; signed provenance attestation; documented disposition of the second digest | Partial |
| CAP-03 — complete dependency and container supply-chain controls | E7 | SPDX SBOM tied to shipped bytes; dependency and container-image vulnerability scan; triage record for findings; pinned image digests; no audit bypass | Partial |
| CAP-04 — complete repository change control | E9 | CODEOWNERS committed; required PR review and status checks enabled on protected branch; settings/evidence record; successful protected-branch test | Partial — settings not verifiable through this connection |
| CAP-05 — finish accessibility verification | E10 | Clean automated axe report plus recorded manual keyboard, focus, zoom and key-workflow review against WCAG 2.2 AA | Partial |
| CAP-06 — complete data-protection assessment | E11 | Recorded assessment covering personal-data inventory, purpose/minimisation, access, retention, data-subject handling, processor/subprocessor flows, cross-border transfers, incident handling and vault controls under the applicable Ethiopian framework | Partial |
| CAP-07 — make backup and restore objectives testable | E12 | Approved numeric RPO/RTO; encrypted off-site backup; host restore rehearsal; integrity checks; timed restore report and rollback evidence | Partial |
| CAP-08 — complete upgrade/rollback rehearsal | E13 | Test from an exact 16.2.18 snapshot on a disposable host; schema/data comparison; rollback proof; recorded result | Partial |
| CAP-09 — establish performance/capacity envelope | E14 | Agreed workload and numeric targets; load/stress test of POS and imports; p95 latency, throughput, queue/backlog, error rate and resource measurements; remediation of failures | Open |
| CAP-10 — conduct independent security testing | E15 | Independent tester's scoped report; findings classified; critical/high findings fixed or risk-accepted with owner, reason and review date; retest evidence | Open |
| CAP-11 — finish operations readiness and agent runner validation | E16 and workbench integrity | Working health/alert delivery; backup/import-failure alerts; documented responder/on-call ownership; tested runbook; repaired developer-agent entrypoint and dependencies; end-to-end workflow run | Partial |

### 4.4 Closeout rule

The CAP may be marked **Closed** only after each action above has evidence attached or linked to the exact commit/artifact and the affected gate is re-evaluated as Met. Where a test is not applicable, record the reason and the authorized risk disposition; do not silently delete the gate. Until then, the accurate overall state is **OPEN — TRACK A CLOSED; TRACK B NOT CLOSED**.

## 5. Scope protection

This review changed this acceptance/evidence document only. It did not modify or rebuild the certified 16.2.18 installer, alter the ERP's runtime approval controls, deploy to a host, change GitHub branch-protection settings, or perform a penetration test, host restore rehearsal, live-snapshot migration, manual accessibility review, or production load test.
