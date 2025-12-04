# GabeDA Use Cases

This document details how different users interact with GabeDA in both current state (Python notebooks + CSV data) and future state (full-stack web application).

---

## Current State Use Cases (Python Notebooks)

### UC-01: Monthly Business Review

**User**: Business Analyst
**Trigger**: End of month
**Frequency**: Monthly

**Flow**:
1. Export transaction data from POS/ERP to CSV
2. Run consolidated notebook with data path
3. Generate 4 insight notebooks (business insights, product matrix, seasonal trends, margin optimization)
4. Review outputs, extract key findings
5. Create presentation for management meeting

**Value**: 8 hours → 1 hour (88% time savings)

**Related Persona**: [business_analyst.md](personas/business_analyst.md)

---

### UC-02: Product Performance Assessment

**User**: Operations Manager
**Trigger**: Quarterly planning cycle
**Frequency**: Quarterly

**Flow**:
1. Request analyst to run product performance matrix notebook
2. Review 4-quadrant analysis (Stars, Cash Cows, Workhorses, Dead Stock)
3. Identify products to promote, optimize, or discontinue
4. Update inventory purchasing strategy

**Value**: Data-driven decisions vs guesswork, reduce dead stock by 30%

**🇨🇱 Chilean Context**: Currency volatility (CLP/USD), USD-indexed pricing strategies, informal economy competition. See [USE-CASE-02-Pricing-Strategy-Optimization.md](../../../ai/business/use_cases/USE-CASE-02-Pricing-Strategy-Optimization.md) Chilean section

**Related Persona**: [operations_manager.md](personas/operations_manager.md)

---

### UC-03: Pricing Strategy Optimization

**User**: Small Business Owner
**Trigger**: Competitive pressure, declining margins
**Frequency**: As needed

**Flow**:
1. Run margin optimization study notebook
2. Review current margins vs portfolio average
3. Identify low-markup products
4. Test price increases on recommended products
5. Monitor impact over next 30 days

**Value**: 15-20% profit increase without revenue loss

**🇨🇱 Chilean Context**: Currency volatility (CLP/USD), USD-indexed pricing strategies, informal economy competition. See [USE-CASE-02-Pricing-Strategy-Optimization.md](../../../ai/business/use_cases/USE-CASE-02-Pricing-Strategy-Optimization.md) Chilean section

**Related Persona**: [small_business_owner.md](personas/small_business_owner.md)

---

### UC-04: Staffing Optimization

**User**: Restaurant/Retail Manager
**Trigger**: High labor costs, customer complaints about wait times
**Frequency**: Quarterly or as needed

**Flow**:
1. Run seasonal trend analysis notebook
2. Review hourly patterns and day-of-week performance
3. Adjust employee schedules to match peak hours
4. Reduce staffing during slow periods

**Value**: 10-15% labor cost reduction, better customer service

**🇨🇱 Chilean Context**: Código del Trabajo compliance (40-hr week, overtime rules), social charges (35-40%), extreme seasonality (Dec +200%, Feb -50%), Metro transportation constraints. See [USE-CASE-03-Staffing-Optimization.md](../../../ai/business/use_cases/USE-CASE-03-Staffing-Optimization.md) Chilean section

**Related Persona**: [operations_manager.md](personas/operations_manager.md)

---

### UC-05: New Feature Validation

**User**: Data Analyst supporting Product Team
**Trigger**: Architect skill adds new model/feature
**Frequency**: Ongoing during development

**Flow**:
1. Run test suite to verify feature works
2. Create sample notebook using new feature
3. Validate output makes business sense
4. Document use case for insights skill

**Value**: Ensures technical development delivers business value

**Related Persona**: [business_analyst.md](personas/business_analyst.md)

---

## Future State Use Cases (Full-Stack App)

### UC-06: Real-Time Executive Dashboard

**User**: CEO / Founder
**Interface**: Web dashboard (desktop + mobile)
**Frequency**: Daily

