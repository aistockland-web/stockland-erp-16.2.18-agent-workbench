# Acceptance policy: evidence-based legal/payroll acceptance and international-standard engineering gates

Effective 30 November 2026, on the Owner's instruction. Applies to Stockland ERP 16.2.18 and later.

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

### 2.2 Evidence found in the repository today (verified, not assumed)
| Item | Where | Status |
|---|---|---|
| Official sources: Labour Proclamation 1156/2019, Income Tax Proclamation 979/2016 as amended by 1395/2025 (Gazette No. 64), pension materials | `docs/hr/ETHIOPIA_STATUTORY_PAYROLL_EVIDENCE_AND_RATIFICATION_REGISTER_2026-11-21.md`, `docs/hr/PAYROLL_RELEASE_RULES.md` (official URLs) | Present |
| Rule engine, fail-closed without an approved effective-dated rule | `includes/class-stockland-payroll-statutory.php`, `class-stockland-payroll-release-rules.php` | Present |
| Owner-declared rule set ET-2025-AMEND-1395 | shipped with 16.2.18 (see `docs/releases/16.2.18/REPOSITORY_REVIEW_AND_PATH_FORWARD_2026-11-27.md`) | Present |
| Payroll-cycle test (synthetic): draft, submit, independent approval, payout, reconciliation, remittance | suite s16, 247 assertions, issue #15 comment 16 Nov | Passing |
| Encrypted private-vault attachment of the opinion with SHA-256, Owner ratification, maker/checker | register section "workflow" | Implemented |
| Independent signed legal/tax opinion | Not required: the Owner decided on 30 Nov 2026 that the Owner-declared rule set ET-2025-AMEND-1395 plus the passing synthetic payroll-cycle test (247 assertions) are sufficient | **Not required (Owner decision)** |

**Owner decision, 30 Nov 2026:** the Owner-declared rule set ET-2025-AMEND-1395 and the passing synthetic payroll-cycle test (247 assertions) are accepted as sufficient. No independent signed opinion is required, and no developer sign-off is requested. Track A is therefore closed on the evidence in the table above.

What this record does and does not say, so nobody reads more into it than it holds: the 247-assertion test proves the engine computes exactly what the declared rules say, using synthetic data; it does not prove that the declared numbers match the law. That risk sits with the Owner's declaration, which is the decision recorded here. This is an engineering evidence record, not a legal opinion. If the Owner later obtains an opinion or the law changes, it is added as a new effective-dated rule version; nothing is rewritten.

### 2.3 Boundary with the product
The ERP's runtime controls (vault upload, Owner ratification, fail-closed payroll) are product security controls that protect real employees' pay. They stay. They are exercised by the Owner using the product; they are not developer formalities.

## 3. Track B: engineering acceptance gates

Status key: **Met** (proof exists and passes), **Partial**, **Open** (no proof yet).

