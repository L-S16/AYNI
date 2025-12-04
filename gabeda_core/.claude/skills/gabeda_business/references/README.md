# Business Skill Reference Library

This directory contains detailed reference materials extracted from the main Business Skill to keep the skill concise and focused. Each reference file is standalone and can be consulted when needed.

---

## Reference Structure

### 📁 Personas (8 files)

Detailed user profiles for each target segment:

1. **[business_analyst.md](personas/business_analyst.md)** - Primary current user, intermediate technical skills
2. **[operations_manager.md](personas/operations_manager.md)** - Day-to-day optimization, low technical skills
3. **[small_business_owner.md](personas/small_business_owner.md)** - Time-constrained, price-sensitive, includes Chilean variant
4. **[executive_c_level.md](personas/executive_c_level.md)** - Future web app user, real-time dashboards
5. **[finance_manager_cfo.md](personas/finance_manager_cfo.md)** - Financial analysis, security focus
6. **[sales_manager.md](personas/sales_manager.md)** - Customer insights, pipeline forecasting
7. **[marketing_manager.md](personas/marketing_manager.md)** - Campaign ROI, customer acquisition
8. **[it_manager_data_engineer.md](personas/it_manager_data_engineer.md)** - Enterprise scale, data pipelines

**When to use**: Understanding who will use a feature, writing user stories, prioritizing development

---

### 📄 Use Cases

**[use_cases.md](use_cases.md)** - 10 detailed use cases across current and future states

**Current State (Python Notebooks)**:
- UC-01: Monthly Business Review
- UC-02: Product Performance Assessment
- UC-03: Pricing Strategy Optimization
- UC-04: Staffing Optimization
- UC-05: New Feature Validation

**Future State (Full-Stack App)**:
- UC-06: Real-Time Executive Dashboard
- UC-07: Automated Daily Reports
- UC-08: Self-Service Scenario Modeling
- UC-09: API Integration with E-Commerce Platform
- UC-10: Multi-User Collaboration

**When to use**: Planning features, understanding user workflows, validating technical decisions

---

### 📄 Requirements

**[requirements.md](requirements.md)** - Functional and non-functional requirements organized by current/future state

**Functional Requirements**:
- FR-01: Data Ingestion
- FR-02: KPI Calculation
- FR-03: Visualization Output
- FR-04: Insight Generation
- FR-05: Reproducibility
- FR-06: User Authentication (future)
- FR-07: Dashboard Interface (future)
- FR-08: Real-Time Data (future)
- FR-09: Alerting & Notifications (future)
- FR-10: Collaboration (future)

**Non-Functional Requirements**:
- NFR-01: Performance
- NFR-02: Scalability
- NFR-03: Security
- NFR-04: Reliability
- NFR-05: Usability

**When to use**: Defining features, technical scoping, acceptance criteria

---

### 📄 Value Propositions

**[value_propositions.md](value_propositions.md)** - Core value for each market segment

**Segments**:
- SMB Owners: "Turn your transaction data into profit in 1 hour per month"
- Chilean SMBs 🇨🇱: "Sobrevive el USD/CLP y optimiza tu margen"
- Mid-Market Companies: "Empower your analysts with enterprise-grade analytics at SMB prices"
- Data Teams: "Pre-built analytics models so you focus on insights, not plumbing"

**When to use**: Marketing materials, sales conversations, positioning decisions

---

### 📄 Competitive Positioning

**[competitive_positioning.md](competitive_positioning.md)** - How GabeDA compares to alternatives

**Competitors**:
1. Expensive Enterprise BI (Tableau, PowerBI, Looker)
2. Spreadsheets (Excel, Google Sheets)
3. Code-Based Analytics (Jupyter, R, Custom Scripts)
4. Boutique BI Tools (Metabase, Redash)

**Key Differentiators**:
- Industry-specific models
- Analyst-first design
- Hybrid approach (notebooks + web)
- Open-source foundation
- ROI-focused insights
- LATAM localization 🇨🇱

**When to use**: Competitive analysis, sales objection handling, positioning strategy

---

### 📄 Roadmap

