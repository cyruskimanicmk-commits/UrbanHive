Shared UI/UX Design System
=========================

This document defines the shared UI/UX design system for the UrbanHive integrated real estate ecosystem. All surfaces (public website, desktop app, finance subsystem, admin console) use consistent design tokens, components, navigation patterns, and interaction models to create a unified user experience.

## Design Philosophy

### Core Principles
1. **Unified Experience**: One platform feel across all touchpoints
2. **Context Preservation**: Deep links maintain user context
3. **Progressive Disclosure**: Information revealed based on user needs and permissions
4. **Inclusive Design**: Accessible to all users regardless of ability
5. **Performance First**: Optimized for speed and responsiveness

### User Personas
- **Public Visitors**: Property seekers browsing listings
- **Registered Users**: Leads with saved searches and favorites
- **Sales Agents**: Deal creators and relationship managers
- **Finance Officers**: Transaction processors and financial analysts
- **Administrators**: System managers with elevated controls

## Design Tokens

### Color Palette

#### Primary Colors
```css
--color-primary-50: #f0f9ff;
--color-primary-100: #e0f2fe;
--color-primary-200: #bae6fd;
--color-primary-300: #7dd3fc;
--color-primary-400: #38bdf8;
--color-primary-500: #0ea5e9;  /* Primary Blue */
--color-primary-600: #0284c7;
--color-primary-700: #0369a1;
--color-primary-800: #075985;
--color-primary-900: #0c4a6e;
```

#### Semantic Colors
```css
--color-success: #10b981;   /* Green */
--color-warning: #f59e0b;   /* Amber */
--color-error: #ef4444;     /* Red */
--color-info: #3b82f6;      /* Blue */
--color-neutral: #6b7280;   /* Gray */
```

#### Status Colors
```css
--color-available: #10b981;    /* Available plots */
--color-reserved: #f59e0b;     /* Reserved */
--color-sold: #ef4444;         /* Sold */
--color-draft: #6b7280;        /* Draft listings */
--color-published: #059669;    /* Published */
```

### Typography Scale
```css
--font-family-primary: 'Inter', system-ui, sans-serif;
--font-family-mono: 'JetBrains Mono', monospace;

--font-size-xs: 0.75rem;   /* 12px */
--font-size-sm: 0.875rem;  /* 14px */
--font-size-base: 1rem;    /* 16px */
--font-size-lg: 1.125rem;  /* 18px */
--font-size-xl: 1.25rem;   /* 20px */
--font-size-2xl: 1.5rem;   /* 24px */
--font-size-3xl: 1.875rem; /* 30px */
--font-size-4xl: 2.25rem;  /* 36px */

--font-weight-normal: 400;
--font-weight-medium: 500;
--font-weight-semibold: 600;
--font-weight-bold: 700;
```

### Spacing Scale
```css
--space-1: 0.25rem;   /* 4px */
--space-2: 0.5rem;    /* 8px */
--space-3: 0.75rem;   /* 12px */
--space-4: 1rem;      /* 16px */
--space-5: 1.25rem;   /* 20px */
--space-6: 1.5rem;    /* 24px */
--space-8: 2rem;      /* 32px */
--space-10: 2.5rem;   /* 40px */
--space-12: 3rem;     /* 48px */
--space-16: 4rem;     /* 64px */
--space-20: 5rem;     /* 80px */
--space-24: 6rem;     /* 96px */
```

### Border Radius
```css
--radius-sm: 0.125rem;  /* 2px */
--radius-md: 0.375rem;  /* 6px */
--radius-lg: 0.5rem;    /* 8px */
--radius-xl: 0.75rem;   /* 12px */
--radius-2xl: 1rem;     /* 16px */
--radius-full: 9999px;  /* Fully rounded */
```

