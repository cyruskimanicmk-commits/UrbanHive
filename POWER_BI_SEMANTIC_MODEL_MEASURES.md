# Power BI Semantic Model and Measures
## DAX Measures for Key Business Metrics

---

## Executive Measures

### Revenue Metrics

**Total Revenue**
```dax
Total Revenue = 
SUM(fact_deals[total_price_kes])
```

**Total Revenue (YTD)**
```dax
Total Revenue YTD = 
CALCULATE(
  [Total Revenue],
  FILTER(
    ALL(dim_date),
    dim_date[year] = YEAR(TODAY()) &&
    dim_date[date] <= TODAY()
  )
)
```

**Average Deal Value**
```dax
Average Deal Value = 
DIVIDE(
  [Total Revenue],
  COUNTROWS(fact_deals)
)
```

**Pipeline Value**
```dax
Pipeline Value = 
CALCULATE(
  SUM(fact_deals[total_price_kes]),
  fact_deals[status] IN {"pending", "active"}
)
```

---

### Cash Collection Metrics

**Cash Collection Efficiency**
```dax
Cash Collection Efficiency = 
DIVIDE(
  SUM(fact_cleared_milestones[amount_kes]),
  SUM(fact_receivables[receivable_amount_kes]),
  0
)
```

**Total Cash Collected**
```dax
Total Cash Collected = 
SUM(fact_cleared_milestones[amount_kes])
```

**Outstanding Receivables**
```dax
Outstanding Receivables = 
SUM(fact_receivables[outstanding_amount_kes])
```

---

## Sales Measures

### Conversion Metrics

**Lead Conversion Rate**
```dax
Lead Conversion Rate = 
DIVIDE(
  COUNTROWS(
    FILTER(fact_leads, fact_leads[converted_to_deal] = TRUE)
  ),
  COUNTROWS(fact_leads),
  0
)
```

**Pipeline Conversion Rate**
```dax
Pipeline Conversion Rate = 
DIVIDE(
  COUNTROWS(
    FILTER(fact_deals, fact_deals[status] = "completed")
  ),
  COUNTROWS(
    FILTER(fact_deals, fact_deals[status] IN {"pending", "active"})
  ),
  0
)
```

**Win Rate**
```dax
Win Rate = 
DIVIDE(
  COUNTROWS(
    FILTER(fact_deals, fact_deals[status] = "completed")
  ),
  COUNTROWS(
    FILTER(fact_deals, fact_deals[status] <> "cancelled")
  ),
  0
)
```

---

### Time Metrics

**Time to Close (Days)**
```dax
Time to Close (Days) = 
AVERAGE(fact_deals[time_to_close_days])
```

**Average Time to Reserve**
```dax
Average Time to Reserve = 
AVERAGEX(
  FILTER(
    fact_inventory_movements,
    fact_inventory_movements[movement_type] = "Reserved"
  ),
  DATEDIFF(
    RELATED(dim_listing[published_at]),
    fact_inventory_movements[moved_at],
    DAY
  )
)
```

**Sales Velocity**
```dax
Sales Velocity = 
DIVIDE(
  [Total Revenue],
  [Time to Close (Days)],
  0
)
```

---

## Marketing Measures

### Funnel Conversion Rates

**Funnel Conversion Rate by Source**
```dax
Funnel Conversion Rate by Source = 
DIVIDE(
  COUNTROWS(
    FILTER(
      fact_leads,
      fact_leads[converted_to_deal] = TRUE
    )
  ),
  COUNTROWS(fact_leads),
  0
)
```

**Form Submit to Deal Rate**
```dax
Form Submit to Deal Rate = 
DIVIDE(
  COUNTROWS(
    FILTER(
      fact_qualified_actions,
      fact_qualified_actions[action_type] = "FormSubmit" &&
      RELATED(fact_leads[converted_to_deal]) = TRUE
    )
  ),
  COUNTROWS(
    FILTER(
      fact_qualified_actions,
      fact_qualified_actions[action_type] = "FormSubmit"
    )
  ),
  0
)
```

---

### Attribution Metrics

**Demand-Based Listing Rank**
```dax
Demand-Based Listing Rank = 
RANKX(
  ALL(dim_listing),
  CALCULATE(
    COUNTROWS(fact_sessions) + 
    COUNTROWS(fact_qualified_actions) * 2
  ),
  ,
  DESC
)
```

**Attribution Score**
```dax
Attribution Score = 
SUMX(
  fact_leads,
  fact_leads[qualification_score] * 
  IF(fact_leads[converted_to_deal], 1.5, 1)
)
```

---

### Campaign Performance

**Cost per Lead (CPL)**
```dax
Cost per Lead (CPL) = 
DIVIDE(
  SUM(fact_marketing_performance[spend_kes]),
  COUNTROWS(fact_leads),
  0
)
```

