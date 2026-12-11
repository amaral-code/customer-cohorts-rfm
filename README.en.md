# Cohorts, Retention and RFM · NovaTech

[![CI](https://github.com/amaral-code/customer-cohorts-rfm/actions/workflows/ci.yml/badge.svg)](https://github.com/amaral-code/customer-cohorts-rfm/actions/workflows/ci.yml) [![Release](https://img.shields.io/github/v/release/amaral-code/customer-cohorts-rfm)](https://github.com/amaral-code/customer-cohorts-rfm/releases)

[Português](README.md)

Cohorts, retention, LTV and segmentation of the 562 customers of NovaTech, a fictional B2B SaaS. Each segment gets a CRM action, and the risk signal was confirmed blind on 10 new customer bases. Every calculation exists in SQL and in pandas, and tests prove they give the same number. This is project 12 of the series, built on the [data generator](https://github.com/amaral-code/novatech-data-generator) (01, v1.1.0).

![Retention by cohort](imagens/1-mapa-de-coortes.png)

## Explain it in 1 minute

1. **Problem:** the CRM treated every customer the same. Nobody knew what a customer is worth or who will leave before they do.
2. **Decision:**
   - cohorts and LTV from the revenue curve;
   - RFM for value;
   - a simple health rule (support tickets and late payments) for risk, tested before use.

   Alternatives and their costs are in [docs/decisoes.md](docs/decisoes.md).
3. **Engineering:**
   - SQL (SQLite) and pandas, with a test that they match;
   - a back-test at 2 past dates;
   - a list of the 562 customers with segment, owning team and action, ready for Salesforce.
4. **Proof:** the risk signal was tested blind on 10 new bases from the generator. Customers with the signal cancel 1.6 times more often (26.6% vs 16.9%). Classic RFM separated no one in any of the 20 tests.
5. **What went wrong:** the LTV extended the early-years loss rate to infinity. In 14-year bases, the loss rate doubles after year six, so LTV was 17% too high. With a 10-year horizon, it went from R$ 126,950 to R$ 109,634.

## Where it fits

```mermaid
flowchart LR
    G["01 generator"] --> D["5 tables<br/>pandas and SQLite"]
    D --> C["cohorts, curve and LTV"]
    D --> S["RFM + risk signal"]
    S --> L["562-customer list<br/>segment, team, action"]
    L -.->|"sf data upsert"| CRM["02 sales CRM"]
    G -.->|"10 new bases"| T["blind test"]
```

## What ran where

| Piece | Tool | Where | Why |
| --- | --- | --- | --- |
| Data | project 01 generator, v1.1.0 | memory and SQLite | same data on any machine |
| Calculations | SQL (`sql/`) and pandas (`coortes/`) | local and CI | the same number both ways |
| Charts | seaborn | local and release | 4 versioned images |
| CRM list | CSV keyed by project 02's external id | `entregas/` | loaded with `sf data upsert bulk` once someone approves it |
| Blind test | `experimentos/teste_cego.py` | local, about 10 min | 10 bases nobody had seen |
| LTV tail | `experimentos/cauda_ltv.py` | local, about 4 min | 3 bases covering 14 years |

## Results

**Retention:** after 12 months, 72.7% of customers and 78.1% of revenue remain. The 2024 cohorts retained only 66.7%.

**LTV:** over 10 years, a new customer brings in **R$ 109,634** (entry MRR of R$ 2,179 for 50.3 months). The one-line ARPA ÷ churn formula gives 5% less. The 10-year horizon came from a test: in 14-year bases, the monthly revenue loss rate doubles after month 96 (from 1.3% to 2.7%), once a customer owns every module. An infinite tail overstated LTV by 17%; the 10-year tail is off by −8%.

**Blind test:** the rule was picked on seed 42 and applied unchanged to 10 bases nobody had seen, at both back-test dates.

| 20 blind tests (10 bases × 2 dates) | Cancelled, flagged | Cancelled, rest | Ratio | Tests with flagged higher | p < 0.05 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Risk signal | 26.6% | 16.9% | 1.6x | 17 of 20 | 9 of 20 |
| Classic RFM "at risk" | 20.8% | 20.3% | 1.0x | 9 of 20 | 0 of 20 |

The signal is real, and a bit weaker than on seed 42 (1.8x). A single one-year test on 250 customers only reaches p < 0.05 in 9 of 20 cases, so one year without a significant difference does not mean the signal stopped working.

**Segments today (2026-11-30):** 128 customers carry the risk signal. They hold R$ 314k of MRR (34% of revenue) and go to Customer Success first, ordered by MRR. Classic RFM recency is used only to choose who gets an expansion offer.

## Failures and findings

| What happened | How it showed | What changed |
| --- | --- | --- |
| LTV was 17% too high: the tail extended early loss rates to infinity | 3 generator bases covering 14 years; xfail test before the fix | 10-year horizon; LTV from R$ 126,950 to R$ 109,634 |
| The risk-signal test was not blind | already stated in the README; 10 new bases | confirmed blind: 1.6x, not 1.8x |

## Limits

- **Synthetic data.** The blind test and the tail test only exist because the generator can create new bases. With real data, the equivalent is waiting for the next year.
- **LTV is revenue-based, with no margin,** and uses a 10-year horizon.
- **The risk rule ignores CSAT and reviews.** In the generator, both also track customer health. With 162 customers at the 2024 back-test date, choosing a CSAT rule would have meant choosing noise.
- **The list was not loaded into the CRM.** Loading it changes the org.

## How to use

```bash
pip install -r requirements.txt
python -m coortes relatorio          # charts, CRM list and docs/resultados.md
pytest -q                            # 24 tests
python experimentos/teste_cego.py 42 1 2 3 4 5 6 7 8 9 10
```

Runbook: [docs/runbook.md](docs/runbook.md).

## License

MIT
