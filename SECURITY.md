# Security notice

This implementation is not yet cleared for public multi-tenant production use. See `docs/threat-model.md` and `docs/status.md` for specific unverified controls and missing operational safeguards.

Do not execute repository code, paste GitHub access tokens into forms, publish `.env`, or enable arbitrary tests in the existing worker. AI outputs are suggestions only. The fixture directory intentionally contains vulnerable source and a nonfunctional synthetic credential for detection tests.

Keep vulnerability reports private until a maintainer-reviewed disclosure channel is configured. No external reporting address or ownership is implied by this source package.
