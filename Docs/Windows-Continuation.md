# Windows continuation

Research cutoff: December 4, 2026. Handoff prepared December 5, 2026.

## Repository

Clone this repository into a new directory, separate from the private evidence project:

```powershell
git clone https://github.com/jstaylor11/OnePlus9-LE2117-Research.git C:\Projects\OnePlus9-LE2117-Research
Set-Location C:\Projects\OnePlus9-LE2117-Research
git status --short
git log -1 --oneline
```

For an existing checkout, inspect git status and preserve local edits before git pull --ff-only.

## Evidence reconciliation

GitHub contains reviewed documentation and the caller-mapping prototype. Private firmware, backups, and logs remain in the separate OnePlus9-Unlock evidence project. Transfer that project separately if needed, verify existing hash manifests, and preserve the Windows project's newest handoff. Do not overwrite newer Windows files with the older synchronized mirror.

The visible Linux mirror contains the October 29 provider checkpoint and November 18 ABL signing records. A later Windows-only handoff may supersede them; compare dates and hashes before continuing.

## Current state

The ten provider entries, 44 direct RWDeviceState wrapper calls, and three reset calls are documented in the provider trace. The three saved ABL signing envelopes validate internally; hardware acceptance remains unresolved.

The active work item is issue #5's field/lifecycle mapping. The preliminary inventory is in ABL-Caller-Mapping-Checkpoint.md. Issues #5, #6, and #7 remain open. No device action was performed during this analysis.

## Resume instruction

Resume LE2117 research from Docs/Windows-Continuation.md and Docs/ABL-Caller-Mapping-Checkpoint.md. Read the latest handoff in C:\Projects\OnePlus9-Unlock, preserve existing files, and reconcile input hashes. Continue read-only offline static analysis of the 44 ABL RWDeviceState callers, staging/cache buffers, and error propagation. Report exact findings and blockers. Do not modify firmware, flash, bypass verified boot, or change device state.
