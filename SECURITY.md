# Security policy

This initial source-only project has no supported signed binary release or
promised response-time SLA. Security, accessibility and real-device coverage
remain incomplete. A keyboard is sensitive software: keep another input method
available, and never enter passwords into diagnostic test activities.

## Report a vulnerability privately

Use GitHub's **Security → Report a vulnerability** on
https://github.com/shofel/2thumbs/security/advisories/new .
If the private reporting option is unavailable, do not post the exploit or
personal data publicly. Open a minimal issue asking the maintainer to enable a
private reporting channel, without the sensitive details.

Send minimal synthetic reproduction steps, affected source tag/commit and an
impact explanation. Do not send signing keys, real passwords, raw typing logs,
backups or device identifiers. Never test on another person's device or input.

## Distribution and trust

No private signing key belongs in this repository. The default build is unsigned,
never installs an app and cannot update an existing differently signed install.
Any future supported APK must identify its exact source tag, checksum and signer,
and document how updates and fallback input work. A successful host test or the
absence of INTERNET permission is not a complete privacy/security audit.
