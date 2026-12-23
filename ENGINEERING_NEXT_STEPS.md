# ENGINEERING_NEXT_STEPS.md -- r3 status block (the r2 text follows unchanged)

Order of work after r3: (1) A06, a PDF active-content gate (it adds a required gate: the tests that count required gates must be re-counted); (2) A07 a clean refusal; (3) DG-5.2 read `SPECIALIST_GATES.csv`; (4) D-S2 the pin decision, then apply RT01-SERIOUS-11-v181 or drop it; (5) the e2e suites need a renderer (playwright and Chromium: NOT RUN here); (6) the Java suites need Java and EPUBCheck 5.2.1 (NOT RUN here); (7) the release-database defects (SWP-F03 to F05, S01 to S05) and cross-document consistency (X01 to X03), which have no implementation here.

---
<!-- r2 text, as sealed -->

# ENGINEERING_NEXT_STEPS.md -- SPIDERWEB (CLT10, r2)

The ordered plan with acceptance tests is PRODUCT_PLAN.md (S1-S10); the release conditions are RELEASE_INSTRUCTIONS.md (R1-R11); every open defect is a row of DEFECT_REGISTER.tsv. First five actions for the engineer who finishes this product:
1. On a networked machine run `install/install_windows.ps1` (or `install_linux.sh`) without the offline flag; confirm `check_environment.py` reports every required item present. Record the installed versions next to the pins.
2. Run `python tools/run_suites.py --adversarial` on that interpreter. The two e2e suites need playwright and Chromium; compare their counts with the 4/12 and 4/15 measured here.
3. Repair RT01 SERIOUS-11 in a COPY of the build engine (v1.8.3): `tests/test_rt01_serious11.py` fails 2 of 4 today; all four must pass. Keep v1.8.1 and v1.8.2 byte-identical.
4. Repair the checker's fail-open cases in a COPY (v1.2), keeping v1.1 byte-identical: `tests/adversarial/adv_spiderweb.py` rows A01, A02a, A02b, A03, A06 are DEFEATED today and must become HELD, with the 30 package-verifier tests still 30 of 30.
5. Take the founder's decisions listed in RELEASE_INSTRUCTIONS.md section 3 before spending effort on Java, the release database or packaging.
Do not edit the carried source in place to make a test pass; record a defect, patch a copy.
