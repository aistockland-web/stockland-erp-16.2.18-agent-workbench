# PR reconciliation and integrated release evidence ledger — 1 December 2026

## Governing product decision

Stockland ERP 16.2.18 is the store's operating system. Its WordPress/PHP and MySQL/MariaDB application, domain modules, permissions, location scope, transactions, approval rules, stock records, financial ledgers and audit trail remain authoritative.

The technology model is centred on the apparel store's workflows: Product Master, Retail/Daily POS, Central Warehouse/WMS, branch inventory, Receiving/New Arrivals, Wholesale, Procurement, Finance, HR/Payroll and Central Management. The model-provider adapter supports in-ERP operational agents; it does not replace business rules or data. A provider-neutral remote worker plane is optional and is not a required dependency for the shared-host ERP.

The 16.2.18 certified source installer remains immutable. The integrated upgrade is an additive overlay. No production installation, model-provider activation or real-device acceptance is implied by a successful build.

## ERP repository: `aistockland-web/Erp-version-16.1.89`

| PR | Recorded outcome |
|---|---|
| #162 | Merged: free-form SKU, wholesale stock/COGS, POS Bluetooth/Wi-Fi/API channels, user/password fixes and s24/s25 work |
| #167 | Merged |
| #168 | Merged: acceptance policy and E7/E8 gates |
| #169 | Merged: SBOM and installer refresh; immutable installer SHA-256 `75ef94deb68e29637d34af9b50a02f83658980294475f6021618cd908077e9da` |
| #165 | Closed as superseded |
| #164 | Closed/relocated; its Cloudflare Worker/D1 slice is reference intake, while shared-host-native PHP automation was handled in the Workbench |
| #153 | Closed; refreshed_detail with s21/s22 recorded in delivery |
| #152 | Closed as superseded |
| #150 | Draft optional read-only GitBook add-on; not included in the installer |
| #149, #145 | Historical items; no new merge is asserted here |

## Workbench PR reconciliation

| PR | Current disposition | Scope / boundary |
|---|---|---|
| #1 | Merged | Oracle reference kit and policy material only; not a required ERP runtime |
| #2 | Superseded | Earlier conflicting approach; replaced by the integrated upgrade line |
| #3 | **Open / Draft — not merged** | Optional provider-neutral external execution-plane worker kernel. It has no direct database access. Durable ERP task/outbox APIs, a production adapter, supervised deployment and full ERP end-to-end evidence remain outstanding. It is not the store's core operating model. |
| #4 | Integrated into the upgrade line | Shared-host-native PHP automation and integrated installer base/build work. Request-driven PHP execution is bounded; it is not a resident cron daemon. |
| #5 | **Merged** | Management Intelligence responsive workspace presentation fix. Scoped UI/CSS and regression coverage only; no business calculations, queries, permissions, routes, approvals or transactions changed. |
| #6 | **Merged** | Typed/versioned capability registry and contract validation for seven existing capabilities. The registry intersects with the PHP allow-list; it does not create new business routes or posting authority. |

