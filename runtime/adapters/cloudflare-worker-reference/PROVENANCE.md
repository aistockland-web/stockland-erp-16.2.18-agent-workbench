# Source provenance — Cloudflare Worker reference adapter

| Destination | Original source path | Originating PR/head | Original blob SHA-1 |
|---|---|---|---|
| .gitignore | infra/stockland-intelligent-layer/.gitignore | #164 / 0b9303493db1e83b112de88cbfd9fc408515c99d | 7932f45503ba48eb0cd5a5dbc1df304785413c5a |
| contracts/document-intake.v1.json | infra/stockland-intelligent-layer/contracts/document-intake.v1.json | #164 / 0b9303493db1e83b112de88cbfd9fc408515c99d | 1db88072652438ac35349be8bb5535ba9c617c63 |
| contracts/inventory-summary-read.v1.json | infra/stockland-intelligent-layer/contracts/inventory-summary-read.v1.json | #164 / 0b9303493db1e83b112de88cbfd9fc408515c99d | e45d3d511e7581ec6c4e4c05176fabf8cfd40a73 |
| migrations/0001_agent_execution.sql | infra/stockland-intelligent-layer/migrations/0001_agent_execution.sql | #164 / 0b9303493db1e83b112de88cbfd9fc408515c99d | 2f6eb857c2ee7e84e5c2a5d97350aa29db1b0ace |
| migrations/0002_agent_execution_retention.sql | infra/stockland-intelligent-layer/migrations/0002_agent_execution_retention.sql | #164 / 0b9303493db1e83b112de88cbfd9fc408515c99d | b973e8878355f508ce7be074cb29164a36646f98 |
| migrations/0003_inventory_summary_read.sql | infra/stockland-intelligent-layer/migrations/0003_inventory_summary_read.sql | #164 / 0b9303493db1e83b112de88cbfd9fc408515c99d | f7f7c231c2ed91ee40b5eb7425772f5eda06108a |
| package-lock.json | infra/stockland-intelligent-layer/package-lock.json | #164 / 0b9303493db1e83b112de88cbfd9fc408515c99d | 5f1d91d052e455703b2f07970868573076d2fa9e |
| package.json | infra/stockland-intelligent-layer/package.json | #164 / 0b9303493db1e83b112de88cbfd9fc408515c99d | f142457acdfc8dc7d75244fc93e20700cb4f8c62 |
| src/index.js | infra/stockland-intelligent-layer/src/index.js | #164 / 0b9303493db1e83b112de88cbfd9fc408515c99d | 60fc44fc72af2020b5f946e2050ac0885ccd9f4b |
| src/retention.js | infra/stockland-intelligent-layer/src/retention.js | #164 / 0b9303493db1e83b112de88cbfd9fc408515c99d | 095e172392c1928783ecc95960783d75e3246d95 |
| src/security.js | infra/stockland-intelligent-layer/src/security.js | #164 / 0b9303493db1e83b112de88cbfd9fc408515c99d | 66dce36a1c9cd0b6125a0f7e1ab1c945d7b88ef3 |
| src/workflow.js | infra/stockland-intelligent-layer/src/workflow.js | #164 / 0b9303493db1e83b112de88cbfd9fc408515c99d | add1c98401401947dc311c23cc6c36573b54bc73 |
| test/retention.test.js | infra/stockland-intelligent-layer/test/retention.test.js | #164 / 0b9303493db1e83b112de88cbfd9fc408515c99d | 8b88961444189573e25578371e22dd6c7177ca3a |
| test/security.test.js | infra/stockland-intelligent-layer/test/security.test.js | #164 / 0b9303493db1e83b112de88cbfd9fc408515c99d | 0cb26972117d6d80a616954235b071791ea39c7c |
| wrangler.reference.jsonc | infra/stockland-intelligent-layer/wrangler.jsonc | #164 / 0b9303493db1e83b112de88cbfd9fc408515c99d | e11196eff9112f67e8fd2a2aaadee422e8f498ea |

The original blob SHA-1 is Git object provenance, not a SHA-256 artifact checksum. Byte-for-byte copied source files retain their original blob IDs. This table does not assert that the source PR is merged, that the adapter is deployable, or that the source test suite has been rerun in the workbench.

The four `.codex/agents/*.toml` files in this workbench are adapted workbench-specific profiles, not byte-for-byte copies. They contain the same four engineering roles but apply the current workbench isolation, provider-neutrality, synthetic-only test and no-deployment rules.
