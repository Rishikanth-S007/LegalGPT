# LegalGPT knowledge base: sources and what still needs your check

Last reviewed in the generator: 21 December 2026.

[V] = I checked it against a source I fetched during this work.
[M] = from my own knowledge, NOT re-checked. Spot-check these against the Act text on
https://www.indiacode.nic.in before you rely on them. Search the section number and read the
penalty clause.

## [V] Verified

| Item | Source |
|---|---|
| IPC to BNS section mapping (302 to 103, 304A to 106, 307 to 109, 323 to 115(2), 325 to 117(2), 326A to 124(1), 326B to 124(2), 354 to 74, 354D to 78, 363 to 137(2), 364 to 140(1), 364A to 140(2), 375 to 63, 376 to 64, 379 to 303(2), 380 to 305, 390 to 309, 392 to 309(4), 406 to 316(2), 420 to 318(4), 441 to 329(1), 498A to 85, 506 to 351, 509 to 79, 279 to 281, 337 to 125(a), 338 to 125(b)) | UP Police IPC to BNS comparative table; Kerala prisons comparison PDF (used for the 316(2) "up to 5 years" term) |
| CrPC to BNSS mapping (41 to 35, 50 to 47, 57 to 58, 154 to 173, 156(3) to 175(3), 167 to 187, 200 to 223, 436 to 478, 437 to 480, 438 to 482, 357A to 396) | Taxmann CrPC to BNSS table |
| BNSS 173: Zero FIR, e-FIR signed within 3 days, preliminary enquiry up to 14 days for offences punishable with 3 to under 7 years, escalation to the SP, application to a Magistrate under 175(3) | BNSS text and explainers (cross-checked against two sources) |
| Four Labour Codes in force from 21 Nov 2025 | https://www.livelaw.in/amp/top-stories/centre-brings-four-labour-codes-into-operation-with-effect-from-november-21-310772 |
| Central Rules under the Labour Codes notified 8 May 2026; several states not yet notified | https://www.businesstoday.in/latest/economy/story/bt-explainer-the-centre-has-notified-the-rules-under-the-four-labour-codes-heres-what-it-means-530658-2026-05-09 |
| Arms Act 2019 amendment: 7 years to life for illegal manufacture and sale; 7 to 14 years for prohibited arms | https://pib.gov.in/PressReleasePage.aspx?PRID=1595625 (Minister's speech) |
| BNS 106(2) (hit and run) is under review and not in force, so the templates do not rely on it | Tribune, July 2025 |
| e-Jagriti unified e-Daakhil, OCMS, NCDRC CMS and CONFONET from 1 Jan 2025 | Consumer Affairs Ministry announcements |
| UGC anti-ragging regulations are of 2009 (not 2015); helpline 1800-180-5522 | UGC / antiragging.in |

## [M] Needs your spot-check (from my knowledge)

- BNS punishment terms: 65, 66, 70, 106(1), 124(1)/(2), 140(1)/(2), 304(2) and 311 (check the term and fine wording), 103(1), 329(3)/(4), 301, 75.
- Arms Act: the exact sub-section split 25(1), 25(1A), 25(1B), 25(9) and 27(3). The 2 to 5 years for ordinary possession, 2 years or Rs 1 lakh for celebratory firing, and life or death under 27(3) are not confirmed.
- NDPS: quantity bands (small, intermediate, commercial) and the section 27 term.
- Motor Vehicles Act: sections 161, 184 and 185 penalty amounts.
- Protection of Women from Domestic Violence Act section numbers; JJ Act section 75; IT Act penalty amounts.
- RBI 3-working-day zero-liability for unauthorised transactions; Insurance Ombudsman Rs 30 lakh limit and 1-year limitation.
- Case law: Imperia Structures v. Anil Patni (2020); Bachpan Bachao Andolan (2013).
- Consumer: District Commission limit Rs 50 lakh, no fee up to Rs 5 lakh, e-commerce rules (48 hours to acknowledge, one month to resolve).
- NCPCR POCSO e-Box; Model Tenancy Act figures.

## Known limits
- Thresholds in `law_engine.py` are starting values. Re-run `scripts/eval_semantic.py` after rebuilding.
- States differ on e-FIR, tenancy rules and Labour Code rules. The templates name the central law only.
- This is general information, not legal advice. Keep the disclaimer in the UI.