### Shadows
```css
--shadow-sm: 0 1px 2px 0 rgb(0 0 0 / 0.05);
--shadow-md: 0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1);
--shadow-lg: 0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1);
--shadow-xl: 0 20px 25px -5px rgb(0 0 0 / 0.1), 0 8px 10px -6px rgb(0 0 0 / 0.1);
```

### Breakpoints
```css
--breakpoint-sm: 640px;   /* Small devices */
--breakpoint-md: 768px;   /* Medium devices */
--breakpoint-lg: 1024px;  /* Large devices */
--breakpoint-xl: 1280px;  /* Extra large devices */
--breakpoint-2xl: 1536px; /* 2X large devices */
```

## Component Library

### Base Components

#### Button Variants
```jsx
// Primary Action
<Button variant="primary" size="md">Create Listing</Button>

// Secondary Action
<Button variant="secondary" size="md">Save Draft</Button>

// Danger Action
<Button variant="danger" size="md">Delete</Button>

// Ghost Action
<Button variant="ghost" size="md">Cancel</Button>
```

#### Form Controls
```jsx
// Text Input
<TextInput
  label="Plot Number"
  placeholder="Enter plot number"
  required
/>

// Select Dropdown
<Select
  label="County"
  options={kenyaCounties}
  placeholder="Select county"
/>

// Checkbox
<Checkbox label="Send notification" />

// Radio Group
<RadioGroup
  label="Payment Method"
  options={paymentMethods}
/>
```

#### Data Display
```jsx
// Card
<Card>
  <CardHeader>
    <CardTitle>Plot Details</CardTitle>
  </CardHeader>
  <CardContent>
    <p>Size: 0.5 acres</p>
    <p>Price: KES 5,000,000</p>
  </CardContent>
</Card>

// Table
<Table>
  <TableHeader>
    <TableRow>
      <TableHead>Plot</TableHead>
      <TableHead>Size</TableHead>
      <TableHead>Status</TableHead>
    </TableRow>
  </TableHeader>
  <TableBody>
    {plots.map(plot => (
      <TableRow key={plot.id}>
        <TableCell>{plot.number}</TableCell>
        <TableCell>{plot.size} acres</TableCell>
        <TableCell>
          <Badge variant={plot.status}>{plot.status}</Badge>
        </TableCell>
      </TableRow>
    ))}
  </TableBody>
</Table>
```

### Domain-Specific Components

#### Property Components
```jsx
// Property Card (used in listings)
<PropertyCard
  property={listing}
  showPrice={true}
  showLocation={true}
  onFavorite={handleFavorite}
/>

// Plot Status Badge
<PlotStatusBadge status="available" />

// Price Display
<PriceDisplay
  amount={5000000}
  currency="KES"
  installmentPlan={plan}
/>
```

#### Financial Components
```jsx
// Receipt Display
<ReceiptDisplay
  receipt={receipt}
  showJournalLink={true}
/>

// Payment Schedule
<PaymentScheduleTable
  schedule={schedule}
  showArrears={true}
/>

// Journal Entry
<JournalEntryCard
  entry={journalEntry}
  showApprovalStatus={true}
/>
```

#### Navigation Components
```jsx
// Breadcrumb Navigation
<Breadcrumb>
  <BreadcrumbItem href="/projects">Projects</BreadcrumbItem>
  <BreadcrumbItem href="/projects/123">Riverside Estate</BreadcrumbItem>
  <BreadcrumbItem>Plot 45</BreadcrumbItem>
</Breadcrumb>

// Tab Navigation
<Tabs defaultValue="overview">
  <TabsList>
    <TabsTrigger value="overview">Overview</TabsTrigger>
    <TabsTrigger value="deals">Deals</TabsTrigger>
    <TabsTrigger value="finance">Finance</TabsTrigger>
  </TabsList>
  <TabsContent value="overview">
    {/* Overview content */}
  </TabsContent>
</Tabs>
```

## Navigation Patterns

### Public Website Navigation

