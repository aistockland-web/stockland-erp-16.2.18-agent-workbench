# PR reconciliation ledger, 1 Dec 2026

Principle (Owner instruction): the ERP stays shared-host capable and independent of any server. The Oracle kit is a reference example only. Heavy cron/trigger/agent work lives in a separate optional plane and never connects the ERP to external sources.

## ERP repo `aistockland-web/Erp-version-16.1.89`
| PR | Outcome |
|---|---|
| #162 | Merged: free-form SKU, wholesale stock/COGS, POS Bluetooth/WiFi/API channels, user and password fixes, s24/s25 |
| #167 | Merged |
| #168 | Merged: acceptance policy, E7/E8 gates |
| #169 | Merged: SBOM and installer refresh, SHA-256 `75ef94deb68e29637d34af9b50a02f83658980294475f6021618cd908077e9da`; delivery HEAD green |
| #165 | Closed, superseded |
| #164 | Closed, relocated to workbench PR #4 (native PHP automation) and PR #3 (optional plane) |
| #153 | Closed, fix already in delivery as refreshed_detail with s21/s22 |
| #152 | Closed, superseded by the rebuilt installer |
| #150 | Kept as Draft: separate optional GitBook read-only add-on, not in the installer |
| #149, #145 | Older; listed for owner triage, not merged here |

## Workbench repo
| PR | Outcome |
|---|---|
| #1 | Merged: Oracle reference kit, notes, policy |
| #4 | This branch: native PHP automation, in-repo base installer, integrated upgrade build verified |
| #3 | Optional provider-neutral external plane; no direct DB access, calls ERP over authenticated APIs |
| #2 | Older, conflicting; superseded by #4 |

## Verification of the integrated upgrade (1 Dec 2026)
Base installer fresh install verified, integrated overlay applied, 26 suites: 772 PASS, 0 FAIL. Upgrade ZIP built by `build-integrated-agent-upgrade.py`; PHP lint clean; static contract tests pass.
