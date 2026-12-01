# Stockland ERP 16.2.18 — Master Installer and additive upgrade note

**Recorded:** 1 December 2026  
**Scope:** Workbench engineering and installer provenance  
**Status:** Engineering note; not a production installation or Owner release acceptance

## Protected Master Installer

The certified Stockland ERP 16.2.18 Master Installer remains the protected, immutable source input. The current Workbench build pins the in-repository installer at:

- Source repository: `aistockland-web/Erp-version-16.1.89`
- Source lineage commit: `471bfc55a4100b2b3fe330de305c50e3f3941515`
- Installer: `installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip`
- SHA-256: `75ef94deb68e29637d34af9b50a02f83658980294475f6021618cd908077e9da`

The additive build verifies that checksum before copying the plugin to a disposable build directory and verifies the source bytes again after the build. It does not rewrite the original ZIP, change its SHA-256, alter the protected production release, or create a new core version number.

## Separate additive changes

The integrated upgrade package can contain independently reviewed additions without changing the protected source installer:

1. **Management Intelligence presentation correction (PR #5):** scoped responsive layout refinements for the Management Intelligence view; ordered 14-module CSS source, compiled CSS and minified CSS parity are verified. Business metrics, reports, route permissions, financial logic, database schema and approvals are unchanged.
2. **Typed capability registry (PR #6):** a versioned schema and contracts for the seven bounded operational capabilities already implemented in the 16.2.18 agent overlay. The gateway intersects the registry with its fixed PHP allow-list and revalidates all requests through existing Stockland authorization and REST/domain services.

The capability registry does not create new garment-role agents by configuration alone. The wider Miret role-specific operations, durable task store/outbox, authenticated external execution APIs, supervised worker recovery, full multimodal document pipeline, per-capability timeout enforcement and live ERP security/concurrency/failure acceptance remain separate work.

## Installation identity and acceptance

The final additive ZIP is a distinct installable plugin upgrade. It retains product identity 16.2.18 and must be installed only over the matching protected baseline, after review of its exact ZIP SHA-256, embedded manifest, SBOM, database/host compatibility evidence, backup/restore readiness and rollback procedure.

A GitHub Actions success or an uploaded artifact proves only the tested source/package result for that exact workflow head. It is not a live production installation, a database migration approval, an Owner business acceptance, or permission to replace the protected Master Installer.