**Cost per Acquisition (CPA)**
```dax
Cost per Acquisition (CPA) = 
DIVIDE(
  SUM(fact_marketing_performance[spend_kes]),
  COUNTROWS(
    FILTER(fact_leads, fact_leads[converted_to_deal] = TRUE)
  ),
  0
)
```

**Return on Ad Spend (ROAS)**
```dax
Return on Ad Spend (ROAS) = 
DIVIDE(
  SUM(fact_marketing_performance[revenue_kes]),
  SUM(fact_marketing_performance[spend_kes]),
  0
)
```

**Click-Through Rate (CTR)**
```dax
Click-Through Rate (CTR) = 
DIVIDE(
  SUM(fact_marketing_performance[clicks]),
  SUM(fact_marketing_performance[impressions]),
  0
)
```

---

## Finance Measures

### Receivables Metrics

**Total Receivables**
```dax
Total Receivables = 
SUM(fact_receivables[receivable_amount_kes])
```

**Outstanding Receivables**
```dax
Outstanding Receivables = 
SUM(fact_receivables[outstanding_amount_kes])
```

**Arrears Aging (Current)**
```dax
Arrears Aging (Current) = 
CALCULATE(
  SUM(fact_receivables[outstanding_amount_kes]),
  fact_receivables[aging_bucket] = "Current"
)
```

**Arrears Aging (1-30 Days)**
```dax
Arrears Aging (1-30 Days) = 
CALCULATE(
  SUM(fact_receivables[outstanding_amount_kes]),
  fact_receivables[aging_bucket] = "1-30"
)
```

**Arrears Aging (31-60 Days)**
```dax
Arrears Aging (31-60 Days) = 
CALCULATE(
  SUM(fact_receivables[outstanding_amount_kes]),
  fact_receivables[aging_bucket] = "31-60"
)
```

**Arrears Aging (61-90 Days)**
```dax
Arrears Aging (61-90 Days) = 
CALCULATE(
  SUM(fact_receivables[outstanding_amount_kes]),
  fact_receivables[aging_bucket] = "61-90"
)
```

**Arrears Aging (90+ Days)**
```dax
Arrears Aging (90+ Days) = 
CALCULATE(
  SUM(fact_receivables[outstanding_amount_kes]),
  fact_receivables[aging_bucket] = "90+"
)
```

---

### Journal Integrity Metrics

**Journal Balance (Debits = Credits)**
```dax
Journal Balance = 
ABS(
  SUM(fact_journals[debit_amount_kes]) - 
  SUM(fact_journals[credit_amount_kes])
)
```

**Journal Balance Check (Pass/Fail)**
```dax
Journal Balance Check = 
IF(
  [Journal Balance] = 0,
  "PASS",
  "FAIL"
)
```

**Subledger to GL Reconciliation**
```dax
Subledger to GL Reconciliation = 
VAR SubledgerTotal = 
  SUM(fact_receivables[receivable_amount_kes])
VAR GLTotal = 
  CALCULATE(
    SUM(fact_journals[debit_amount_kes]) - 
    SUM(fact_journals[credit_amount_kes]),
    fact_journals[account_to_code] = "1200"  // Receivables account
  )
RETURN
  ABS(SubledgerTotal - GLTotal)
```

**Subledger to GL Reconciliation Check (Pass/Fail)**
```dax
Subledger to GL Reconciliation Check = 
IF(
  [Subledger to GL Reconciliation] < 0.01,  // Allow 1 cent variance
  "PASS",
  "FAIL"
)
```

---

### Refund and Chargeback Metrics

**Refund Rate**
```dax
Refund Rate = 
DIVIDE(
  SUM(fact_refunds[amount_kes]),
  SUM(fact_receipts[amount_kes]),
  0
)
```

**Chargeback Rate**
```dax
Chargeback Rate = 
DIVIDE(
  SUM(fact_chargebacks[amount_kes]),
  SUM(fact_receipts[amount_kes]),
  0
)
```

**Total Refunds**
```dax
Total Refunds = 
SUM(fact_refunds[amount_kes])
```

**Total Chargebacks**
```dax
Total Chargebacks = 
SUM(fact_chargebacks[amount_kes])
```

---

## Operations Measures

### Inventory Metrics

**Inventory Turnover**
```dax
Inventory Turnover = 
DIVIDE(
  COUNTROWS(
    FILTER(
      fact_inventory_movements,
      fact_inventory_movements[movement_type] = "Sold"
    )
  ),
  COUNTROWS(
    FILTER(
      dim_plot,
      dim_plot[operational_state] IN {"Available", "Reserved"}
    )
  ),
  0
)
```

**Project Completion Rate**
```dax
Project Completion Rate = 
DIVIDE(
  COUNTROWS(
    FILTER(
      dim_project,
      dim_project[lifecycle_state] = "Closed"
    )
  ),
  COUNTROWS(dim_project),
  0
)
```

