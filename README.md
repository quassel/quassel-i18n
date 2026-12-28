Quassel IRC Translations (`quassel-i18n`)
=========================================

This repository holds the localization files for [Quassel IRC](https://github.com/quassel/quassel).
Its `master` branch is included as a Git submodule at `po/` in the main
`quassel/quassel` repository.

## Contributing Translations

Translations are managed via [Transifex](https://app.transifex.com/quassel/quassel/).
Please submit translation updates on Transifex rather than editing `.po` files
directly in Git, so they are not overwritten by automated pulls.

See [`README.Translations`](README.Translations) for details on building
selected languages with `LINGUAS` or working with `.po` files locally.

## Automated Synchronization Workflow

Localization syncing runs via GitHub Actions in two stages:

1. **Source strings & Transifex sync (`.github/workflows/sync-translations.yml` in this repo):**
   - Runs daily (and via manual `workflow_dispatch`).
   - Checks out `quassel/quassel` (`master`) alongside `quassel-i18n` (`master`)
     at `quassel/po/`.
   - Runs `./update-pot.sh ../src` using Qt 6 Linguist tools (`lupdate`,
     `lconvert`) and `gettext` to regenerate `quassel.pot`.
   - If `quassel.pot` changed, commits it to `master` and pushes source strings
     to Transifex (`tx push --source`).
   - Runs `./pull-from-transifex.sh --force` to fetch updated `.po` files from
     Transifex, regenerate `LINGUAS`, update `translators.json` via
     `update-translators.py`, and commit any changes to `master`.

2. **Updating the `po/` submodule in `quassel/quassel` (`.github/workflows/update-translations.yml` in `quassel/quassel`):**
   - Runs weekly (and via manual `workflow_dispatch`).
   - Updates the `po` submodule pointer to the latest `quassel-i18n:master`
     commit and opens (or updates) a Pull Request against `quassel/quassel:master`
     so CI verifies the translation build before merging.

## Repository Setup (Maintainers)

- **Default branch:** `master` (the old `tx-sync` full-repo mirror branch is
  obsolete and no longer used).
- **Required secret:** Configure `TX_TOKEN` (a Transifex API v3 token with
  write access to `quassel/quassel`) in GitHub repository secrets for
  `quassel/quassel-i18n`.
- **Transifex CLI configuration:** Stored in `.tx/config` using the API v3
  resource identifier `[o:quassel:p:quassel:r:master]`.
