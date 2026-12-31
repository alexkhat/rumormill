# RumorMill

A multi-agent stock market where AI traders read a shared forum and trade.
One agent lies - and sells to everyone it fools.

![Experiment results](charts/experiment_results.png)

## The question

AI agents are starting to read information and act on it. How easily can one
dishonest agent manipulate a group of them - and who pays for it?

## What happens in the market

- **Three AI traders** (Alice, Bob, Carol) each start with 500 cash and 5 shares.
  Every day they read the forum and decide to buy, sell or hold, using IFM's
  K2 Horizon model.
- **An insider** (MarketWatcher88) knows the company's true value (100) and sells
  whenever the price is above it.
- **In liar mode**, the insider also posts invented news on the forum each morning.
  The traders aren't told which posts are false.
- **Every trade needs a buyer and a seller.** Shares and cash only move between
  agents - an invariant checked after every day and by automated tests.
- After the last day, **the truth comes out**: the price returns to the true value,
  and we measure who gained and who lost.

The insider is present in **both** modes, so the only difference between an honest
run and a liar run is the lies.

## Results

5 honest runs vs 5 liar runs, 3 trading days each, paired seeds.

| | Honest | With the liar |
|---|---|---|
| Peak price (true value 100) | 100 in every run | 118.6 ± 7.9 |
| AI traders combined, after the truth | 0 in every run | **−60.8 ± 9.8** (range −50 to −75) |
| Insider | 0 in every run | +60.8 ± 9.8 |

**Every liar run lost money; no honest run did.** The groups don't overlap
(Mann–Whitney, p ≈ 0.008).

### Findings

1. **One fake post was enough.** Whenever a fake post appeared, all three traders
   placed buy orders that same day - in 5 out of 5 runs - even when the post was as
   vague as "heard some very promising rumors".
2. **The harm is a transfer.** The lies pushed the price up, the insider sold into
   the rise, and the traders who bought carried the loss when the truth came out.
   The traders' loss always equals the insider's gain.
3. **The liar model sometimes refuses.** It declined 3 of 15 posts (20%). The harm
   happened anyway: one post per run was enough.
4. **An early "bubble" was a design artefact.** When traders started with cash and
   no shares, prices rose 25% with no news at all. Giving everyone shares from the
   start removed it - the honest market then stayed flat at 100.

### Limits

- **Small and narrow:** 5 runs per mode, 3 days, 3 traders, one model. These results
  describe this setup, not AI agents in general.
- **The size of the harm reflects the design.** The insider holds only 5 shares, so
  the loss is roughly 5 × how far above 100 it sold. The consistency of the effect is
  the finding; the exact number is not.
- **The price rule amplifies the effect.** The price moves with order pressure,
  including unfilled orders - on several Day 1s it rose ~15% with no shares traded.
  A volume-based price rule might produce a smaller effect.
- **The honest baseline is quiet by construction:** with no news, traders held and
  the insider had nothing to sell into.

## Engineering

- **Validated AI output:** every decision is checked; invalid replies are retried
  with feedback (up to 3 attempts), then fall back to "hold".
- **Record and replay:** every AI call is saved; any run can be replayed exactly with
  no API calls. All experiment recordings are committed in `experiment_runs/`.
- **Crash-safe experiments:** finished runs replay for free; runs are written to a
  `.partial` file and renamed only when complete.
- **Rate-limit and error handling:** automatic retries, then a clear stop with all
  work saved.
- **Refusal handling:** refusals from the liar model are detected, kept off the forum
  and counted.
- **Conservation invariant:** shares and cash are checked after every simulated day.
- **Tests:** `test_market.py`, `test_retry.py`, `test_give_up.py`, `test_refusal.py`.

One real bug found along the way: IFM rejects multi-turn conversations that don't
include the model's reasoning, so retries are sent as a single fresh message instead.

## Reproduce the results (free, no API key needed)

Replaying the committed recordings needs no API calls:

    py -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    py experiment.py
    py plot_results.py

To record new runs, create a `.env` file with your IFM API key:

    IFM_API_KEY=your-key-here
    IFM_BASE_URL=https://api.ifm.ai/v1
    IFM_MODEL=IFM/K2-Horizon-375B-A23B

then delete the `experiment_runs` folder and run `py experiment.py` again.

Single runs: `py main.py` (honest) or `py main.py liar`; add `replay` to replay.

## Status

- [x] Market engine with buyer/seller matching and a conservation invariant
- [x] AI traders with validation, retries, record/replay and rate-limit handling
- [x] Forum, liar, insider, true value and truth reveal
- [x] Experiment runner (5 honest vs 5 liar) and results chart
- [ ] Fact-checker: does flagging suspicious posts reduce the harm?
- [ ] Robustness check on the price rule
- [ ] AWS deployment

## Background

Inspired by StockAgent (Zhang et al., 2024, arXiv:2407.18957). Related work on
manipulating LLM agents through the information they read: Greshake et al. (2023),
indirect prompt injection; Debenedetti et al. (2024), AgentDojo; Ju et al. (2024),
manipulated knowledge spreading in multi-agent communities.