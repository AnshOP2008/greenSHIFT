# Verified product patterns (2026-11-14)

Research is bounded to three additional award projects. Awards are evidence of selection, not proof of real-world impact. No project code, assets, branding, or claimed metrics were copied.

## NASA Space Apps 2024: Eco-Metropolis

**Verified award:** Most Inspirational global winner, Innovisionaries. Primary award source: https://www.nasa.gov/learning-resources/stem-engagement-at-nasa/nasa-international-space-apps-challenge-announces-2024-global-winners/

**Actual source inspected:** https://github.com/RikzahK/Eco-Metropolis-Sustainable-City-Simulation---NASA-Space-App/blob/main/ECOMETROPOLIS_PISICULTURE_FARM_QUEST_1.py

The Python UI asks for a place, then a role-specific choice, then explains each parameter before accepting an answer, and finishes with a comparison and completion action. This is a concrete guided quest, not evidence that every role/level described in its README is implemented. It also contains machine-specific file paths, so it was source-inspected rather than run locally. GitHub repository metadata reports no license.

**Apply now:** a challenge should explain its purpose, state a small achievable action, show progress, and end in an explicit completion receipt. Reuse the interaction idea with original implementation.

## TreeHacks 2024: Carbon Cut

**Verified award:** Cotopaxi Most Innovative Sustainability Hack sponsor award; not the overall TreeHacks winner. Primary submission/award evidence: https://devpost.com/software/carbon-cut-3d5k2g

Submission screenshots describe a dashboard, individual footprint calculator, item checker and sustainable alternatives. The deployed link https://treehacks-ui.onrender.com could not be reached through the research browser, and source links were not recoverable in the current parsed page. These are screenshot/submission observations, not tested live behavior; code license unverified and no reuse permitted on this evidence.

**Apply now:** place a concrete next action alongside feedback. Avoid presenting estimated environmental quantities as verified impact; do not copy its conversion metrics or imply real partnerships/redeemable rewards.

## Hack the Nest 2025: EcoQuest

**Verified award:** Beginner Track winner. Primary submission/award evidence: https://devpost.com/software/ecoquest-k5wxcu

**Actual source inspected:**
- https://github.com/MythicalFrog/ecoquest/blob/main/src/components/ChallengeList.tsx
- https://github.com/MythicalFrog/ecoquest/blob/main/src/context/AppContext.tsx
- https://github.com/MythicalFrog/ecoquest/blob/main/src/pages/Rewards.tsx

Challenge cards expose an action, location, short description, point value and Complete button, then trigger success feedback. Achievement cards distinguish locked/unlocked state and show progress toward a threshold. These are useful patterns. However, the inspected context invokes undefined setCompletedChallenges, holds separate points balances, does not guard repeated completion, and initializes mock statistics. Several achievements are hardcoded locked. Do not adopt its implementation or emissions estimates. Repository metadata reports no license.

## Original implementation contract for greenSHIFT

1. Use an explicit completion ledger keyed by user + challenge + recurrence period. Insert once; subsequent attempts return already completed and award zero additional XP. Derive total XP and completion counts from this one source.
2. Completion feedback must state what was actually persisted. Disable repeat action in the UI, but enforce uniqueness in the data layer too. Preserve state on reload and test repeated click/reload paths.
3. Derive levels and next-level progress from a documented local progression rule. Keep lifetime XP separate from any future spendable credits. Use original thresholds and labels.
4. Feed posts should distinguish shared intent, completed action, and independently verified evidence. A local/demo completion is self-reported, not certified environmental impact.
5. Show an honest empty state and a small next action. Use actual local activity for community counts; never borrow another project's impact totals or invent active residents.

For an existing SQL backend, maintained SQLite supports UNIQUE constraints with INSERT ... ON CONFLICT DO NOTHING: https://www.sqlite.org/lang_upsert.html . SQLite deliverable code/documentation are public domain: https://www.sqlite.org/copyright.html . This is a credible primitive for idempotency, not a recommendation to replace the project's established persistence stack. The equivalent uniqueness/transaction mechanism should be used in that stack. No additional library is needed for a simple XP rule.