#### Header Navigation
```
┌─────────────────────────────────────────────────────────┐
│ [UrbanHive Logo]  [Listings] [Projects] [About] [Contact] │
│                                                         │
│ Search Bar: [_________________] [Filter Button]         │
│ County: [Dropdown] Price: [Min-Max] Size: [Dropdown]    │
└─────────────────────────────────────────────────────────┘
```

#### Listing Detail Navigation
```
Listing Details
├── Overview
├── Location & Amenities
├── Payment Plans
├── Similar Properties
└── Contact Agent
```

#### Deep Linking Flow
```
Website Listing → Desktop Deal → Finance Receipts
                    ↓
              Context preserved via shared IDs
```

### Desktop App Navigation

#### Sidebar Navigation
```
┌─────────────┐
│ 📊 Dashboard │
│ 🏠 Projects  │
│ 📋 Listings  │
│ 🤝 Deals     │
│ 💰 Finance   │
│ 👥 Contacts  │
│ ⚙️ Settings  │
└─────────────┘
```

#### Contextual Actions
- **Project View**: Create Listing, View Plots, Manage Team
- **Deal View**: Update Status, Add Payment, Generate Contract
- **Finance View**: Post Journal, Reconcile, Generate Report

### Finance Subsystem Navigation

#### Hierarchical Navigation
```
Finance
├── Dashboard
│   ├── Summary
│   ├── Receivables
│   └── Cash Flow
├── Journals
│   ├── Sales
│   ├── Receipts
│   ├── Payments
│   └── Adjustments
├── Reports
│   ├── Trial Balance
│   ├── P&L
│   └── Aged Receivables
└── Period Close
```

### Admin Console Navigation

#### Role-Based Navigation
```
Admin Console (Admin 1/2 Only)
├── System Health
├── User Management
├── Approvals Queue
├── Audit Logs
├── Integration Status
└── Security Settings
```

## Layout Patterns

### Responsive Grid System
```css
.container {
  max-width: 1200px;
  margin: 0 auto;
  padding: var(--space-4);
}

.grid-1 { grid-template-columns: 1fr; }
.grid-2 { grid-template-columns: repeat(2, 1fr); }
.grid-3 { grid-template-columns: repeat(3, 1fr); }
.grid-4 { grid-template-columns: repeat(4, 1fr); }

@media (max-width: 768px) {
  .grid-2, .grid-3, .grid-4 { grid-template-columns: 1fr; }
}
```

### Page Templates

#### List Page Template
```
┌─────────────────────────────────────────────────────────┐
│ [Page Title] [Create Button] [Filters] [Search]         │
│                                                         │
│ ┌─────────────────────────────────────────────────────┐ │
│ │ Filter Panel                                        │ │
│ │ County: [ ] Price: [ ] Status: [ ]                  │ │
│ └─────────────────────────────────────────────────────┘ │
│                                                         │
│ ┌─────────────────────────────────────────────────────┐ │
│ │ Results (20 items) [Pagination]                      │ │
│ │ ┌─────────────────────────────────────────────────┐ │ │
│ │ │ Item Card 1                                     │ │ │
│ │ └─────────────────────────────────────────────────┘ │ │
│ │ ┌─────────────────────────────────────────────────┐ │ │
│ │ │ Item Card 2                                     │ │ │
│ │ └─────────────────────────────────────────────────┘ │ │
│ └─────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

#### Detail Page Template
```
┌─────────────────────────────────────────────────────────┐
│ [Breadcrumb] [Edit] [Delete] [Actions Menu]             │
│                                                         │
│ ┌─────────────────────────────────────────────────────┐ │
│ │ Title                                               │ │
│ │ ┌─────────────────────────────────────────────────┐ │ │
│ │ │ Hero Image                                      │ │ │
│ │ └─────────────────────────────────────────────────┘ │ │
│ │                                                     │ │
│ │ Key Details: Status, Price, Location               │ │
│ └─────────────────────────────────────────────────────┘ │
│                                                         │
│ ┌─────────────────┬───────────────────────────────────┐ │
│ │ Tabs            │ Content Area                      │ │
│ │ • Overview      │                                   │ │
│ │ • Details       │ [Tab Content]                     │ │
│ │ • History       │                                   │ │
│ └─────────────────┴───────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

