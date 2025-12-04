# Product Roadmap

This document outlines GabeDA's evolution from current state (Python notebooks) to future state (full-stack SaaS platform), organized into 5 phases.

---

## Phase 1: Current State (2024-Q4) ✅

**Status**: Complete

**Target Users**: Technical analysts, data consultants

**Distribution**: GitHub, manual installation

### Deliverables

- ✅ 4 insight notebooks (business insights, product matrix, seasonal trends, margin optimization)
- ✅ Refactored `/src` architecture (17 modules, 6 packages)
- ✅ Test suite with 85%+ code coverage
- ✅ Architecture documentation
- ✅ Feature implementation guide
- ✅ Sample datasets (8 industries)

### Key Capabilities

- CSV data ingestion with validation
- Automated KPI calculation (revenue, margin, product performance)
- Advanced analytics (RFM, Pareto, forecasting, anomaly detection)
- Professional PNG visualizations at 150 DPI
- Reproducible analysis with timestamped outputs

### Success Metrics

- ✅ GitHub stars: 100+ (community interest)
- ✅ Notebook execution time: <2 min for 100K transactions
- ✅ Test coverage: 85%+
- ✅ Documentation completeness: 100%

---

## Phase 2: Packaging & Distribution (2025-Q1)

**Status**: Planned

**Target Users**: Same as Phase 1, but easier setup

**Distribution**: PyPI, Docker Hub

### Deliverables

- [ ] CLI tool (`gabeda analyze input.csv --output results/`)
- [ ] pip package (`pip install gabeda`)
- [ ] Docker container for containerized deployments
- [ ] Homebrew formula for Mac users
- [ ] Improved documentation for installation

### Key Capabilities

- One-command installation
- Command-line interface for automation
- Docker deployment for cloud/CI/CD
- Easier onboarding for new users

### Business Model

- Free open-source

### Success Metrics

- PyPI downloads: 1,000+ in first quarter
- Docker pulls: 500+
- Installation success rate: >90% (minimal support tickets)

---

## Phase 3: Web Dashboard MVP (2025-Q2-Q3)

**Status**: Planned

**Target Users**: Small business owners, non-technical managers

**Distribution**: Self-hosted or managed beta

### Deliverables

- [ ] Basic web UI (React/Vue frontend)
- [ ] Database backend (PostgreSQL)
- [ ] Authentication (email/password login)
- [ ] Dashboard with key KPIs
- [ ] CSV upload interface
- [ ] Automated analysis runs
- [ ] Basic alerting (email notifications)

### Key Capabilities

- Web-based access (no Python required)
- User accounts and data isolation
- Scheduled analysis runs
- Email reports and alerts
- Mobile-responsive design

### Business Model

- **Freemium**: Free self-hosted, $99/mo managed

### 🇨🇱 LATAM Launch (Chile Focus)

- [ ] Spanish localization (full UI, docs, support)
- [ ] CLP currency formatting
- [ ] Bsale/Nubox CSV export guides
- [ ] Chilean holiday calendar integration
- [ ] 50-100 pilot customers in Chile

### Success Metrics

- User signups: 1,000 (500 in Chile)
- Conversion rate: 10% free → paid (50 paying in Chile)
- Customer retention: 80%+ after 3 months
- Chilean pilot: 10-20 paying customers, 3+ case studies with CLP ROI

---

## Phase 4: SaaS Product (2025-Q4)

**Status**: Planned

**Target Users**: SMB to mid-market companies

**Distribution**: SaaS at gabeda.com

### Deliverables

- [ ] Multi-tenant SaaS architecture
- [ ] Billing integration (Stripe)
- [ ] Customer onboarding flow
- [ ] Expanded dashboard capabilities
- [ ] API for data ingestion
- [ ] Advanced alerting (Slack, SMS)
- [ ] User roles and permissions
- [ ] Export to PDF/Excel/PowerPoint

### Key Capabilities

- Fully managed SaaS (no installation)
- Multi-user teams with roles
- API integration with POS/ERP systems
- Real-time or near-real-time data refresh
- Custom report scheduling
- White-label branding options

### Business Model

**Pricing Tiers**:
- **Starter**: $99/month - 1 user, 100K transactions, basic dashboards
- **Professional**: $299/month - 5 users, 500K transactions, all features, API access
- **Business**: $999/month - 25 users, unlimited transactions, priority support, SSO

### 🇨🇱 LATAM Scale (Chile + Expansion)

- [ ] 500 Chilean customers (CLP $2.77M ARR = $2.8M USD)
- [ ] Full Spanish translation
- [ ] Bsale/Nubox/Defontana API integration
- [ ] SII tax filing period alignment (IVA 19%, Boleta/Factura split)
- [ ] USD/CLP dual-currency reporting
- [ ] Payment terms cashflow modeling (60-90 day terms)
- [ ] Chile expansion to Argentina/Colombia pilot

**Chilean Pricing Tiers**:
- **Básico**: CLP $19,990/month (~$25 USD) - 1 user, 100K transactions
- **Profesional**: CLP $49,990/month (~$65 USD) - 3 users, 500K transactions
- **Empresa**: CLP $99,990/month (~$125 USD) - 10 users, unlimited transactions

### Success Metrics

