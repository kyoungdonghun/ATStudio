# WI-20261213-ATS-091 · B2 report capture evidence

## Scope and references

2026-12-13 KST. The MA observed the deployed B2 site in a PC browser and supplied the original JPEGs and viewport observations. The QA assignee reviewed the captures locally and assembled the archive. [REQ009](../user/REQ-20261213-ATS-009.md) · [Handoff](WI-20261213-ATS-091-handoff.md) · [Deployment](WI-20261213-ATS-090-evidence-pack.md) · [Summary](../user/WI-20261213-ATS-091-summary.md)

The handoff supplied Tier 0 core, development, documentation and glossary guidance, Tier 1 security, access and quality policies and Tier 2 B2 trial, UI and implementation references under the project context injection rules. The session combined QA integration with frontend review.

## Reproduction and results

- [x] From the local build/WI-20261213-ATS-091 folder, run PowerShell 7 check.ps1 and then python -I organize.py. The local QA files are disposable. Inputs are raw/ and selection.json. The checker decodes JPEGs, checks boundaries, duplicate digests, selected EXIF properties, dimensions and expected filenames. checked.json records hashes and dimensions. The sheet is a visual aid and is excluded from the ZIP.
- [x] ZIP integrity and exact bytes checked for index.html and all nine images. The HTML index uses relative image paths. The desktop order is 11, 16, 13, 14 and 15. The first four JPEGs measure 1425 × 891 and the fifth measures 1440 × 900. The MA used a 1440 × 900 browser viewport. The mobile sequence 06–09 measures 375 × 812 per file from the 390 × 844 viewport. The dimensions describe different parts of the capture process.
- [x] Reviewed the sheet and selected full-size frames. The visible test nickname and trial conditions are retained. No email address, payment card or order identifier was observed in the selected frames. Full-page capture 12 had a fixed player drawn across the page, so the MA supplied 16 at scroll offset 833 to show the lower home section. The expanded player in 09 overlays the lower detail area as a separate control state. Frame 08 shows the collapsed state.
- [x] Verified exclusive local copies in the operator Documents/ATStudio-Report-20261213 directory. ATM-B2-screens-20261213.zip is 301156 bytes with SHA-256 bc04e9a274b83d4d261ceb849382e05864dd1de5874e9d733f298f270bf8ee9d. ATM-B2-overview-20261213.png has SHA-256 864878ea142b0d84fba43fc8a820d26c623dc89ec9c22b25d8f7c29ab730d1ac.

## MA field observations and open findings

The catalog changed from 210 to 101 tracks with the 쓸쓸 filter. Track 219 advanced from 0 to 6.37 seconds before pause and keyboard seek in the expanded responsive player reached 11.37 seconds. The album page reported zero albums. The MA found no horizontal document scroll on home, list and detail at 360 × 800 or 390 × 844.

The desktop header did not fit at narrower widths. At 1139 CSS px, client width was 1124 and profile and logout right edges reached 1180 and 1267. At 1280, the logout edge reached 1267 over a client width of 1265. At 1366 and 1440, the edges were 1323/1351 and 1397/1425 respectively. Keep this open for responsive correction. No application code or deployment was changed.

## Limits and rollback

Physical phone input, actual audio output, permission to use music externally, and reproduction of a historical build are outside these images. No client transmission occurred. Discard only the local report copies to withdraw the package, keeping the originals and prior evidence intact.
