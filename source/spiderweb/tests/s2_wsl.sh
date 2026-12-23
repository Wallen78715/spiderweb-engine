#!/bin/sh
cd /mnt/c/Users/user/Downloads/_SPIDERWEB_ENGINE_2026-12-10/tests
V18=/mnt/c/Users/user/Downloads/_SPIDERWEB_ENGINE_2026-12-10/L/scratchpad/SWF_005_BULLETPROOF_2026-11-05/out/A4/06_artifact_gate/publish_pipeline_v1.8.py
V181=/mnt/c/Users/user/Downloads/_SPIDERWEB_ENGINE_2026-12-10/engine/publish_pipeline_v1.8.1_failclosed.py
python3 -B s2_run.py BEFORE_wsl312_adapted_v18 adapted $V18 --packages
python3 -B s2_run.py BEFORE_wsl312_prodart_v18 prodart $V18
python3 -B s2_run.py AFTER_REPAIR_wsl312_adapted_v181 adapted $V181 --packages