- User signups: 10,000 total (2,000 in Chile)
- Monthly recurring revenue (MRR): $50K global ($15K Chile)
- Customer retention: 90%+ after 6 months
- Net Promoter Score (NPS): 50+
- Chilean metrics: 500 customers, <10% churn, 40+ NPS

---

## Phase 5: Enterprise Features (2026+)

**Status**: Planned

**Target Users**: Enterprise data teams, BI consultancies

**Distribution**: SaaS + Enterprise license

### Deliverables

- [ ] SSO (SAML, LDAP, Okta)
- [ ] Advanced security (encryption, audit logs, compliance)
- [ ] White-labeling for consultancies
- [ ] Advanced API with webhooks
- [ ] Custom model builder (no-code feature engineering)
- [ ] Data warehouse integrations (Snowflake, Redshift, BigQuery)
- [ ] Enterprise support SLA
- [ ] Professional services for implementation

### Key Capabilities

- Enterprise-grade security and compliance
- Unlimited users and data
- Custom integrations
- Dedicated support team
- Training and certification programs

### Business Model

**Pricing**:
- **Enterprise**: $5K-20K/year contracts (per organization)
- **Consultancy License**: $20K-50K/year (unlimited client use)

### 🇨🇱 LATAM Regional Expansion

- [ ] Argentina launch (3x population of Chile)
- [ ] Colombia launch (60M people, growing digital economy)
- [ ] Peru launch (strong SMB sector)
- [ ] Mexico launch (largest LATAM market)
- [ ] Local tax/labor law adaptations per country
- [ ] Local POS system integrations per market
- [ ] Target: 5,000 LATAM customers by 2027 ($18M ARR)

### Success Metrics

- Enterprise customers: 50+
- Annual recurring revenue (ARR): $500K+
- Customer retention: 95%+ (enterprise churn very low)
- LATAM: 5,000 customers, $18M ARR by 2027

---

## Feature Evolution Timeline

| Feature | Phase 1 | Phase 2 | Phase 3 | Phase 4 | Phase 5 |
|---------|---------|---------|---------|---------|---------|
| **Data Input** | CSV | CSV | CSV + Upload | CSV + DB + API | All Sources |
| **Interface** | Notebooks | CLI + Notebooks | Web + Notebooks | Web + API | Web + API + Custom |
| **Users** | Single Analyst | Single Analyst | Multi-user | Teams | Enterprise |
| **Analytics** | Batch | Batch | Scheduled | Near Real-time | Real-time |
| **Visualizations** | PNG | PNG | Web + PNG | Interactive | Custom Branded |
| **Alerting** | Manual Review | CLI Output | Email | Email + Slack + SMS | Advanced Rules |
| **Security** | Local Files | Local Files | Basic Auth | RBAC | Enterprise SSO |
| **Deployment** | Local | PyPI + Docker | Self-host + Cloud | SaaS | SaaS + On-Prem |
| **Price** | Free | Free | $0-99/mo | $99-999/mo | $5K-50K/year |

---

## Strategic Priorities by Phase

### Phase 1-2: Prove Value
- Focus: Build best-in-class retail/e-commerce analytics
- Goal: Community adoption, validate problem-solution fit
- Metrics: GitHub stars, PyPI downloads, user testimonials

### Phase 3: Find Product-Market Fit
- Focus: Convert analysts to business users, nail UX
- Goal: 10% free → paid conversion, 80%+ retention
- Metrics: Paid customers, retention rate, NPS

### Phase 4: Scale Revenue
- Focus: Repeatable sales, channel expansion, LATAM growth
- Goal: $50K MRR, product-led growth funnel
- Metrics: MRR, CAC, LTV/CAC ratio, Chilean market share

### Phase 5: Enterprise & Expansion
- Focus: Move upmarket, regional expansion, partnerships
- Goal: $500K ARR, 5,000 LATAM customers
- Metrics: ARR, enterprise win rate, LATAM revenue

---

## De-Risking Strategy

### Key Risks & Mitigation

**Risk 1: Complexity Creep**
- Risk: Adding too many features makes product unusable for SMBs
- Mitigation: Always maintain "simple mode" (1-click analysis), progressive disclosure of advanced features

**Risk 2: Chilean Market Fit**
- Risk: Chilean SMBs don't adopt despite localization
- Mitigation: 50-100 pilot customers in Phase 3 before scaling, validate 250:1 ROI claims with real case studies

**Risk 3: Open-Source Cannibalization**
- Risk: Free self-hosted version prevents SaaS adoption
- Mitigation: Managed SaaS offers significant value (no DevOps, automatic updates, support, easier onboarding)

**Risk 4: Enterprise BI Competition**
- Risk: Tableau/PowerBI lower prices or add industry models
- Mitigation: Focus on underserved SMB market where we're 10x cheaper, faster to value

**Risk 5: Technical Debt in Migration**
- Risk: Current notebook architecture doesn't scale to SaaS
- Mitigation: Refactored `/src` architecture already supports both notebook and API modes, incremental migration

---

## Related Resources

- **Use Cases**: [use_cases.md](use_cases.md) - How users interact in each phase
- **Requirements**: [requirements.md](requirements.md) - Features by phase
- **Value Propositions**: [value_propositions.md](value_propositions.md) - Evolving value story
- **Chilean Strategy**: [chile_market_strategy.md](chile_market_strategy.md) - LATAM expansion details
