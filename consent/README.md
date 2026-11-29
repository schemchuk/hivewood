# Consent for cloned voices (ADR 004)

One file per real person whose voice is cloned. Each states who agreed, to which use, and
when. Recordings themselves never go into git: they live in `recordings/` (gitignored).
A hero whose recording or consent is missing is voiced with a stand-in mix of presets and
must not be published (`stand_in: true` in `voices.json`).