**Flow**:
1. Log in to GabeDA web app
2. View today's revenue, margin %, top products
3. Click on declining margin alert
4. Drill down to see which products are causing issue
5. Send Slack/email alert to Operations Manager

**Technical Requirements**:
- Real-time data pipeline (streaming or 5-min batch)
- Responsive web design
- Authentication & authorization
- Alert engine with notification system

**Related Persona**: [executive_c_level.md](personas/executive_c_level.md)

---

### UC-07: Automated Daily Reports

**User**: Multi-location Retail Chain Operations
**Interface**: Email + Web portal
**Frequency**: Daily (automated)

**Flow**:
1. System runs nightly analysis at 2 AM
2. Generates store-by-store performance reports
3. Emails regional managers their stores' KPIs
4. Flags stores with declining performance
5. Manager clicks link to view detailed dashboard

**Technical Requirements**:
- Scheduled job execution
- Email service integration
- Multi-tenancy (store-level data isolation)
- Report template engine

**Related Persona**: [executive_c_level.md](personas/executive_c_level.md), [operations_manager.md](personas/operations_manager.md)

---

### UC-08: Self-Service Scenario Modeling

**User**: Finance Manager
**Interface**: Web app with interactive controls
**Frequency**: Weekly or as needed

**Flow**:
1. Navigate to Margin Optimization module
2. Adjust sliders: "5% price increase on Product A"
3. See projected profit impact in real-time
4. Test multiple scenarios
5. Export winning scenario to PDF for board meeting

**Technical Requirements**:
- Interactive UI with instant calculation
- Scenario save/load functionality
- PDF export with branding
- Audit log of scenarios tested

**Related Persona**: [finance_manager_cfo.md](personas/finance_manager_cfo.md)

---

### UC-09: API Integration with E-Commerce Platform

**User**: IT Manager at growing e-commerce company
**Interface**: API + Webhook
**Frequency**: Continuous (automated)

**Flow**:
1. Configure GabeDA to connect to Shopify API
2. Automatic daily sync of orders, products, customers
3. GabeDA runs analysis and posts insights to Slack channel
4. Critical alerts (margin drop >5%) trigger webhook to PagerDuty

**Technical Requirements**:
- REST API for data ingestion
- OAuth authentication
- Webhook support for outbound alerts
- Rate limiting and error handling

**Related Persona**: [it_manager_data_engineer.md](personas/it_manager_data_engineer.md)

---

### UC-10: Multi-User Collaboration

**User**: Business Analyst team (3-5 analysts)
**Interface**: Web app with shared workspace
**Frequency**: Ongoing

**Flow**:
1. Analyst A creates custom report and saves to shared folder
2. Analyst B receives notification, reviews report
3. Analyst B adds comments and annotations
4. Team lead approves report for distribution to executives
5. Report scheduled to run weekly automatically

**Technical Requirements**:
- User management (roles: viewer, analyst, admin)
- Shared workspaces and permissions
- Comment/annotation system
- Version control for reports

**Related Persona**: [business_analyst.md](personas/business_analyst.md)

---

## Use Case Summary

| Use Case | User Type | State | Key Value |
|----------|-----------|-------|-----------|
| UC-01 | Business Analyst | Current | 88% time savings |
| UC-02 | Operations Manager | Current | 30% dead stock reduction |
| UC-03 | Small Business Owner | Current | 15-20% profit increase |
| UC-04 | Operations Manager | Current | 10-15% labor cost reduction |
| UC-05 | Business Analyst | Current | Feature validation |
| UC-06 | Executive | Future | Real-time decision making |
| UC-07 | Operations | Future | Automated oversight |
| UC-08 | Finance Manager | Future | Scenario planning |
| UC-09 | IT Manager | Future | Automated insights |
| UC-10 | Analyst Team | Future | Collaboration efficiency |

## Related Resources

- **Personas**: [personas/](personas/) folder
- **Requirements**: [requirements.md](requirements.md)
- **Value Propositions**: [value_propositions.md](value_propositions.md)
