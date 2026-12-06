# Arbiter — market intelligence, pricing and ranking for a rental fleet

**Case study** · sole engineer and operator · March 2026 – present · Python / FastAPI / PostgreSQL / React in production

Arbiter is the platform I designed, built and run for a UAE car-rental group to answer three questions every day:
**what is the market charging, what should each of our cars cost, and in what order should our cars appear on our
website** — and to answer them in a way a manager can check, approve and undo.

> This repository is a write-up plus a small clean-room demo. The production code belongs to my employer and is not
> published; the employer is not named; every number below was measured from the production repository or a dated
> internal report.

---

## The problem

Prices and page order on the company website were managed in spreadsheets. Nobody could say why a car sat in first
place or why it cost what it did, the "market price" came from whoever last checked a competitor, and broken sheets
failed silently — at one point 391 of 393 website pages were reading a status cell that had turned into `#REF!`.

## What I built

- **A verified market.** 53 rental sources (5 marketplaces and 48 competitor sites, 40 of them generated from
  declarative configs) scraped with Playwright, aiohttp and the sites' own JSON APIs, behind a data-trust layer that
  shares no code with the scrapers: an independent page verifier, proof before a listing is called gone, freshness
  watchdogs, and a rule that a price is never invented. A listing counts as *verified* only if it was confirmed on the
  live page within the last 12 hours.
- **Explainable ranking.** A deterministic engine scores each car on a single 100% weight budget (demand, availability
  now, idle push, margin, partner share…) and keeps a per-car "why". Page rules sit on top (bookable cars first, model
  and brand spacing, a showcase first row), and safety gates guard any automatic order: no fully booked car in the top
  five, no sold car in the top ten, no model twice in the top three. It orders 155 category, brand and model pages.
- **Governed pricing.** Prices change only through a staged path — calculator → family siblings (one price per
  make, model, trim and year band) → review → publish to the website and the internal pricing system → read-back.
  A stage closes only when nothing differs. The market engines are advisory: when the market is thin they hold the
  price rather than guess.
- **Humans approve by design.** One fail-closed switch gates every unattended re-rank, re-price and re-publish; it is
  off, and it reads as off on any error. An audit found all 126 pricing proposals were created by people.
- **Honest measurement.** Every publish gets a verdict: leads per 1,000 card impressions before vs after, scaled by the
  site-wide change, called better or worse only past a 10% change and a Poisson z-test; otherwise "too early" or "no
  change". Site experiments carry a sample-ratio check and sample-size estimates, and refuse personal data.
- **Governed AI.** 23 OpenAI features run through one harness: a role-based model registry, a ledger of every call,
  budget gates per call, feature and day, and a prompt-injection guard that treats scraped text as data. A streaming
  chat agent uses 16 permission-filtered tools (two can draft a proposal; none can publish). A page advisor reads
  every data source of one page and proposes changes to 47 bounded settings for a person to approve.
- **Multi-tenant SaaS, used by 2 rental companies.** Each company sets its own factor weights per page, pricing
  bands and strategies; tenant-scoped data, website adapters configured rather than coded, 5 roles and 101
  permission keys, a hashed-key public API (an external partner made 1,117 calls with 0 errors), and Arabic/RTL
  throughout.

## Architecture

```mermaid
flowchart LR
  subgraph Market
    MP[5 marketplaces]
    CS[48 competitor sites]
  end
  subgraph Company
    WEB[Company website<br/>CMS API]
    ERP[ERP<br/>read-only JSON-RPC]
    GA[GA4 / BigQuery<br/>leads & impressions]
    DESK[Customer Desk<br/>lead → rental]
  end
  SCR[Scrapers<br/>configs + adapters] --> MKT[(Market store<br/>immutable price history)]
  VER[Independent page verifier] --> MKT
  MP & CS --> SCR
  MP & CS --> VER
  ERP & GA & DESK --> FEAT[Features per car]
  MKT --> FEAT
  FEAT --> RANK[Ranking engine<br/>+ page rules + why]
  FEAT --> PRICE[Pricing stages<br/>+ advisory engines]
  RANK & PRICE --> PROP[Proposal] --> HUMAN{Person approves} --> PUB[Publish] --> READ[Read back from the live site]
  READ --> VERD[Verdict after 7 / 14 days]
  PUB --> WEB
  AI[Governed LLM layer<br/>ledger · budgets · tools] -.advises.-> RANK & PRICE
```

- **FastAPI + asyncpg + PostgreSQL**, 59 scheduled jobs in-process (APScheduler), React 19 + Vite + TanStack Query.
- **Ports and adapters** for the website and the ERP: when the ERP changed in October 2026 the new adapter wrote the
  same store tables, so about twenty readers followed without a rewrite, and every replaced row was archived.
- **Guards on bad inputs:** an ERP read that suddenly archives many working cars is held and alerted (a real read once
  marked ~960 of 2,045 cars archived); ranking refuses to publish on a broken live state.

More detail: [docs/design-decisions.md](docs/design-decisions.md).

## Results

| What | Result | When |
|---|---|---|
| Whole-site re-rank | 155 category, brand and model pages published and read back; **154 of 156** pages matched the intended order 100% | 24 Nov 2026 |
| Governed price reset | **391 prices on 189 cars** in two approved batches; cars off target **51 → 9** of 379; changed cars read back from the website and the rates sheet | 13 Oct 2026 |
| Market accuracy | **31 of 33** per-page sources 100% correct against the live pages in a source-by-source audit | Sep 2026 |
| Competitor audit | link-by-link audit of 46 competitor sites: wrong price periods fixed, **99.2%** of 5,859 links correct (43 of 46 sites at 100%) | 24–27 Oct 2026 |
| Public API | an external partner made **1,117 calls, 0 errors** | by Sep 2026 |
| An honest negative | a production study found **34%** of the automatic engine's own price changes were reversed within 14 days — which is why pricing moved to human-approved stages | 17 Oct – 14 Nov 2026 |

No revenue or booking uplift is claimed: conversion tracking only started in late September 2026, and the verdict
mechanism exists precisely so that such a claim is measured before it is made.

**Codebase** (29 Nov 2026): 950 HTTP endpoints · 177 PostgreSQL tables · 273 migrations · 59 scheduled jobs ·
**6,025** backend + 160 frontend tests · 1,748 commits.

## Stack

Python · FastAPI · asyncpg · PostgreSQL · APScheduler · Playwright · aiohttp · OpenAI API · scikit-learn · CLIP ·
React 19 · Vite · Tailwind · TanStack Query · Railway

## Demo in this repo

[`demo/`](demo) is a clean-room, standard-library-only Python re-implementation of three ideas from Arbiter, on
synthetic data:

1. **An explainable ranking** with a 100% weight budget, page rules and a per-car "why".
2. **A market price that holds** when the market is too thin to trust, with a cap on any single change.
3. **A publish verdict**: did this change help, hurt, or is it too early to say?

```bash
cd demo
python -m unittest -v      # Python 3.10+, no install
python run_demo.py         # prints a ranked page with its reasons, a price decision and a verdict
```

## My role

Sole engineer: requirements with management, marketing and sales, architecture, code, tests, deployment and data
audits — and, since October 2026, running ranking and pricing for the company website day to day. Built with Claude
Code as an AI pair programmer, with tests, type checks and data audits as the gate for every change.

---

Hamza Alaedi · [LinkedIn](https://www.linkedin.com/in/hamza-alaedi) · [GitHub](https://github.com/hamza-alaedi)