**[roadmap.md](roadmap.md)** - 5-phase evolution from notebooks to enterprise SaaS

**Phases**:
- Phase 1: Current State (2024-Q4) ✅ Complete
- Phase 2: Packaging & Distribution (2025-Q1)
- Phase 3: Web Dashboard MVP (2025-Q2-Q3) - Chilean pilot
- Phase 4: SaaS Product (2025-Q4) - Scale to 500 Chilean customers
- Phase 5: Enterprise Features (2026+) - LATAM expansion

**When to use**: Planning, prioritization, investor/stakeholder communication

---

### 📄 Chilean Market Strategy

**[chile_market_strategy.md](chile_market_strategy.md)** 🇨🇱 - LATAM beachhead strategy

**Why Chile**:
- Highest GDP per capita in LATAM ($17K)
- 88% internet penetration
- 10,000 potential SMB customers
- Competitive vacuum (no localized BI)

**Chilean Challenges = GabeDA Opportunities**:
1. Currency volatility (CLP/USD) → Dual-currency margin tracking
2. Tax compliance (SII, IVA 19%) → Boleta/Factura split reporting
3. Payment terms (60-90 days) → Cashflow forecasting
4. Extreme seasonality (Dec +200%, Feb -50%) → Chilean calendar integration
5. Informal economy (30-40%) → Cost optimization strategies

**ROI**: 250:1 average (pricing optimization 300:1, staffing 285:1, business review 170:1)

**Go-to-Market**:
- Phase 1: 50-100 pilots (2025-Q1-Q2)
- Phase 2: 500 customers, $2.8M ARR (2025-Q3 to 2026-Q2)
- Phase 3: 5,000 LATAM customers, $18M ARR (2027)

**When to use**: Chilean market planning, LATAM expansion, localization features

---

## Quick Reference Guide

| Question | Reference File |
|----------|---------------|
| Who is this for? | [personas/](personas/) |
| How will they use it? | [use_cases.md](use_cases.md) |
| What should we build? | [requirements.md](requirements.md) |
| Why should they buy it? | [value_propositions.md](value_propositions.md) |
| How do we compare? | [competitive_positioning.md](competitive_positioning.md) |
| When do we build it? | [roadmap.md](roadmap.md) |
| How do we win Chile/LATAM? | [chile_market_strategy.md](chile_market_strategy.md) |

---

## Cross-References

**Personas → Use Cases**: Each persona reference file links to relevant use cases

**Use Cases → Requirements**: Use cases identify functional requirements needed

**Requirements → Roadmap**: Roadmap shows when requirements are delivered

**Value Props → Competitive Positioning**: Value props differentiate us from competitors

**Chilean Strategy → All Files**: Chilean context integrated throughout (personas, use cases, value props, roadmap)

---

## Usage Guidelines

**For Business Skill**:
- Main Skill.md remains high-level overview and purpose
- Detailed content lives in these reference files
- Reference files when deep detail is needed

**For Other Skills**:
- **Architect**: Consult requirements.md for technical features needed
- **Insights**: Consult use_cases.md for what notebooks to create
- **Marketing**: Consult value_propositions.md and competitive_positioning.md for messaging
- **Executive**: Consult roadmap.md for strategic prioritization
- **UX-Design**: Consult personas/ for user profiles, use_cases.md for workflows

**For Humans**:
- Start with README.md (this file) for navigation
- Deep-dive into specific reference files as needed
- Cross-references help connect related content

---

## Maintenance

**When to Update**:
- Personas: User research reveals new pain points or segments
- Use Cases: New features enable new workflows
- Requirements: Technical capabilities expand or constraints change
- Value Props: Market positioning evolves
- Competitive Positioning: New competitors emerge or existing ones change
- Roadmap: Strategic priorities shift
- Chilean Strategy: Market data updates, expansion plans change

**Who Updates**:
- Business skill (primary owner)
- Executive skill (strategic changes)
- Marketing skill (positioning refinements)

**Where to Document Updates**:
- Append to `/ai/CHANGELOG.md` when reference files are updated
- Update version numbers and "Last Updated" dates in reference files

---

**Last Updated**: 2025-10-30
**Maintained By**: Business Skill