#### Form Page Template
```
┌─────────────────────────────────────────────────────────┐
│ [Breadcrumb] [Cancel] [Save Draft] [Submit]             │
│                                                         │
│ ┌─────────────────────────────────────────────────────┐ │
│ │ Form Title                                          │ │
│ │                                                     │ │
│ │ ┌─────────────────────────────────────────────────┐ │ │
│ │ │ Section 1                                        │ │ │
│ │ │ Field 1: [_______________]                       │ │ │
│ │ │ Field 2: [_______________]                       │ │ │
│ │ └─────────────────────────────────────────────────┘ │ │
│ │                                                     │ │
│ │ ┌─────────────────────────────────────────────────┐ │ │
│ │ │ Section 2                                        │ │ │
│ │ │ Field 3: [_______________]                       │ │ │
│ │ └─────────────────────────────────────────────────┘ │ │
│ └─────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

## Interaction Patterns

### Progressive Disclosure
- **Initial Load**: Show essential information
- **User Action**: Reveal additional details on demand
- **Context Awareness**: Show relevant actions based on user role and data state

### State Management
- **Loading States**: Skeleton screens, progress indicators
- **Error States**: Clear error messages with recovery actions
- **Empty States**: Helpful guidance when no data exists
- **Success States**: Confirmation with next action suggestions

### Feedback Systems
- **Toast Notifications**: Non-intrusive status updates
- **Inline Validation**: Real-time form field validation
- **Progress Indicators**: Multi-step process progress
- **Confirmation Dialogs**: High-risk action confirmations

## Accessibility Standards

### WCAG 2.1 AA Compliance
- **Color Contrast**: 4.5:1 minimum for normal text, 3:1 for large text
- **Keyboard Navigation**: All interactive elements keyboard accessible
- **Screen Reader Support**: Proper ARIA labels and semantic HTML
- **Focus Management**: Visible focus indicators, logical tab order
- **Alt Text**: Descriptive alternative text for images

### Inclusive Design Features
- **Reduced Motion**: Respect user's motion preferences
- **High Contrast Mode**: Support for high contrast themes
- **Font Scaling**: Support for browser zoom and font size changes
- **Color Blind Friendly**: Use patterns and shapes in addition to color

## Implementation Guidelines

### Component Development
1. **Atomic Design**: Build from atoms (buttons, inputs) to molecules (form fields) to organisms (cards, tables)
2. **Consistent APIs**: Standard prop interfaces across components
3. **TypeScript**: Full type safety for component props and state
4. **Testing**: Unit tests, integration tests, visual regression tests

### Theming System
```css
/* Light Theme */
:root {
  --color-bg-primary: #ffffff;
  --color-bg-secondary: #f9fafb;
  --color-text-primary: #111827;
  --color-text-secondary: #6b7280;
  --color-border: #e5e7eb;
}

/* Dark Theme (Optional) */
[data-theme="dark"] {
  --color-bg-primary: #111827;
  --color-bg-secondary: #1f2937;
  --color-text-primary: #f9fafb;
  --color-text-secondary: #d1d5db;
  --color-border: #374151;
}
```

### Performance Optimization
- **Lazy Loading**: Components loaded on demand
- **Code Splitting**: Route-based code splitting
- **Image Optimization**: Responsive images with WebP support
- **Bundle Analysis**: Regular bundle size monitoring

This design system ensures a cohesive, accessible, and performant user experience across all UrbanHive surfaces while maintaining the flexibility needed for domain-specific requirements.