**Transfer Readiness Score**
```dax
Transfer Readiness Score = 
DIVIDE(
  COUNTROWS(
    FILTER(
      fact_deals,
      fact_deals[status] = "completed" &&
      RELATED(dim_plot[beacons_installed]) = TRUE &&
      RELATED(dim_project[legal_status]) = "Approved"
    )
  ),
  COUNTROWS(
    FILTER(fact_deals, fact_deals[status] = "completed")
  ),
  0
)
```

---

## Commission Metrics

**Total Commissions Due**
```dax
Total Commissions Due = 
SUM(fact_commissions[commission_amount_kes])
```

**Commission Accuracy**
```dax
Commission Accuracy = 
DIVIDE(
  SUM(fact_commissions[commission_amount_kes]),
  SUMX(
    fact_commissions,
    fact_commissions[deal_amount_kes] * fact_commissions[commission_rate] / 100
  ),
  0
)
```

**Average Commission Rate**
```dax
Average Commission Rate = 
AVERAGE(fact_commissions[commission_rate])
```

---

## Project Profitability

**Project Profitability**
```dax
Project Profitability = 
SUM(fact_deals[total_price_kes]) - 
SUM(fact_procurement_spend[amount_kes]) - 
SUM(fact_commissions[commission_amount_kes])
```

**Project Profit Margin**
```dax
Project Profit Margin = 
DIVIDE(
  [Project Profitability],
  SUM(fact_deals[total_price_kes]),
  0
)
```

---

## Time-Based Measures

### Year-over-Year Comparisons

**Revenue YoY Growth**
```dax
Revenue YoY Growth = 
VAR CurrentYear = 
  CALCULATE(
    [Total Revenue],
    FILTER(
      ALL(dim_date),
      dim_date[year] = YEAR(TODAY())
    )
  )
VAR PreviousYear = 
  CALCULATE(
    [Total Revenue],
    FILTER(
      ALL(dim_date),
      dim_date[year] = YEAR(TODAY()) - 1
    )
  )
RETURN
  DIVIDE(CurrentYear - PreviousYear, PreviousYear, 0)
```

**Deals Closed YoY Growth**
```dax
Deals Closed YoY Growth = 
VAR CurrentYear = 
  CALCULATE(
    COUNTROWS(
      FILTER(fact_deals, fact_deals[status] = "completed")
    ),
    FILTER(
      ALL(dim_date),
      dim_date[year] = YEAR(TODAY())
    )
  )
VAR PreviousYear = 
  CALCULATE(
    COUNTROWS(
      FILTER(fact_deals, fact_deals[status] = "completed")
    ),
    FILTER(
      ALL(dim_date),
      dim_date[year] = YEAR(TODAY()) - 1
    )
  )
RETURN
  DIVIDE(CurrentYear - PreviousYear, PreviousYear, 0)
```

---

## Data Quality Measures

### Quality Check Measures

**Data Quality Score**
```dax
Data Quality Score = 
VAR BalanceCheck = 
  IF([Journal Balance Check] = "PASS", 1, 0)
VAR ReconciliationCheck = 
  IF([Subledger to GL Reconciliation Check] = "PASS", 1, 0)
VAR MilestoneCheck = 
  IF(
    COUNTROWS(
      FILTER(
        fact_cleared_milestones,
        fact_cleared_milestones[receipt_id] NOT IN 
          VALUES(fact_receipts[receipt_id])
      )
    ) = 0,
    1,
    0
  )
RETURN
  (BalanceCheck + ReconciliationCheck + MilestoneCheck) / 3 * 100
```

**Reconciliation Breaks Count**
```dax
Reconciliation Breaks Count = 
COUNTROWS(
  FILTER(
    analytics_quality_log,
    analytics_quality_log[status] = "failed"
  )
)
```

---

## Drill-Through Measures

### Deep Link URLs

**Deal Deep Link**
```dax
Deal Deep Link = 
"https://rems.urbanhive.com/deals/" & 
VALUES(fact_deals[deal_id])
```

**Journal Deep Link**
```dax
Journal Deep Link = 
"https://afms.urbanhive.com/journals/" & 
VALUES(fact_journals[journal_id])
```

**Receipt Deep Link**
```dax
Receipt Deep Link = 
"https://afms.urbanhive.com/receipts/" & 
VALUES(fact_receipts[receipt_id])
```

---

## Measure Organization

### Display Folders

- **Executive**: Revenue, Cash Collection
- **Sales**: Conversion, Time, Velocity
- **Marketing**: Funnel, Attribution, Campaign Performance
- **Finance**: Receivables, Journals, Refunds
- **Operations**: Inventory, Projects, Transfers
- **Quality**: Data Quality, Reconciliation

---

**Document Version**: 1.0.0  
**Last Updated**: 2024-01-15  
**Owner**: Power BI Admin Team