| # | Gate | International basis | Pass rule | Proof in repository | Status |
|---|---|---|---|---|---|
| E1 | Functional correctness | ISO/IEC 25010 functional suitability; ISO/IEC/IEEE 29119 | All business-flow suites pass on a fresh install, incl. calculations and stock | `scripts/release/e2e/run_all.sh`: 26 suites, 772 checks, 0 failures (30 Nov 2026) | Met |
| E2 | Compatibility matrix | ISO/IEC 25010 compatibility | Pass on each supported PHP and database | CI: MySQL 8 and MariaDB (10.11, 11.4) on PHP 8.3 and 8.4 | Met |
| E3 | Secure coding | NIST SP 800-218 (SSDF) PW; OWASP ASVS v4 | Static and policy gates pass, accepted findings listed and justified | `scripts/release/security/run_gates.py`, `accepted_findings.json`, WPCS escaping gate | Met |
| E4 | Access control and authority | OWASP ASVS V4; segregation of duties (COSO, ISO/IEC 27001 A.5.3) | Each role/branch boundary tested for allow and deny | s1 to s25 role tests, e.g. s25 D7-D8, F6, G2 | Met |
| E5 | Audit integrity | ISO/IEC 27001 A.8.15 (logging) | Hash chain verifies; sensitive actions logged without secrets | `Stockland_Audit::verify_chain`, `wp stockland health`, s25 F4, G6 | Met |
| E6 | Build integrity | SLSA v1.0, NIST SSDF PS | Installer built by CI, checksum published, contents match manifest | `build_master_installer.py`, `verify_master_installer.sh`, SHA-256 beside every zip | Partial (no signed provenance attestation) |
| E7 | Supply chain | NIST SSDF PS/PW, SPDX 2.3 | SBOM matches the shipped bytes on every release; dependency vulnerability scan | `scripts/release/generate_sbom.py` writes SBOM.spdx.json with SHA-256 of every shipped file; CI job `supply-chain-gates.yml` fails the PR if it is stale. Declared third-party entries are not scanner-verified; no package manager dependencies are vendored | Partial (no vulnerability scanner) |
| E8 | Secret hygiene | OWASP ASVS V2/V6; NIST SSDF PS.1 | Automated secret scanning of tracked files and full history | `scripts/release/security/repo_secret_scan.py` (8 patterns, HEAD + history), run in CI with full history; plugin-only scan remains in `run_gates.py` | Met |
| E9 | Change control | ISO/IEC 12207; SOC 2 CC8.1 | Protected branch, required review and CI, CODEOWNERS | CI checks run on every PR; `.github/CODEOWNERS` added 30 Nov 2026; branch-protection settings are not visible to this session and need the Owner to record them | Partial |
| E10 | Accessibility | WCAG 2.2 AA, EN 301 549 | Automated axe scan clean; keyboard and focus checks on key flows | `scripts/release/ui/ui_smoke.js` (axe); full manual review not recorded | Partial |
| E11 | Data protection | ISO/IEC 27701 principles; Ethiopia Proclamation 1321/2024 | Personal data minimised, access-logged, vault encrypted | Vault encryption and logging implemented; formal data-protection assessment not recorded | Partial |
| E12 | Backup, restore, rollback | ISO 22301; NIST SP 800-34 | Restore rehearsal meets stated RPO/RTO | `backup_restore_check.sh` logical drill on a disposable site; no RPO/RTO set, no host rehearsal | Partial |
| E13 | Upgrade safety | ISO/IEC 25010 maintainability | Upgrade from prior version keeps data; schema diff reviewed | `upgrade_e2e.sh`, `upgrade_assert.php`, `compare_snapshots.py` | Met (disposable snapshot); live-snapshot rehearsal Open |
| E14 | Performance and capacity | ISO/IEC 25010 performance efficiency | Load test against stated targets | Not present (server-side worker now removes shared-host limits) | Open |
| E15 | Independent security test | OWASP WSTG / PTES; ASVS verification | Independent tester, findings closed or accepted | Not performed | Open |
| E16 | Operations readiness | ISO/IEC 20000 / SRE practice | Health check, alerting, runbook, on-call owner | `wp stockland health`, `GO_LIVE_RUNBOOK.md`; alerting not set up | Partial |
| E17 | Release record | ISO/IEC 12207 release process | Version, notes, checksum, known limits, rollback plan | `docs/releases/16.2.18/*`, `CHANGELOG.md` | Met |

### 3.1 Rules for using the gates
- A gate is closed only when its proof exists in the repository or CI and is linked from the release record. Statements are not proof.
- Each release record lists every gate with its status. A release with an **Open** gate ships as a labelled pre-release, never as "production ready"; it is published without waiting for any further acceptance step.
- Findings accepted instead of fixed go in `accepted_findings.json` with a reason and a review date.

## 4. Next actions (engineering, in priority order)
0. Track A (legal/payroll) has no open action under the Owner decision in 2.2.
1. E7: add a dependency vulnerability scan (SBOM now exists; E8 secret scan is done).
2. E6: add build-provenance attestation to the installer workflow.
3. E9: add `CODEOWNERS`; record branch-protection settings (required reviews and checks).
4. E12 and E13: set RPO/RTO; run a host restore rehearsal and a live-snapshot upgrade rehearsal.
5. E14: load test the import and POS flows on the server-side stack.
6. E15: commission the independent security test.
7. E10 and E11: record the manual accessibility review and a data-protection assessment.
