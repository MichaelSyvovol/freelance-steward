---
status: accepted
date: 2026-12-20
decision-makers: Michael Syvovol
---

# Versioning scheme

## Context and Problem Statement

freelance-steward is a Claude Code plugin (skills, a hook and Python scripts) installed from a marketplace. The runtime lives in `plugin/`; the root `.claude-plugin/marketplace.json` points at it with `"source": "./plugin"`. The public surface is its skills (`onboarding`, `platform-setup`, `portfolio`, `radar`, `inbound-watch`, `apply`), the `submit_gate.py` hook, the `gig.py` CLI and the shapes of `config.json` and the radar candidate format. Which scheme identifies and controls its releases?

## Decision Drivers

* Plugin consumers resolve dependencies by release tag and expect SemVer meaning in the version.
* Claude Code plugin rules: SemVer, `version` in `plugin.json` only, tags `{plugin-name}--v{version}`.
* Releases only through an owner-merged release PR.
* The same scheme as the owner's other plugins (release-steward, pm-steward, Career Hunter).

## Considered Options

* SemVer with `{name}--v{version}` tags, release-please
* CalVer (`YYYY.MM.PATCH`)
* No versions or tags

## Decision Outcome

Chosen option: "SemVer with `{name}--v{version}` tags, release-please", because it is what plugin dependency resolution expects and what the owner's other plugins use.

| Field | Value |
|---|---|
| Product type | Claude Code plugin |
| Scheme | semver |
| Tag format | {name}--v{version} |
| release-please release-type | simple, `extra-files` = `plugin/.claude-plugin/plugin.json` `$.version` |
| Version source | `plugin/.claude-plugin/plugin.json`, field `version` |
| Breaking-change detector | plugin-surface |
| Start version | 0.1.0 |
| Other versioned surfaces | none |

### Consequences

* Good, because versions, tags and changelog are written by release-please from Conventional Commits, and the vendored audit catches drift.
* Bad, because PR titles must be Conventional Commits; a breaking change to `config.json` or the candidate format needs `!` by hand, since the surface detector does not see script contracts.
* Neutral, because the marketplace entry stays versionless.

### Confirmation

The release-steward audit runs on every PR (`version-audit.yml`) and before release-please on `main`.
