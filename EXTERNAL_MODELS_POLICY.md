# External-model-only adversarial decision protocol

**Binding:** DECISION_POLICY.md. This document adds an explicit prohibition: **do not create, train, fit, or publish our own player expected-points or minutes prediction model**. No proprietary xPts weights or invented probability assumptions.

## Distinct research roles
1. **Official-data auditor** independently verifies player ID, club, price, fixtures, minutes, event status and data timestamps from official FPL. Official facts take precedence over stale third-party news.
2. **Model researcher A** collects *existing* freely accessible published xPts forecasts and minutes estimates; records provider, URL, capture time, horizon, player ID, methodology if known. No fabricated projections.
3. **Model researcher B** independently collects a different provider's published forecasts; does not read A's conclusions before reporting.
4. **Fixtures and minutes analyst** reviews fixture congestion, opposition, rotation and recent official appearances; separates factual evidence from judgment.
5. **Transfer scenario analyst** compares roll, one and two transfers, actual bank, selling prices, best XI and chip calendar. Uses only externally published xPts; cannot generate player xPts.
6. **Red-team reviewer** seeks counterexamples to the leading proposal; must inspect wrong-club, stale-injury, unequal-model-horizon, budget and bench-only gain failure modes.
7. **Independent final gate** reconciles contradictions and labels PASS, CONDITIONAL, or BLOCKED.

## Source rules
- Same-model, same-horizon comparisons only; never subtract one provider's forecast from another provider's forecast.
- Provider disagreement is reported side by side; no arbitrary ensemble weights.
- Do not scrape paid/blocked services, bypass access controls or claim access not available.
- No official source? Fact marked unverified. No model forecast? Projected advantage marked unavailable.
- Store source URLs, retrieved-at timestamps, raw model figures, horizon and player ID for retrospective accuracy checks. A model may be evaluated for historical accuracy without training a replacement model.
- Cumbres standings are informational only and never optimization inputs.

## Release gate
Do not call an FPL recommendation optimized unless it is backed by an actually implemented, tested legal-squad solver with published third-party projections. Until then report research-informed provisional scenarios, with roll as baseline. Never execute transfers automatically.
