# UI Routing and Screen Layout Map

This document defines the routing structure and screen layouts for the UrbanHive integrated real estate ecosystem. All routing follows consistent patterns across public website, desktop app, finance subsystem, and admin console.

## Shared Navigation Patterns

### Global Navigation Structure
```
├── Public Website
│   ├── Landing Page (/)
│   ├── Listings (/listings)
│   ├── Projects (/projects)
│   ├── About (/about)
│   └── Contact (/contact)
├── Desktop App
│   ├── Dashboard (/dashboard)
│   ├── Projects (/projects)
│   ├── Listings (/listings)
│   ├── Deals (/deals)
│   ├── Finance (/finance)
│   └── Settings (/settings)
├── Finance Subsystem
│   ├── Dashboard (/finance)
│   ├── Journals (/finance/journals)
│   ├── Reports (/finance/reports)
│   └── Settings (/finance/settings)
└── Admin Console
    ├── System Health (/admin/health)
    ├── User Management (/admin/users)
    ├── Approvals (/admin/approvals)
    └── Audit (/admin/audit)
```

### Breadcrumb Navigation
All detail pages include breadcrumb navigation:
- `/projects/{id}` → Projects > {Project Name}
- `/projects/{id}/plots/{plot_id}` → Projects > {Project Name} > Plot {number}
- `/listings/{id}` → Listings > {Listing Title}

### Deep Linking Support
- Public URLs: `https://urbanhive.com/listing/{public_id}`
- Internal URLs: `desktop://deal/{deal_id}`
- Cross-system navigation preserves context

## Public Website Routing

### Core Routes
```
GET  /                          → LandingPage
GET  /listings                  → ListingsPage (with filters/map)
GET  /listings/{public_id}      → ListingDetailPage
GET  /projects                  → ProjectsPage
GET  /projects/{slug}           → ProjectDetailPage
GET  /search                    → SearchResultsPage
GET  /about                     → AboutPage
GET  /contact                   → ContactPage
GET  /privacy                   → PrivacyPage
GET  /terms                     → TermsPage
```

### User-Specific Routes (Authenticated)
```
GET  /dashboard                 → UserDashboardPage
GET  /favorites                 → FavoriteListingsPage
GET  /saved-searches            → SavedSearchesPage
GET  /inquiries                 → UserInquiriesPage
GET  /profile                   → UserProfilePage
```

### Dynamic Routes
```
GET  /counties/{county}         → CountyListingsPage
GET  /counties/{county}/{subcounty} → SubCountyListingsPage
GET  /projects/{slug}/plots     → ProjectPlotsPage
```

### Screen Layout Templates

#### Landing Page Layout
```
┌─────────────────────────────────────────────────────────┐
│ [Header with Navigation]                                │
├─────────────────────────────────────────────────────────┤
│ [Hero Section - Search Bar + Featured Listings]         │
├─────────────────────────────────────────────────────────┤
│ [Popular Counties Grid]                                 │
├─────────────────────────────────────────────────────────┤
│ [Featured Projects Carousel]                            │
├─────────────────────────────────────────────────────────┤
│ [Demand Ranking - Trending Listings]                    │
├─────────────────────────────────────────────────────────┤
│ [Call-to-Action Section]                                │
├─────────────────────────────────────────────────────────┤
│ [Footer with Links]                                     │
└─────────────────────────────────────────────────────────┘
```

#### Listings Page Layout
```
┌─────────────────────────────────────────────────────────┐
│ [Header] [Search Bar] [View Toggle: List|Map]           │
├─────────────────────┬───────────────────────────────────┤
│ [Filters Sidebar]   │ [Results Grid/List]               │
│ • County            │ [Sort: Price, Date, Size]         │
│ • Price Range       │ [Pagination]                      │
│ • Size Range        │                                   │
│ • Property Type     │                                   │
│ • Amenities         │                                   │
│ • Payment Plans     │                                   │
│ [Apply Filters]     │                                   │
└─────────────────────┴───────────────────────────────────┘
```

