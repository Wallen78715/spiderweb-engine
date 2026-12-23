# Spiderweb Engine

A publishing and composition engine with a written requalification protocol, so that a
build can be re-proved rather than re-asserted.

## What is here

| Path | Contents |
|---|---|
| `CHANGE_SETS/` | Each change isolated, named for the defect it addresses |
| `DEFECT_REGISTER.tsv` | Open and closed defects |
| `install/` | `install_linux.sh`, `install_windows.ps1`, `check_environment.py` |
| `provenance/` | Comparison of the packaged build against the live one |
| `not_carried/NOT_CARRIED.tsv` | What was deliberately left out of this release, and why |
| `patches/` | Applied patches |

## Start here

1. `README_START_HERE.md`
2. `INSTALLATION_GUIDE.md`, then `install/check_environment.py`
3. `requirements.txt`
4. `KNOWN_LIMITATIONS.md` and `ERRATA_TO_FIRST_SEAL.md`

## Requalification

`SPIDERWEB_REQUALIFICATION_PROTOCOL.md` in the wider programme defines how a build is
re-proved after a change. `PRODUCT_PLAN.md` and `RELEASE_INSTRUCTIONS.md` describe the
release path. `not_carried/` is worth reading first: it is the honest list of what this
release does not include.

## Status

Source-complete with recorded test results. Not third-party audited or certified.

## Rights

Copyright © 2026. All rights reserved. Published for review; no licence granted.