PR references:
- [PR #3 — optional external execution plane](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/pull/3)
- [PR #5 — Management Intelligence responsive UI](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/pull/5)
- [PR #6 — typed capability registry](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/pull/6)

## Exact source and merge lineage for the integrated build

| Field | Value |
|---|---|
| Product version | Stockland ERP 16.2.18 |
| Immutable source installer | `installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip` |
| Immutable source installer SHA-256 | `75ef94deb68e29637d34af9b50a02f83658980294475f6021618cd908077e9da` |
| Source ERP delivery commit | `471bfc55a4100b2b3fe330de305c50e3f3941515` |
| Feature commit used by the CI build | `7f1c0ac00167abe1dc9684b1331530371c63394f` |
| Feature commit tree | `52c3e36d6cfaae6583c0a22af0795e72a94c997a` |
| Integrated upgrade branch merge commit | `535238da2e05c986fa51e58f13be71d6bd200258` |
| Branch | `upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30` |
| CI workflow run | [46599006563](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/46599006563) |
| CI run head | `7f1c0ac00167abe1dc9684b1331530371c63394f` |
| Build date | 1 December 2026 |

The merged branch tree matches the exact feature commit tree used for the CI build. This links the built code tree to the merged upgrade branch without claiming that the later documentation-only ledger commit is the build source.

## Integrated output artifact identity — two different ZIP byte streams

The GitHub Actions artifact is a wrapper archive containing the installable ZIP, receipt and related build evidence. The installable inner upgrade ZIP is a separate byte stream and therefore has its own SHA-256.

| Identity | GitHub Actions artifact wrapper | Installable inner upgrade ZIP |
|---|---|---|
| Name | `STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE` | `STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip` |
| Artifact ID | **`15462887981`** | contained inside artifact ID `15462887981`; no separate GitHub artifact ID |
| SHA-256 | **`59b0c4c4da1ec641190ebf1a08ebfec7799ae5f1f9908f4ed764f58f873d8b3d`** (GitHub digest: `sha256:59b0c4c4da1ec641190ebf1a08ebfec7799ae5f1f9908f4ed764f58f873d8b3d`) | **`c7a43c39be6bebe00490179238ab5784c1d33189542a80715d3b301ba1565408`** |
| Size | 2,404,632 bytes | 2,418,448 bytes |
| Verification | Artifact ID and digest returned by GitHub Actions run 46599006563 | ZIP CRC and embedded build receipt/hash independently checked; sidecar checksum verified |

The artifact wrapper digest and the installable ZIP digest must never be substituted for one another. A reference to “the integrated output artifact” must include the GitHub artifact ID and wrapper digest above, and the installable file's own SHA-256 when naming the deployable ZIP.

## CI and archive verification

**Run:** [GitHub Actions 46599006563](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/46599006563)  
**Exact build source:** `7f1c0ac00167abe1dc9684b1331530371c63394f`

Observed result:
- PHP 8.3 job: **SUCCESS**.
- PHP 8.4 job: **SUCCESS**.
- Root dependency audit and camera/barcode/QR asset bundling: **PASS**.
- Immutable base installer checksum verification: **PASS**.
- Source/security and capability contract tests: **PASS**.
- Integrated upgrade build: **PASS**.
- PHP lint over the built plugin: **PASS**.
- Disposable upgrade against MariaDB 10.11: **PASS**.
- Disposable upgrade against MySQL 8.0: **PASS**.
- Integrated ZIP inventory/CRC verification: **PASS**.
- Canonical artifact upload: one PHP matrix job uploaded the artifact; the other skipped duplicate upload as intended.

The packaged upgrade was independently checked for 150 files, the capability registry and schema, CSS assets, Management Intelligence UI patch, upgrade readme, seven capability entries and an embedded receipt matching the inner ZIP hash.

### Embedded build receipt

The package receipt states:
- `status`: `BUILD_CREATED_NOT_RELEASE_ACCEPTED`
- `production_install_or_deployment`: `NOT RUN`
- `live model provider activation`: not evidenced by this build
- `required agent components`: `PASS` as a packaging/source-contract result, not proof of complete operational-agent functionality
- `capability_registry`: `PASS` as a registry/contract result
- `management_intelligence_ui`: `PASS` as a presentation/regression result
- `server_automation`: `PHP_REQUEST_DRIVEN_INTERNAL_ONLY`
- `external_scheduler_dependency`: `false`

## Store-centred technology and operational-agent status

The integrated package provides an ERP-native PHP gateway/provider, a role-filtered specialist panel, the Agent Configuration Room, five current role-filtered A0/A1 operational profiles and seven typed capability contracts. These establish a tested integration foundation; they do not establish live model inference or complete day-to-day operational agent workflows.

The final operational release has three independent acceptance streams. All must have their applicable evidence before the product is described as finally operational:

| Final gate | Required proof | Current status |
|---|---|---|
| R1 — Live model-provider activation | Approved provider configured server-side; successful real request; validated outputs; permission filtering; timeout/rate/cost controls; outage handling; exact activation evidence | **NOT ACCEPTED** |
| R2 — Complete operational-agent functionality | End-to-end agent workflows on real ERP services; role/location allow/deny tests; audit/retry/human hand-off; Daily POS approval boundary preserved; Product Master and Receiving remain separate | **PARTIAL / NOT ACCEPTED** |
| R3 — Successful real-device acceptance | Actual model/firmware/OS/browser/branch matrix; real scanning/camera/printing and any approved POS peripherals; recovery/retry/duplicate-input tests | **NOT ACCEPTED** |

Bundled browser/device assets, successful npm bundling or synthetic tests do not substitute for real-device acceptance. A profile or capability schema does not substitute for a working end-to-end operational agent. A model-provider configuration file does not substitute for a successful live provider request.

## Explicit non-claims and boundaries

- The 16.2.18 certified installer was not modified; the upgrade is an additive overlay.
- No production installation, production migration or live deployment was performed.
- No live model-provider credential was configured or tested.
- Full operational-agent functionality is not accepted.
- No real-device acceptance was performed by this CI build.
- PR #3's optional remote worker is not merged, deployed or required by the store.
- The ERP remains the only business system of record. Any future worker must use authenticated ERP APIs and must not connect directly to the business database.
- The existing Daily POS release authority and the separation of Product Master, Daily POS and Receiving imports remain mandatory.

## Release evidence rule

A release record must link the exact source installer hash, feature commit/tree, integrated branch commit, CI run, GitHub artifact ID and digest, inner upgrade ZIP SHA-256, manifest/receipt, test matrix, limitations and rollback evidence. R1, R2 and R3 remain separately tracked until proven. Build success alone is not final operational acceptance.