#### Listing Detail Page Layout
```
┌─────────────────────────────────────────────────────────┐
│ [Breadcrumb] [Share] [Favorite] [Contact Agent]         │
├─────────────────────────────────────────────────────────┤
│ ┌─────────────────┬───────────────────────────────────┐ │
│ │ [Image Gallery] │ [Property Details]                 │ │
│ │                 │ • Price: KES 8,000,000             │ │
│ │                 │ • Size: 0.5 acres                  │ │
│ │                 │ • Location: Karen, Nairobi         │ │
│ │                 │ • Status: Available                │ │
│ └─────────────────┴───────────────────────────────────┘ │
├─────────────────────────────────────────────────────────┤
│ ┌─────────────┬─────────────┬─────────────┬───────────┐ │
│ │ Overview    │ Location    │ Payment     │ Similar   │ │
│ │             │ & Amenities │ Plans       │ Listings  │ │
│ └─────────────┴─────────────┴─────────────┴───────────┘ │
├─────────────────────────────────────────────────────────┤
│ [Lead Capture Form]                                     │
├─────────────────────────────────────────────────────────┤
│ [Agent Contact Card]                                    │
└─────────────────────────────────────────────────────────┘
```

## Desktop Application Routing

### Main Application Routes
```
GET  /dashboard                 → DashboardPage
GET  /projects                  → ProjectsListPage
GET  /projects/new              → ProjectCreatePage
GET  /projects/{id}             → ProjectDetailPage
GET  /projects/{id}/edit        → ProjectEditPage
GET  /listings                  → ListingsListPage
GET  /listings/new              → ListingCreatePage
GET  /listings/{id}             → ListingDetailPage
GET  /listings/{id}/edit        → ListingEditPage
GET  /deals                     → DealsListPage
GET  /deals/new                 → DealCreatePage
GET  /deals/{id}                → DealDetailPage
GET  /deals/{id}/edit           → DealEditPage
GET  /finance                   → FinanceDashboardPage
GET  /contacts                  → ContactsListPage
GET  /field                     → FieldOperationsPage
GET  /settings                  → SettingsPage
```

### Nested Routes
```
Projects:
├── /projects/{id}/overview      → ProjectOverviewTab
├── /projects/{id}/plots         → ProjectPlotsTab
├── /projects/{id}/listings      → ProjectListingsTab
├── /projects/{id}/deals         → ProjectDealsTab
├── /projects/{id}/finance       → ProjectFinanceTab
└── /projects/{id}/team          → ProjectTeamTab

Deals:
├── /deals/{id}/overview         → DealOverviewTab
├── /deals/{id}/payments         → DealPaymentsTab
├── /deals/{id}/documents        → DealDocumentsTab
├── /deals/{id}/timeline         → DealTimelineTab
└── /deals/{id}/communications   → DealCommunicationsTab

Finance:
├── /finance/journals            → JournalsListPage
├── /finance/journals/{id}       → JournalDetailPage
├── /finance/receipts            → ReceiptsListPage
├── /finance/reports             → ReportsListPage
├── /finance/reports/trial       → TrialBalanceReport
├── /finance/reports/pl           → ProfitLossReport
├── /finance/reports/balance     → BalanceSheetReport
└── /finance/settings            → FinanceSettingsPage
```

### Screen Layout Templates

