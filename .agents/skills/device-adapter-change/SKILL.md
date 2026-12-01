# Device Adapter Change

For camera, scanner, QR/barcode, printer or RFID:
- Identify exact browser, operating system and hardware support.
- Use HTTPS and explicit browser/device permissions.
- Feature-detect browser APIs and provide keyboard/manual fallback.
- Treat decoded values as untrusted data.
- Resolve identifiers through current Product Master/location/domain routes.
- Validate identifier ownership and scope; QR never bypasses authorization.
- For offline queue test expiry, device revocation, conflict, replay and idempotency.
- Review maintenance, licence, security and bundle size before adding a dependency.
