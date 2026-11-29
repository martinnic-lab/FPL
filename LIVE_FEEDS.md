# Live external projections deployment

The scheduled workflow now attempts independent free external projection feeds:
- [FPL Cat](https://fplcat.com/developers): `https://fplcat.com/api/v1/projections`; FPL player IDs, next-GW xPts.
- [Sideline Quant](https://sidelinequant.com/data): `https://sidelinequant.com/data/gw/{gw}/projections.json`; fixture-grain xP summed across double gameweeks. CC BY 4.0 attribution required.

Both are third-party models, not an in-house forecast. Inputs are checked against official FPL player IDs, gameweek, timestamps, and source metadata. If one feed is inaccessible or invalid, mark the feed comparison **BLOCKED**. No fallback made-up projections.

The scheduled audit publishes downloadable GitHub Actions artifacts: public squad, official fact audit, external-model comparison, research report. It cannot read private editable team, selling prices, actual bank or FTs without authorized access. Thus research reports never authorize a transfer.

### Operational verification
Run `python -m unittest discover -s tests -p 'test_*.py' -v`. Check Actions > FPL independent data audit for green regression and live-audit jobs, then inspect the `fpl-audit` artifact. A passing code test is **not** proof the live feeds are working. The report should be considered actionable only after authenticated squad state, verified provider forecasts, full multiweek horizon and chip solver have been implemented.

### Still missing
- Independently scheduled autonomous agents and reviewer orchestration
- Verified private editable team and selling prices
- Multiweek xPts from external providers (current free endpoints are one-GW)
- Full six-GW transfer/chip optimizer and calibrated historical comparison
- Proven passing production workflow

No automatic transfers. Cumbres standings never enter the optimizer.
