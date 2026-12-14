# Codespaces clean app folder

The Codespaces bootstrap builds the integrated Stockland ERP 16.2.18 plugin from the immutable installer in this repository, then materializes that exact integrated plugin tree into the workspace root as \`app/\`.

## Source and separation

- Repository: \`aistockland-web/stockland-erp-16.2.18-agent-workbench\`
- Required interactive Codespaces branch: \`main\`
- Base package: \`installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip\`
- Base package SHA-256: \`22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6\`
- Integrated source tree: \`build/integrated-output/stockland-erp-agent/\`
- Generated application folder: \`app/\`
- Provenance marker: \`app/.stockland-generated-app.json\`

The generated \`app/\` contains only the plugin folder produced by the deterministic integrated builder. It does not copy the repository root, another branch, local environment files, database volumes, or user credentials. The marker records the exact workbench commit, immutable source installer hash, integrated archive hash, builder receipt hash and every copied file hash.

## Replacing an existing app folder

Before replacing an existing \`app/\`, the materializer moves the entire previous directory into \`build/verification/app-folder-backups/\`. It then creates a fresh app folder from the newly verified build. Old files are preserved in the backup and are not mixed into the replacement. A symlink or non-directory at \`app/\` is rejected.

The \`app/\` folder is generated and Git-ignored. Canonical engineering changes belong in the repository's integration/builder sources and must be rebuilt; editing generated files alone is not a durable source change.

## Branch rule

Interactive Codespaces bootstrap requires the workbench checkout to be on \`main\`. If an older Codespace is still on the former feature branch, switch the Git branch selector in the browser editor to \`main\`, update the checkout, and rerun the Codespaces bootstrap. GitHub Actions uses a detached test checkout and is explicitly allowed to test the PR merge ref; its provenance records the exact test commit.