#### Dashboard Layout
```
┌─────────────────────────────────────────────────────────┐
│ [App Header - User Menu, Notifications, Sync Status]    │
├─────────────────────────────────────────────────────────┤
│ ┌─────────────┬───────────────────────────────────────┐ │
│ │ Navigation  │ [Main Content Area]                     │ │
│ │ Sidebar     │                                         │ │
│ │ • 📊 Dash   │ ┌─────────────────────────────────────┐ │ │
│ │ • 🏠 Proj   │ │ Recent Activity                      │ │ │
│ │ • 📋 List   │ │ • New lead from John Doe            │ │ │
│ │ • 🤝 Deals  │ │ • Deal approved for Plot 45         │ │ │
│ │ • 💰 Fin    │ │ • Payment received                   │ │ │
│ │ • 👥 Cont   │ └─────────────────────────────────────┘ │ │
│ │ • 📍 Field  │                                         │ │ │
│ │ • ⚙️ Sett   │ ┌─────────────────────────────────────┐ │ │
│ └─────────────┘ │ Key Metrics                          │ │ │
│                 │ • Active Deals: 24                   │ │ │
│                 │ • Revenue this Month: KES 45M       │ │ │
│                 │ • Pending Payments: KES 12M         │ │ │
│                 └─────────────────────────────────────┘ │ │
└─────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

#### Project Detail Layout
```
┌─────────────────────────────────────────────────────────┐
│ [Breadcrumb: Projects > Riverside Estate] [Actions Menu] │
├─────────────────────────────────────────────────────────┤
│ ┌─────────────┬───────────────────────────────────────┐ │
│ │ Project     │ [Tab Content]                          │ │
│ │ Sidebar     │                                         │ │
│ │ Overview    │ ┌─────────────────────────────────────┐ │ │
│ │ Plots       │ │ Project Status: Active               │ │ │
│ │ Listings    │ │ Total Plots: 150 • Available: 45    │ │ │
│ │ Deals       │ │ Revenue Target: KES 1.2B            │ │ │
│ │ Finance     │ │ Recent Activity...                   │ │ │
│ │ Team        │ └─────────────────────────────────────┘ │ │
│ └─────────────┘                                         │ │
└─────────────────────────────────────────────────────────┘ │
```

#### Deal Detail Layout
```
┌─────────────────────────────────────────────────────────┐
│ [Breadcrumb] [Client: John Doe] [Status: Active] [Actions] │
├─────────────────────────────────────────────────────────┤
│ ┌─────────────┬───────────────────────────────────────┐ │
│ │ Deal Tabs   │ [Tab Content]                          │ │
│ │ Overview    │                                         │ │
│ │ Payments    │ ┌─────────────────────────────────────┐ │ │
│ │ Documents   │ │ Property: Plot 45, Riverside        │ │ │
│ │ Timeline    │ │ Price: KES 8,000,000                 │ │ │
│ │ Comm.       │ │ Balance Due: KES 6,000,000          │ │ │
│ └─────────────┘ │ Next Payment: Dec 15, 2024          │ │ │
│                 └─────────────────────────────────────┘ │ │
└─────────────────────────────────────────────────────────┘ │
```

## Finance Subsystem Routing

### Finance Routes
```
GET  /finance/dashboard          → FinanceDashboardPage
GET  /finance/journals           → JournalsListPage
GET  /finance/journals/new       → JournalCreatePage
GET  /finance/journals/{id}      → JournalDetailPage
GET  /finance/receipts           → ReceiptsListPage
GET  /finance/receipts/{id}      → ReceiptDetailPage
GET  /finance/invoices           → InvoicesListPage
GET  /finance/invoices/{id}      → InvoiceDetailPage
GET  /finance/accounts           → ChartOfAccountsPage
GET  /finance/accounts/{code}    → AccountDetailPage
GET  /finance/reports            → ReportsListPage
GET  /finance/reports/trial      → TrialBalancePage
GET  /finance/reports/profit     → ProfitLossPage
GET  /finance/reports/balance    → BalanceSheetPage
GET  /finance/reports/cashflow   → CashFlowPage
GET  /finance/reports/aged       → AgedReceivablesPage
GET  /finance/periods            → AccountingPeriodsPage
GET  /finance/reconciliations    → ReconciliationsPage
```

### Screen Layout Templates

#### Finance Dashboard Layout
```
┌─────────────────────────────────────────────────────────┐
│ [Finance Header] [Period: 2024-01] [Status: Open]        │
├─────────────────────────────────────────────────────────┤
│ ┌─────────────────┬─────────────────┬─────────────────┐ │
│ │ Trial Balance   │ │ Cash Position  │ │ Key Ratios    │ │
│ │ • Assets: 500M  │ │ • Cash: 50M    │ │ • ROA: 12%    │ │
│ │ • Liabilities:300│ │ • Bank: 200M  │ │ • ROE: 18%    │ │
│ │ • Equity: 200M  │ │ • M-Pesa: 5M   │ │               │ │
│ └─────────────────┴─────────────────┴─────────────────┘ │
├─────────────────────────────────────────────────────────┤
│ ┌─────────────────────────────────────────────────────┐ │
│ │ Recent Transactions                                 │ │
│ │ • Journal #1234 - Land Sale - KES 8M               │ │
│ │ • Receipt #5678 - M-Pesa Payment - KES 2M          │ │
│ │ • Journal #9012 - Commission Expense - KES 400K    │ │
│ └─────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

