# NFL Analyzer Web UI

A modern, dark-themed web interface for the NFL Analysis Framework built with React, TypeScript, and Vite.

## Features

- 🌙 **Dark Theme**: Diderot-inspired design system with a sleek dark interface
- ⚡ **Real-time Updates**: WebSocket integration for live data updates
- 📊 **Data Visualization**: Interactive charts and analytics dashboards
- 🔍 **Advanced Fetcher**: URL preview, bulk fetching, and queue management
- 📝 **Audit Trail**: Track all data changes with conflict resolution
- 🎯 **Type-Safe**: Full TypeScript implementation with strict typing
- 🚀 **Fast & Optimized**: Vite build system with code splitting

## Tech Stack

- **Framework**: React 18+ with TypeScript
- **Build Tool**: Vite
- **State Management**: Zustand
- **Routing**: React Router v6
- **Styling**: Tailwind CSS
- **Data Fetching**: TanStack Query (React Query)
- **Charts**: Recharts
- **Tables**: TanStack Table
- **Forms**: React Hook Form + Zod
- **Icons**: Lucide React

## Getting Started

### Prerequisites

- Node.js 18+ and npm/yarn/pnpm
- NFL Analyzer API running on http://localhost:8000

### Installation

1. Install dependencies:
```bash
cd web-ui
npm install
```

2. Create environment file:
```bash
cp .env.example .env
```

3. Update `.env` with your configuration:
```env
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000/ws
```

### Development

Start the development server:
```bash
npm run dev
```

The application will be available at http://localhost:3000

### Building for Production

Build the application:
```bash
npm run build
```

Preview the production build:
```bash
npm run preview
```

## Project Structure

```
web-ui/
├── src/
│   ├── api/              # API client and type definitions
│   ├── components/       # Reusable UI components
│   │   ├── common/       # Basic UI components
│   │   ├── layout/       # Layout components
│   │   └── features/     # Feature-specific components
│   ├── pages/           # Page components
│   ├── hooks/           # Custom React hooks
│   ├── stores/          # Zustand state stores
│   ├── styles/          # Global styles and themes
│   └── utils/           # Utility functions
├── public/              # Static assets
└── tests/               # Test files
```

## Key Features

### Dashboard
- System overview with real-time statistics
- Fetch activity monitoring
- System health indicators
- Recent activity feed

### URL Fetcher
- Single and bulk URL input
- URL preview with metadata extraction
- Queue management with priority settings
- Real-time progress tracking
- Success/failure statistics

### Data Management
- CRUD operations for Teams, Players, and Games
- Inline editing capabilities
- Advanced filtering and search
- Bulk actions support

### Audit Trail
- Complete change history
- Conflict detection and resolution
- Data source tracking
- Confidence scoring
- Timeline visualization

## Styling Guidelines

The application uses a custom dark theme based on the Diderot design system:

- **Background**: Deep blacks (#0a0a0a, #141414, #1f1f1f)
- **Text**: High contrast whites and grays
- **Accents**: Blue primary (#3b82f6), with semantic colors for success/warning/danger
- **Borders**: Subtle gray borders for separation

## API Integration

The application expects the following API endpoints:

- `/api/v1/teams` - Team management
- `/api/v1/players` - Player management
- `/api/v1/games` - Game management
- `/api/v1/fetch/*` - Fetcher operations
- `/api/v1/audit` - Audit trail
- `/ws` - WebSocket connection for real-time updates

## Testing

Run tests:
```bash
npm run test
```

Run tests with UI:
```bash
npm run test:ui
```

Generate coverage report:
```bash
npm run test:coverage
```

## Performance Optimizations

- Route-based code splitting for faster initial load
- Virtual scrolling for large data tables
- Debounced search inputs
- React Query caching with smart invalidation
- Optimized bundle sizes with manual chunks

## Deployment

The application can be deployed to any static hosting service:

1. Build the application
2. Deploy the `dist` folder to your hosting service
3. Configure your web server to serve `index.html` for all routes (SPA routing)

### Environment Variables

Make sure to set the following environment variables in production:

- `VITE_API_URL` - Production API URL
- `VITE_WS_URL` - Production WebSocket URL

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Write/update tests
5. Submit a pull request

## License

MIT