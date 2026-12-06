# VoxComply AI

- Use README.md and docs/BUILD_STATUS.md for public setup and evidence. Preserve any local source deck and implementation handoff.
- Use synthetic records and policies. Keep account credentials outside the repo.
- Bind approvals to the current plan revision and hash. Only the trusted UI can authorize business writes.
- Run `python -m pytest -q` before handoff and keep docs/BUILD_STATUS.md accurate.
- Get authorization before publishing, pushing, or changing cloud billing.