#### Journal Entry Layout
```
┌─────────────────────────────────────────────────────────┐
│ [Journal #1234] [Status: Draft] [Actions: Post|Delete]   │
├─────────────────────────────────────────────────────────┤
│ Reference Date: 2024-01-15 | Posting Date: 2024-01-15    │
│ Type: Sale | Source: Real Estate | Description: Land Sale│
├─────────────────────────────────────────────────────────┤
│ ┌─────────────────────────────────────────────────────┐ │
│ │ Account                  │ Debit      │ Credit      │ │
│ ├─────────────────────────────────────────────────────┤ │
│ │ 4110 Land Sales          │            │ 8,000,000   │ │
│ │ 1120 Accounts Receivable │ 8,000,000 │             │ │
│ ├─────────────────────────────────────────────────────┤ │
│ │ TOTAL                    │ 8,000,000 │ 8,000,000   │ │
│ └─────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────┤
│ [Approval Status] [Audit Trail] [Attachments]           │
└─────────────────────────────────────────────────────────┘
```

## Admin Console Routing

### Admin Routes
```
GET  /admin/dashboard            → AdminDashboardPage
GET  /admin/health               → SystemHealthPage
GET  /admin/users                → UserManagementPage
GET  /admin/users/{id}           → UserDetailPage
GET  /admin/roles                → RoleManagementPage
GET  /admin/permissions          → PermissionManagementPage
GET  /admin/approvals            → ApprovalsQueuePage
GET  /admin/approvals/{id}       → ApprovalDetailPage
GET  /admin/audit                → AuditDashboardPage
GET  /admin/audit/events         → AuditEventsPage
GET  /admin/integrations         → IntegrationStatusPage
GET  /admin/backups              → BackupManagementPage
GET  /admin/security             → SecuritySettingsPage
```

### Screen Layout Templates

#### Admin Dashboard Layout
```
┌─────────────────────────────────────────────────────────┐
│ [Admin Console] [User: Admin 1] [Logout]                 │
├─────────────────────────────────────────────────────────┤
│ ┌─────────────┬───────────────────────────────────────┐ │
│ │ Admin Menu  │ [Main Content]                         │ │
│ │ • Dashboard │                                         │ │
│ │ • Health    │ ┌─────────────────────────────────────┐ │ │
│ │ • Users     │ │ System Status: Healthy               │ │ │
│ │ • Approvals │ │ Active Users: 156                    │ │ │
│ │ • Audit     │ │ Pending Approvals: 3                 │ │ │
│ │ • Security  │ │ Failed Logins (24h): 2               │ │ │
│ └─────────────┘ └─────────────────────────────────────┘ │ │
└─────────────────────────────────────────────────────────┘ │
```

