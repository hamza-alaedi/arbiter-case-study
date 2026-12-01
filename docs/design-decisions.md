# Design decisions

Each entry: the decision, why, and what it cost.

## 1. Deterministic engines, AI as an advisor
**Decision.** Ranking and pricing are deterministic code with a written "why" for every car. Language models read,
summarise and propose; they never decide a price or an order on their own.
**Why.** A manager must be able to ask "why is this car first?" and get an answer that is the same tomorrow. A model
that cannot explain its weights cannot be approved.
**Cost.** Less "magic". New behaviour needs a rule and a test, not a prompt.

## 2. One weight budget
**Decision.** All ranking factors share one 100% budget per page profile.
**Why.** Independent weights only grow; a shared budget forces a trade-off to be explicit — more weight on demand means
less on idle cars, visibly.

## 3. Proposal → approval → publish → read-back
**Decision.** Nothing reaches the website without a proposal a person approves, and nothing counts as published until
it has been read back from the live site.
**Why.** "The API said 200" is not "the customer sees it". After a full re-rank of 155 pages, the read-back showed 154
of 156 matching 100% — and named the two that did not.
**Cost.** Slower than writing straight to the site; every publish is two round trips.

## 4. One fail-closed switch for anything unattended
**Decision.** Automatic re-ranking, re-pricing and re-publishing all pass one switch, stored in the app, off by
default, and read as off on any error.
**Why.** A production study found the automatic engine's own price changes were reversed within 14 days 34% of the
time. Until a rule earns trust, a person stays in the loop. One switch makes "is anything running on its own?" a
one-line answer.

## 5. Hold, never invent
**Decision.** When too few comparable listings exist, the market engine holds the current price and says why. A
stopped feed shows "unknown since <date>", never zero.
**Why.** A fabricated market price looks exactly like a real one. Holding is visible and reversible; guessing is not.

## 6. Judge every change, honestly
**Decision.** Each publish gets a verdict after 7 and 14 days: leads per 1,000 card impressions vs the 14 days before,
scaled by how the whole site moved, called better or worse only past a 10% change and a Poisson z-test.
**Why.** Without the site-wide scaling, a busy week makes every change look good. Without the significance test,
noise becomes a story. "Too early" is a valid answer.

## 7. Verified means seen, recently
**Decision.** A competitor listing counts as verified only if it was confirmed on its live page within 12 hours, by a
checker that shares no code with the scraper.
**Why.** A scraper and a checker that share code share bugs. Under the stricter rule the "verified" count fell from
9,091 (old 10-day rule) to 3,558 — a worse-looking number that was finally true.

## 8. Ports and adapters at the edges
**Decision.** The website and the ERP sit behind adapters that write the same store tables.
**Why.** When the ERP changed in October 2026, about twenty readers followed without a rewrite, and every replaced row
was archived rather than overwritten.
