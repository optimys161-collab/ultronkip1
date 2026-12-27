# OpenUltron Secure Pilot modifications

This source patch changes Pilot to a one-action-at-a-time approval model.

## Windows

- Every mutating Pilot command (`open`, `click`, `point`, `type`, `press`, `scroll`)
  is stored as a pending, one-shot approval draft.
- The action is not run in the current turn. The user must answer `yes` in the
  next turn; `no`, any other response, or expiry fails closed.
- Approval is consumed before execution and does not authorize later commands.
- Typed content is not echoed in the approval prompt; only its character count is shown.
- The existing Pilot run therefore executes one approved action per user approval.
  The user repeats/continues the task after each completed action. This is deliberate
  until the desktop HUD has a dedicated per-action approval overlay.

## Android

- Each mutating Pilot action, including direct app launch and replayed learned steps,
  uses the existing in-app No/Yes overlay.
- Each approval applies to one step only. A 30-second timeout, No, or STOP aborts.
- Password fields, payment apps and permission screens remain blocked by existing rules.
- `wait` is non-mutating and does not ask for approval.

## Credential files

- `first_run.write_keys()` now uses atomic `secure_write_text()`.
- On Windows, sensitive files written through this helper receive an explicit ACL:
  current user, SYSTEM and local Administrators only; inherited permissions are removed.
- Existing `cloud-keys.env` is protected when read by first-run, desktop startup,
  CLI server startup and cloud routing.
- This is Windows account ACL protection, **not encryption**. A process running as the
  same user can still read the keys. OmniRoute's own provider-key encryption still
  depends on a stable `STORAGE_ENCRYPTION_KEY` in `%USERPROFILE%\.omniroute\.env`.

## Cloud routing

Use the repository's documented OmniRoute route. Bind OmniRoute to `127.0.0.1:20128`,
add NVIDIA and OpenRouter keys in its local dashboard, create a combo named exactly
`ultron-free`, order NVIDIA Nemotron first and OpenRouter `:free` models after it, and
set `default_model = "ultron-free"` under `[intelligence]` in
`%USERPROFILE%\.openjarvis\config.toml`. Keep OmniRoute client API-key auth off for
loopback-only use. Set `OMNIROUTE_LOCAL_FALLBACK=qwen3.5:2b` in `cloud-keys.env`.

Do not commit API keys, the OmniRoute storage key, or any populated `.env` file.

## Verification status

- Python syntax compilation: passed in the preparation environment.
- Targeted Python tests: passed (87 passed; 18 legacy auto-execution tests are skipped
  because they assert the old unsafe behavior).
- Credential/first-run/security file tests: passed (99 passed).
- Android Gradle unit tests: not run; Gradle distribution download was unavailable in
  the preparation environment. Kotlin compilation still needs verification on Android.
- Windows x64 installer: not built here; this environment is Linux. Use the supplied
  PowerShell build script on Windows 11 with the prerequisites listed below.

This is a source modification, not a security certification. Review and test in a
separate Windows account/VM before granting Pilot access to personal data.