#### Approvals Queue Layout
```
┌─────────────────────────────────────────────────────────┐
│ [Approvals Queue] [Filter: All|Pending|My Action]        │
├─────────────────────────────────────────────────────────┤
│ ┌─────────────────────────────────────────────────────┐ │
│ │ Pending Approvals (12)                              │ │
│ ├─────────────────────────────────────────────────────┤ │
│ │ ┌─────────────────────────────────────────────────┐ │ │
│ │ │ Deal Approval #1234                             │ │ │
│ │ │ Type: Deal > KES 5M                              │ │ │
│ │ │ Requester: sales_manager                         │ │ │
│ │ │ Due: 2024-01-20 5:00 PM                          │ │ │
│ │ │ [Review] [Approve] [Reject]                      │ │ │
│ │ └─────────────────────────────────────────────────┘ │ │
│ │ ┌─────────────────────────────────────────────────┐ │ │
│ │ │ Journal Post #5678                              │ │ │
│ │ │ Type: High Value Journal                         │ │ │
│ │ │ Amount: KES 8,000,000                           │ │ │
│ │ │ Requester: accountant                           │ │ │
│ │ │ Due: 2024-01-19 2:00 PM                          │ │ │
│ │ └─────────────────────────────────────────────────┘ │ │
│ └─────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

## Mobile Responsiveness

### Breakpoint Strategy
- **Desktop**: > 1280px - Full layouts with sidebars
- **Laptop**: 1024px - 1280px - Condensed sidebars
- **Tablet**: 768px - 1024px - Collapsible navigation
- **Mobile**: < 768px - Single column, bottom navigation

### Mobile Navigation Patterns
```
Mobile Layout:
┌─────────────────────────────────┐
│ [Top Bar - Menu Button]         │
├─────────────────────────────────┤
│ [Main Content - Full Width]      │
├─────────────────────────────────┤
│ [Bottom Navigation]              │
│ 🏠 📋 🤝 💰 👤                    │
└─────────────────────────────────┘
```

## Error and Loading States

### Error Pages
```
404 Not Found:
┌─────────────────────────────────────────────────────────┐
│ [Error Icon]                                             │
│                                                         │
│ Page Not Found                                          │
│                                                         │
│ The page you're looking for doesn't exist.             │
│                                                         │
│ [Go Home] [Go Back] [Search]                            │
└─────────────────────────────────────────────────────────┘

403 Forbidden:
┌─────────────────────────────────────────────────────────┐
│ [Lock Icon]                                              │
│                                                         │
│ Access Denied                                           │
│                                                         │
│ You don't have permission to access this page.         │
│                                                         │
│ [Contact Admin] [Go Back]                               │
└─────────────────────────────────────────────────────────┘
```

### Loading States
- **Skeleton Screens**: Show layout structure while loading
- **Progress Indicators**: For long-running operations
- **Inline Loading**: For partial content updates

## Accessibility Routing

### Keyboard Navigation
- **Tab Order**: Logical navigation through interactive elements
- **Skip Links**: Jump to main content, navigation
- **Focus Management**: Visible focus indicators

### Screen Reader Support
- **Semantic HTML**: Proper heading hierarchy, landmarks
- **ARIA Labels**: Descriptive labels for complex components
- **Live Regions**: Announce dynamic content changes

## Performance Optimizations

### Route-Based Code Splitting
```javascript
// Lazy load route components
const ListingsPage = lazy(() => import('./pages/ListingsPage'));
const DealDetailPage = lazy(() => import('./pages/DealDetailPage'));

// Preload critical routes
<Route
  path="/deals/:id"
  component={DealDetailPage}
  preload
/>
```

### Caching Strategy
- **Page Cache**: Cache frequently accessed pages
- **API Cache**: Cache API responses with appropriate TTL
- **Asset Cache**: Long-term caching for static assets

### Prefetching
- **Link Prefetching**: Prefetch likely next pages
- **Data Prefetching**: Load data for hover states
- **Route Prefetching**: Based on user behavior patterns

This routing structure ensures consistent navigation patterns across all UrbanHive surfaces while maintaining deep linking capabilities and responsive design principles.
