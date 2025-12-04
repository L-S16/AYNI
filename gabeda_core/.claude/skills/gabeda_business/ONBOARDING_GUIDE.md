# Business Skill - Onboarding Guide for New Users

**Welcome!** This guide will teach you everything you need to know about using the Business skill effectively.

---

## Table of Contents

1. [What is the Business Skill?](#what-is-the-business-skill)
2. [When Should I Use This Skill?](#when-should-i-use-this-skill)
3. [How Does It Work?](#how-does-it-work)
4. [Step-by-Step Workflows](#step-by-step-workflows)
5. [Real-World Examples](#real-world-examples)
6. [Common Mistakes to Avoid](#common-mistakes-to-avoid)
7. [Quick Reference Cheat Sheet](#quick-reference-cheat-sheet)

---

## What is the Business Skill?

The Business skill is your **strategic business analyst** that defines who will use GabeDA, why they'll use it, and what value it provides.

### Think of it as your Business Strategy Consultant

```
┌─────────────────────────────────────────────────────────────┐
│                      BUSINESS SKILL                          │
│                                                              │
│  👥 WHO             💡 WHY              📋 WHAT              │
│  • User personas   • Pain points      • Use cases          │
│  • Target markets  • Value props      • Requirements       │
│  • Customer types  • ROI analysis     • Features needed    │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### What It Does

- **Defines user personas** (who will use GabeDA? what are their pain points?)
- **Identifies use cases** (what problems does GabeDA solve?)
- **Calculates ROI** (what's the financial benefit? 250:1, 300:1, etc.)
- **Creates requirements** (what features are needed to solve user problems?)
- **Analyzes markets** (Chilean SMBs, LATAM expansion, etc.)
- **Competitive positioning** (GabeDA vs alternatives in business terms)

### What It Does NOT Do

❌ **Marketing content** (use **marketing** skill instead)
❌ **Technical implementation** (use **architect** skill instead)
❌ **Visual design** (use **ux-design** skill instead)
❌ **Data analysis** (use **insights** skill instead)

---

## When Should I Use This Skill?

### Decision Tree: Do I Need Business Skill?

```
START: What do you need?
│
├─ "Who will use this product?"
│   └─ ✅ USE BUSINESS SKILL (user personas)
│
├─ "What problems does this solve?"
│   └─ ✅ USE BUSINESS SKILL (use cases, pain points)
│
├─ "What's the ROI/business case?"
│   └─ ✅ USE BUSINESS SKILL (ROI analysis)
│
├─ "What features should we build?"
│   └─ ✅ USE BUSINESS SKILL (requirements definition)
│
├─ "How do I write marketing copy?"
│   └─ ❌ USE MARKETING SKILL (content creation)
│
├─ "How do I implement this feature?"
│   └─ ❌ USE ARCHITECT SKILL (technical implementation)
│
└─ "How do I design the UI?"
    └─ ❌ USE UX-DESIGN SKILL (visual design)
```

### Use Business Skill When You Need:

| Task | Example |
|------|---------|
| **👥 User Research** | "Who are our target users?" |
| **💡 Problem Definition** | "What pain points does GabeDA solve?" |
| **📊 ROI Analysis** | "What's the financial benefit for users?" |
| **📋 Requirements** | "What features do operations managers need?" |
| **🌎 Market Analysis** | "Should we expand to Chile?" |
| **🏆 Competitive Analysis** | "Why choose GabeDA over Excel (business perspective)?" |
| **🎯 Use Case Definition** | "What are the top 5 ways users will use GabeDA?" |

---

## How Does It Work?

### The Business Skill Process

```
┌──────────────────────────────────────────────────────────────┐
│                  HOW BUSINESS SKILL WORKS                     │
└──────────────────────────────────────────────────────────────┘

   INPUT                    PROCESS                   OUTPUT
   ─────                    ───────                   ──────

1. YOU ASK              → Business skill          → USER
   "Who are our           analyzes:                  INSIGHTS
   users?"                • Job roles
                         • Workflows                ✓ 8 detailed personas
                         • Pain points              ✓ Pain points
                                                    ✓ Goals & needs

2. YOU REQUEST          → Business skill          → BUSINESS
   "What's the ROI?"      calculates:                CASE
                         • Time saved
                         • Cost avoided             ✓ ROI: 250:1 ratio
                         • Revenue gained           ✓ Payback: 2 weeks
                                                    ✓ 10 hrs/week saved

3. YOU NEED             → Business skill          → PRODUCT
   "What features?"       references:                ROADMAP
                         • User needs
                         • Use cases                ✓ 15 requirements
                         • Competitive gaps         ✓ 5-phase roadmap
                                                    ✓ Priority ranking
```

### Behind the Scenes: What Happens

When you invoke the business skill:

1. **Loads core Skill.md** (380 lines)
2. **References relevant bundled resources:**
   - `references/personas/` (8 detailed user profiles)
   - `use_cases.md` (10 use cases: 5 current, 5 future)
   - `requirements.md` (15 business requirements)
   - `chile_market_strategy.md` (LATAM market analysis)
3. **Analyzes** your question through business lens
4. **Delivers** strategic insights backed by user research

**Result:** Clear business strategy grounded in real user needs.

---

## Step-by-Step Workflows

### Workflow 1: Create User Persona

**When to use:** Need to understand who will use GabeDA and what their needs are

```
┌─────────────────────────────────────────────────────────────┐
│  WORKFLOW: CREATE USER PERSONA                               │
└─────────────────────────────────────────────────────────────┘

STEP 1: Identify user type
   └─ Say: "Create a persona for operations managers who would
           use GabeDA"

STEP 2: Business skill analyzes
   ├─ Reviews personas/ folder for similar profiles
   ├─ Considers role, industry, company size
   ├─ Identifies pain points and workflows
   └─ Defines goals and success metrics

STEP 3: You receive DETAILED PERSONA

   ┌─────────────────────────────────────────────────────┐
   │ PERSONA: Maria Rodriguez - Operations Manager       │
   ├─────────────────────────────────────────────────────┤
   │ DEMOGRAPHICS                                        │
   │ • Role: Operations Manager                          │
   │ • Company: Auto parts distributor (20 employees)    │
   │ • Location: Santiago, Chile                         │
   │ • Age: 35-45, 8+ years experience                   │
   │                                                     │
   │ DAILY WORKFLOW                                      │
   │ 8am:  Check inventory levels (Excel)                │
   │ 9am:  Review yesterday's sales (manual reports)     │
   │ 10am: Supplier calls (order replenishment)          │
   │ 2pm:  Fire-fighting (stockouts, rush orders)        │
   │ 5pm:  Try to analyze trends (if time permits)       │
   │                                                     │
   │ PAIN POINTS (Before GabeDA)                         │
   │ 🔴 Inventory waste: $5K/month in dead stock        │
   │ 🔴 Stockouts: Losing customers to competitors       │
   │ 🔴 Manual reporting: 10 hours/week on Excel         │
   │ 🔴 Reactive: No time to spot trends early           │
   │                                                     │
   │ GOALS                                               │
   │ ✅ Reduce dead stock by 30%                         │
   │ ✅ Eliminate stockouts (<5% rate)                   │
   │ ✅ Automate reporting (save 8 hours/week)           │
   │ ✅ Proactive: Spot trends before they're problems   │
   │                                                     │
   │ VALUE GABEDA DELIVERS                               │
   │ • Automated inventory alerts (dead stock, reorder)  │
   │ • 1-click reports (no more Excel hell)              │
   │ • Predictive insights (know what to order)          │
   │ • ROI: 285:1 (saves 8 hrs/week @ $50/hr)           │
   │                                                     │
   │ DECISION CRITERIA                                   │
   │ 1. Easy setup (no IT department)                    │
   │ 2. Spanish language support                         │
   │ 3. Affordable (<$100/month)                         │
   │ 4. Fast time to value (<1 week)                     │
   │                                                     │
   │ QUOTE                                               │
   │ "I don't need fancy dashboards. I need to know      │
   │  what to order today so I don't run out tomorrow."  │
   └─────────────────────────────────────────────────────┘

STEP 4: Next actions
   ├─ Use "marketing" skill to create messaging for this persona
   ├─ Use "architect" skill to prioritize features for this user
   └─ Use "ux-design" skill to design dashboard for this workflow
```

**Time to complete:** 15-20 minutes for detailed persona

---

### Workflow 2: Define Use Case

**When to use:** Need to articulate how users will use GabeDA to solve problems

```
┌─────────────────────────────────────────────────────────────┐
│  WORKFLOW: DEFINE USE CASE                                   │
└─────────────────────────────────────────────────────────────┘

STEP 1: Identify problem to solve
   └─ Say: "Define a use case for inventory optimization
           using GabeDA"

STEP 2: Business skill structures
   ├─ Reviews use_cases.md for template
   ├─ Identifies user (operations manager)
   ├─ Maps current workflow (manual, error-prone)
   ├─ Defines GabeDA workflow (automated, proactive)
   └─ Calculates value (time saved, cost avoided)

STEP 3: You receive STRUCTURED USE CASE

   ┌─────────────────────────────────────────────────────┐
   │ USE CASE: Inventory Optimization                    │
   ├─────────────────────────────────────────────────────┤
   │ USER PERSONA                                        │
   │ • Operations Manager (Maria Rodriguez)             │
   │ • Auto parts distributor (20 employees)             │
   │                                                     │
   │ PROBLEM STATEMENT                                   │
   │ Maria spends 10 hours/week manually analyzing       │
   │ inventory in Excel, yet still experiences:          │
   │ • $5K/month dead stock waste                        │
   │ • 15% stockout rate (losing customers)              │
   │ • No early warning system for trends                │
   │                                                     │
   │ CURRENT WORKFLOW (Without GabeDA)                   │
   │ 1. Export sales data from POS → Excel              │
   │ 2. Manually pivot tables and charts (2 hours)      │
   │ 3. Identify slow movers (guesswork)                 │
   │ 4. Check stock levels vs. sales trends              │
   │ 5. Create reorder list (often too late)            │
   │ 6. Repeat weekly (reactive, error-prone)           │
   │                                                     │
   │ NEW WORKFLOW (With GabeDA)                          │
   │ 1. Upload POS transaction file (1-time setup)      │
   │ 2. GabeDA auto-analyzes inventory health           │
   │ 3. Receive alerts:                                  │
   │    • Dead stock list (products not sold 30+ days)  │
   │    • Reorder recommendations (predictive)           │
   │    • Fast movers trending up (order more)          │
   │ 4. Review dashboard (10 minutes vs 10 hours)       │
   │ 5. Make data-driven decisions                       │
   │                                                     │
   │ VALUE DELIVERED                                     │
   │ • Time Savings: 9.5 hours/week (10 → 0.5 hours)    │
   │ • Cost Reduction: $3K/month (dead stock -60%)       │
   │ • Revenue Protection: $2K/month (stockouts -80%)    │
   │ • Proactive: Spot trends 2-3 weeks earlier          │
   │                                                     │
   │ ROI CALCULATION                                     │
   │ Cost: $45/month (GabeDA Pro plan)                   │
   │ Benefit:                                            │
   │   • Time saved: 9.5 hrs/week × $50/hr = $1,900/mo  │
   │   • Dead stock avoided: $3,000/mo                   │
   │   • Revenue protected: $2,000/mo                    │
   │ Total Benefit: $6,900/month                         │
   │ ROI: 153:1 ratio (15,300% return)                   │
   │ Payback: 1 week                                     │
   │                                                     │
   │ SUCCESS METRICS                                     │
   │ • Dead stock reduction: 30% → 60%                   │
   │ • Stockout rate: 15% → 3%                           │
   │ • Time on reporting: 10 hrs/week → 30 min/week     │
   │ • Customer satisfaction: +25% (fewer stockouts)     │
   └─────────────────────────────────────────────────────┘

STEP 4: Next actions
   ├─ Use "architect" skill to design inventory optimization feature
   ├─ Use "marketing" skill to create case study from this use case
   └─ Use "insights" skill to build inventory health dashboard
```

**Time to complete:** 30-40 minutes for complete use case

---

### Workflow 3: Calculate ROI / Business Case

**When to use:** Need to justify GabeDA investment to stakeholders

```
┌─────────────────────────────────────────────────────────────┐
│  WORKFLOW: CALCULATE ROI / BUSINESS CASE                     │
└─────────────────────────────────────────────────────────────┘

STEP 1: Define scenario
   └─ Say: "Calculate the ROI for a Chilean small business owner
           using GabeDA for business intelligence"

STEP 2: Business skill calculates
   ├─ Reviews chile_market_strategy.md for local context
   ├─ Identifies costs (time, manual errors, opportunity cost)
   ├─ Quantifies benefits (time saved, cost avoided, revenue gained)
   └─ Computes ROI ratio and payback period

STEP 3: You receive DETAILED ROI ANALYSIS

   ┌─────────────────────────────────────────────────────┐
   │ ROI ANALYSIS: Chilean Small Business Owner          │
   ├─────────────────────────────────────────────────────┤
   │ BUSINESS PROFILE                                    │
   │ • Type: Retail (café, bookstore, auto parts)       │
   │ • Size: 5-20 employees                              │
   │ • Monthly Revenue: CLP $10M-$50M ($12K-$60K USD)    │
   │ • Owner: Does own accounting/analysis               │
   │                                                     │
   │ CURRENT STATE COSTS (Monthly)                       │
   │ 1. Time Cost                                        │
   │    • 10 hours/week on manual analysis               │
   │    • Owner's time @ CLP $25,000/hour                │
   │    • Cost: CLP $1,000,000/month ($1,200 USD)        │
   │                                                     │
   │ 2. Error Cost                                       │
   │    • Manual errors in Excel                         │
   │    • Missed trends, bad decisions                   │
   │    • Estimated: CLP $500,000/month ($600 USD)       │
   │                                                     │
   │ 3. Opportunity Cost                                 │
   │    • Owner time NOT spent on growth                 │
   │    • Estimated: CLP $1,500,000/month ($1,800 USD)   │
   │                                                     │
   │ TOTAL CURRENT COST: CLP $3M/month ($3,600 USD/mo)   │
   │                                                     │
   │ GABEDA INVESTMENT                                   │
   │ • Plan: Pro (CLP $12,000/month = $15 USD/month)     │
   │ • Setup: 1 hour (included in first month)           │
   │                                                     │
   │ BENEFITS WITH GABEDA (Monthly)                      │
   │ 1. Time Savings                                     │
   │    • Reduce analysis time: 10 hrs/week → 1 hr/week  │
   │    • Savings: 9 hrs/week × 4 weeks = 36 hrs/month   │
   │    • Value: 36 hrs × CLP $25K = CLP $900,000/month  │
   │                                                     │
   │ 2. Error Reduction                                  │
   │    • Automated calculations (no manual errors)      │
   │    • Better decisions with AI insights              │
   │    • Value: CLP $500,000/month                      │
   │                                                     │
   │ 3. Opportunity Gain                                 │
   │    • Owner time freed for growth activities         │
   │    • 9 hours/week for customer engagement, strategy │
   │    • Value: CLP $1,500,000/month                    │
   │                                                     │
   │ TOTAL BENEFIT: CLP $2,900,000/month ($3,480 USD/mo) │
   │                                                     │
   │ ROI CALCULATION                                     │
   │ Net Benefit: CLP $2,900,000 - CLP $12,000          │
   │            = CLP $2,888,000/month                   │
   │                                                     │
   │ ROI Ratio: 2,888,000 ÷ 12,000 = 240:1              │
   │                                                     │
   │ ROI Percentage: 24,000% per month                   │
   │                                                     │
   │ Payback Period: 0.4% of month = 3 hours            │
   │                (breaks even after 3 hours!)         │
   │                                                     │
   │ ANNUAL VALUE                                        │
   │ • Annual Cost: CLP $144,000 ($173 USD)              │
   │ • Annual Benefit: CLP $34.7M ($41,600 USD)          │
   │ • Net Annual Value: CLP $34.5M ($41,427 USD)        │
   │                                                     │
   │ DECISION FACTORS                                    │
   │ ✅ Affordable: CLP $12K/month (0.12% of revenue)    │
   │ ✅ Fast ROI: Pays for itself in 3 hours             │
   │ ✅ Low Risk: No long-term contract                  │
   │ ✅ High Impact: 240:1 return ratio                  │
   └─────────────────────────────────────────────────────┘

STEP 4: Use this analysis
   ├─ Present to stakeholders (executive team, investors)
   ├─ Use "marketing" skill to create sales collateral from ROI
   └─ Update pricing strategy based on value delivered
```

**Time to complete:** 20-30 minutes for full ROI analysis

---

## Real-World Examples

### Example 1: "Who Should Use GabeDA?"

**Your Request:**
```
"Help me identify the primary target user for GabeDA"
```

**What Business Skill Does:**
1. Reviews all 8 personas in `references/personas/`
2. Analyzes market size, pain severity, willingness to pay
3. Considers GabeDA's core capabilities vs. persona needs
4. Ranks personas by strategic fit

**Output You Receive:**

```
PRIMARY TARGET USER: Small Business Owner (Chilean SMB)

WHY THIS PERSONA?
✅ Largest market segment (500K+ SMBs in Chile)
✅ Highest pain (10+ hours/week on manual analysis)
✅ Clear ROI (250:1 ratio, saves $1,500/month)
✅ Easy to reach (social media, partnerships)
✅ Fast decision (owner = buyer, no procurement)

PROFILE:
• Role: Owner/Operator
• Company: 5-20 employees (retail, services)
• Current: Manual Excel analysis
• Pain: No time, no insights, reactive decisions
• Need: Automated insights in <1 hour/month

SECONDARY TARGETS (Later):
2. Operations Manager (once product-market fit proven)
3. Business Analyst (enterprise expansion)
4. Finance Manager (upsell opportunity)

FOCUS RECOMMENDATION:
"Build for Small Business Owners first. Nail this persona
before expanding to adjacent users."
```

**Time:** 10 minutes

---

### Example 2: "What Features Do We Need?"

**Your Request:**
```
"What are the must-have features for operations managers?"
```

**What Business Skill Does:**
1. Reviews `personas/operations_manager.md` for pain points
2. References `use_cases.md` for inventory optimization scenario
3. Maps pain points → feature requirements
4. Prioritizes by impact and feasibility

**Output You Receive:**

```
MUST-HAVE FEATURES FOR OPERATIONS MANAGERS

PERSONA: Operations Manager (Maria Rodriguez)
KEY PAIN: Inventory waste ($5K/month) + Stockouts (15% rate)

┌──────────────────────────────────────────────────────┐
│ FEATURE REQUIREMENTS (Prioritized)                   │
├──────────────────────────────────────────────────────┤
│ P0 (Critical - MVP)                                  │
│ FR-01: Dead Stock Detection                          │
│   • Alert: Products not sold in 30+ days            │
│   • Impact: Prevent $3K/month waste                  │
│   • User Story: "As an operations manager, I want    │
│     to see which products haven't sold in 30 days    │
│     so I can discount or return them before they     │
│     become total loss."                              │
│                                                      │
│ FR-02: Reorder Recommendations                       │
│   • Alert: Low stock items + predicted stockout date │
│   • Impact: Reduce stockouts 80% (15% → 3%)         │
│   • User Story: "As an operations manager, I want    │
│     reorder recommendations based on sales trends    │
│     so I never run out of popular items."            │
│                                                      │
│ FR-03: Inventory Health Dashboard                    │
│   • Visual: Traffic light (red/yellow/green)        │
│   • Metrics: Stock level, days of inventory, turn   │
│   • Impact: Save 9.5 hours/week on analysis         │
│                                                      │
│ P1 (Important - Post-MVP)                            │
│ FR-04: Predictive Reordering (AI)                    │
│   • Predict: Sales trends 2-3 weeks ahead           │
│   • Impact: Proactive vs reactive                    │
│                                                      │
│ FR-05: Supplier Integration                          │
│   • Auto-send: Purchase orders to suppliers          │
│   • Impact: Save 2 hours/week on manual POs         │
│                                                      │
│ P2 (Nice-to-Have - Future)                          │
│ FR-06: Multi-location Inventory                      │
│   • Track: Inventory across warehouse + retail      │
│   • Impact: Optimize stock placement                 │
└──────────────────────────────────────────────────────┘

RATIONALE:
Start with FR-01, FR-02, FR-03 (dead stock + reorder + dashboard)
→ These 3 features solve 80% of operations manager pain
→ ROI: 285:1 with just these 3 features

NEXT STEPS:
1. Use "architect" skill to design FR-01, FR-02, FR-03
2. Use "insights" skill to build inventory health dashboard
3. Validate with 3 operations managers before building FR-04+
```

**Time:** 25 minutes

---

### Example 3: "Should We Enter Chile Market?"

**Your Request:**
```
"Analyze the Chilean market opportunity for GabeDA"
```

**What Business Skill Does:**
1. Reviews `chile_market_strategy.md` for market research
2. Analyzes market size, competition, localization needs
3. Calculates TAM/SAM/SOM
4. Provides go/no-go recommendation

**Output You Receive:**

```
CHILE MARKET ANALYSIS

┌──────────────────────────────────────────────────────┐
│ MARKET OPPORTUNITY                                   │
├──────────────────────────────────────────────────────┤
│ Total Addressable Market (TAM)                       │
│ • 500,000 SMBs in Chile                              │
│ • Average revenue: $15/month/business                │
│ • TAM: $7.5M/month = $90M/year                       │
│                                                      │
│ Serviceable Available Market (SAM)                   │
│ • 50,000 SMBs with digital presence                  │
│ • SAM: $750K/month = $9M/year                        │
│                                                      │
│ Serviceable Obtainable Market (SOM - Year 1)         │
│ • 500 customers (1% of SAM)                          │
│ • SOM: $7.5K/month = $90K/year                       │
│                                                      │
│ COMPETITIVE LANDSCAPE                                │
│ • Excel: 90% market (manual, time-consuming)         │
│ • Tableau/Power BI: <5% (too complex, expensive)     │
│ • Local tools: <5% (limited features)                │
│ • GabeDA: Blue ocean (automated + affordable)        │
│                                                      │
│ LOCALIZATION NEEDS                                   │
│ ✅ Spanish language (critical)                       │
│ ✅ CLP currency formatting (critical)                │
│ ✅ Chilean accounting standards (important)          │
│ ✅ Local payment methods (Webpay, Transbank)         │
│                                                      │
│ VALUE PROPOSITION FOR CHILE                          │
│ "GabeDA is the first affordable, automated BI tool   │
│  designed for Chilean SMBs. No data scientist,       │
│  no complex setup, no Excel hell."                   │
│                                                      │
│ ROI FOR CHILEAN SMBs                                 │
│ • Average ROI: 250:1 ratio                           │
│ • Payback: 3 hours (breaks even first day)           │
│ • Time savings: 10 hrs/week → 1 hr/week              │
│                                                      │
│ GO-TO-MARKET STRATEGY                                │
│ Phase 1: Santiago (capital, 40% of SMBs)             │
│ Phase 2: Valparaíso, Concepción (next 20%)           │
│ Phase 3: Regional expansion                          │
│                                                      │
│ RECOMMENDATION: ✅ GO                                 │
│                                                      │
│ Reasoning:                                           │
│ 1. Large market (500K SMBs)                          │
│ 2. Weak competition (Excel not a real product)       │
│ 3. High ROI (250:1 = easy sell)                      │
│ 4. Manageable localization (Spanish + CLP)           │
│ 5. Digital infrastructure ready (4G/5G, banking)     │
│                                                      │
│ RISKS TO MITIGATE                                    │
│ 🔴 Payment processing (integrate Webpay/Transbank)   │
│ 🟡 Customer support (need Spanish-speaking team)     │
│ 🟡 Sales channels (build partnerships with consultants)│
└──────────────────────────────────────────────────────┘

NEXT STEPS:
1. Use "marketing" skill to create Chilean go-to-market plan
2. Use "architect" skill to implement CLP currency + Spanish
3. Use "business" skill to find local partners (accountants)
4. Pilot with 10 Santiago SMBs before full launch
```

**Time:** 40 minutes

---

## Common Mistakes to Avoid

### ❌ Mistake 1: Using Business Skill for Marketing Content

**Wrong:**
```
"Write a landing page for GabeDA"
```

**Why it's wrong:** Business skill defines strategy, not content

**Right approach:**
```
1. Use "business" skill: "Define value proposition for SMB owners"
2. Use "marketing" skill: "Write landing page using this value prop"
```

---

### ❌ Mistake 2: Confusing Personas with Audiences

**Wrong:**
```
"Create a persona for 'Chilean SMBs'"
```

**Why it's wrong:** Too broad. Personas are specific individuals.

**Right approach:**
```
"Create a persona for a Chilean small business owner who
currently uses Excel for inventory management"

This gives:
✓ Role (owner)
✓ Location (Chile)
✓ Current state (Excel user)
✓ Problem context (inventory)
```

---

### ❌ Mistake 3: Skipping ROI Validation

**Wrong:**
```
Assume features are valuable → Build them → Hope users adopt
```

**Why it's wrong:** Waste time building features users don't need

**Right approach:**
```
1. Use "business" skill: "Calculate ROI for inventory optimization"
2. Validate ROI with 3-5 target users
3. If ROI > 50:1 → Build feature
4. If ROI < 10:1 → Reconsider or reprioritize
```

---

### ❌ Mistake 4: Not Connecting Use Cases to Features

**Wrong:**
```
"We need a dashboard" (vague requirement)
```

**Why it's wrong:** No clear value or user need articulated

**Right approach:**
```
"Use Case: Operations managers need to identify dead stock daily
→ Feature: Inventory health dashboard with 30-day no-sale alert
→ Value: Prevents $3K/month in inventory waste
→ ROI: 285:1 ratio"
```

---

## Quick Reference Cheat Sheet

### When to Use Business Skill

| YOU WANT | USE BUSINESS SKILL | EXAMPLE |
|----------|-------------------|---------|
| 👥 Define users | ✅ YES | "Who are our target users?" |
| 💡 Identify problems | ✅ YES | "What pain points does GabeDA solve?" |
| 📊 Calculate ROI | ✅ YES | "What's the business case?" |
| 📋 Define requirements | ✅ YES | "What features do we need?" |
| 🌎 Analyze markets | ✅ YES | "Should we enter Chile?" |
| 🏆 Competitive analysis | ✅ YES | "Why choose GabeDA vs Excel?" |
| 💬 Write marketing copy | ❌ NO | Use **marketing** skill |
| 🎨 Design UI | ❌ NO | Use **ux-design** skill |
| 💻 Implement feature | ❌ NO | Use **architect** skill |
| 📈 Analyze data | ❌ NO | Use **insights** skill |

---

### User Personas Available

| PERSONA | ROLE | KEY PAIN | ROI RATIO | LOCATION |
|---------|------|----------|-----------|----------|
| **Small Business Owner** | Owner/Operator | No time for analysis | 250:1 | `personas/small_business_owner.md` |
| **Operations Manager** | Inventory/supply chain | Dead stock, stockouts | 285:1 | `personas/operations_manager.md` |
| **Business Analyst** | Corporate analyst | Manual reporting | 300:1 | `personas/business_analyst.md` |
| **Executive (C-Level)** | CEO/COO | No visibility to KPIs | 170:1 | `personas/executive_c_level.md` |
| **Finance Manager/CFO** | Financial planning | Budget variance | 210:1 | `personas/finance_manager_cfo.md` |
| **Sales Manager** | Sales team lead | Pipeline visibility | 185:1 | `personas/sales_manager.md` |
| **Marketing Manager** | Marketing team lead | Campaign ROI unclear | 195:1 | `personas/marketing_manager.md` |
| **IT Manager** | Data infrastructure | Legacy data silos | 150:1 | `personas/it_manager_data_engineer.md` |

---

### Key Resources Inside Business Skill

| RESOURCE | WHAT'S INSIDE | WHEN TO REFERENCE |
|----------|---------------|-------------------|
| **personas/** (8 files) | Detailed user profiles | Defining target users |
| **use_cases.md** | 10 use cases (5 current, 5 future) | Articulating how GabeDA solves problems |
| **requirements.md** | 15 business requirements (FR + NFR) | Defining what to build |
| **value_propositions.md** | Persona-specific value props | Communicating benefits |
| **competitive_positioning.md** | 11-dimension comparison matrix | Positioning vs alternatives |
| **roadmap.md** | 5-phase product roadmap | Planning feature priorities |
| **chile_market_strategy.md** | Chilean market analysis + ROI examples | LATAM expansion planning |
| **README.md** | Navigation guide with 60+ cross-references | Finding related content |

---

### Quick Command Examples

**User Research:**
```
"Create a persona for operations managers"
"What are the pain points for Chilean SMB owners?"
"Who is the primary target user for GabeDA?"
```

**Use Case Definition:**
```
"Define a use case for inventory optimization"
"How would a business analyst use GabeDA daily?"
"What problems does GabeDA solve for finance managers?"
```

**ROI Analysis:**
```
"Calculate the ROI for a Chilean small business owner"
"What's the payback period for GabeDA Pro?"
"How much time does GabeDA save per week?"
```

**Requirements:**
```
"What features do operations managers need most?"
"Prioritize requirements for MVP"
"What are the non-functional requirements?"
```

**Market Analysis:**
```
"Should we expand to Chile?"
"What's the market size for GabeDA in LATAM?"
"Who are our competitors in the Chilean market?"
```

**Competitive Analysis:**
```
"Why choose GabeDA over Excel?"
"How does GabeDA compare to Tableau (business perspective)?"
"What are our key differentiators vs Power BI?"
```

---

## Visual Summary

```
┌──────────────────────────────────────────────────────────────────┐
│                   BUSINESS SKILL AT A GLANCE                      │
└──────────────────────────────────────────────────────────────────┘

WHAT IT DOES                          WHAT IT DOESN'T DO
─────────────                         ──────────────────
✓ Define user personas                ✗ Write marketing content (marketing)
✓ Identify use cases                  ✗ Design UI/UX (ux-design)
✓ Calculate ROI                       ✗ Implement features (architect)
✓ Create requirements                 ✗ Analyze data (insights)
✓ Analyze markets
✓ Competitive positioning (business)

                         WHEN TO USE
                         ───────────
                    ┌─────────────────┐
                    │   Need to know  │
                    │   WHO, WHY, or  │
                    │   WHAT?         │
                    └────────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
         Who will        What's the     What should
         use it?         value?         we build?
         ↓               ↓              ↓
     ✅ USE           ✅ USE          ✅ USE
     BUSINESS        BUSINESS       BUSINESS
     SKILL           SKILL          SKILL
     (personas)      (ROI)          (requirements)

                         OUTPUTS
                         ───────
     👥 User personas        📊 ROI analyses
     💡 Use cases            📋 Requirements
     🌎 Market analyses      🏆 Competitive positioning
     🎯 Value propositions   🗺️ Product roadmaps
```

---

**Ready to start?** Invoke the business skill and say: "Help me define the target user for [your project]"
