# Power BI datasets

Generated CSV exports — **do not edit by hand**. Regenerate them with:

```bash
python analytics/scripts/run_analytics.py
```

| File | Rows | Description |
|------|-----:|-------------|
| `sales.csv` | 11 159 | Sales headers joined to customer and province |
| `sales_items.csv` | 25 832 | Sale lines joined to product, category and cost price |
| `inventory.csv` | 187 | Stock per product per warehouse |
| `purchase_orders.csv` | 454 | Purchase orders joined to supplier and reliability score |
| `financial_transactions.csv` | 10 880 | General ledger entries |
| `documents.csv` | 42 | Document library with category, department and access counts |
| `supplier_scorecard.csv` | 15 | Aggregated supplier performance |
| `monthly_performance.csv` | 23 | Monthly revenue, orders, units and MoM change |

All monetary values are in South African Rand and exclude VAT unless the column
name says otherwise.
