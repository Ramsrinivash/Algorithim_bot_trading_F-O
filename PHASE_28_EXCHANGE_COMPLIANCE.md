# PHASE 28 — NSE / BSE Compliance Checklist

## Regulatory References
- **SEBI**: `SEBI/HO/MIRSD/MIRSD-PoD/P/CIR/2025/0000013` (Feb 4, 2025) & `SEBI/HO/MIRSD/MIRSD-PoD/P/CIR/2025/132` (Sep 30, 2025) — https://www.sebi.gov.in/legal/circulars/feb-2025/safer-participation-of-retail-investors-in-algorithmic-trading_91614.html
- **NSE**: `NSE/INVG/67858` (May 5, 2025), `NSE/INVG/69255` (Jul 22, 2025), `NSE/INVG/70309` (Sep 19, 2025), `NSE/INSP/77559` (Nov 20, 2026) — https://www.nseindia.com/
- **BSE**: Applicable BSE retail algo implementation standards — https://www.bseindia.com/
- **Angel One**: https://smartapi.angelone.in/ & https://smartapi.angelbroking.com/exchange-regulations

## NSE & BSE Requirements Summary
| Requirement | NSE | BSE | Status |
|---|---|---|---|
| F&O Segments | NFO | BFO | PENDING BROKER CONFIRMATION |
| Client Classification | Self-coded retail / broker-provided | Self-coded retail / broker-provided | PENDING BROKER CONFIRMATION |
| TOPS Threshold | 10 OPS per exchange | 10 OPS per exchange | PENDING BROKER CONFIRMATION |
| Static IP Mapping | Required for API access | Required for API access | PENDING USER ACTION |
| Algo ID / Tagging | Generic / Unique Algo ID per rules | Generic / Unique Algo ID per rules | PENDING BROKER CONFIRMATION |
| Order Types | Limit-based workflows configured | Limit-based workflows configured | PENDING BROKER CONFIRMATION |
| Daily Session Logout | Mandatory | Mandatory | IMPLEMENTED (12h / daily) |
