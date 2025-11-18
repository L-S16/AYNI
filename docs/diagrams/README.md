# MasMeCrece Architecture Diagrams

This directory contains Excalidraw architecture diagrams for the MasMeCrece platform.

## Available Diagrams

### 1. Main Overview Architecture (`main-overview-20251118-153939.excalidraw`)
**Purpose:** High-level system architecture showing all major layers and components

**Contents:**
- Client Layer (Web & Mobile Browsers)
- Static Hosting (Render CDN)
- API Layer (FastAPI Backend)
- Background Processing (Celery Workers, gabeda_core)
- Data Layer (PostgreSQL with RLS, Redis)
- External Services (Google OAuth, Railway)

**Use Case:** Understanding the overall system architecture and component relationships

### 2. CSV Processing Data Flow (`data-flow-csv-20251118-153939.excalidraw`)
**Purpose:** Detailed flow of CSV upload, validation, and processing pipeline

**Contents:**
- User upload flow
- Frontend preview and column mapping
- Two-phase validation (Schema & Row-level)
- Celery task queuing
- gabeda_core processing
- Aggregation pipeline
- Error handling paths

**Use Case:** Understanding the complete CSV processing workflow and validation steps

## How to View

1. **Option 1: Excalidraw.com**
   - Go to https://excalidraw.com
   - Click "Open" and select the .excalidraw file
   - View and edit the diagram

2. **Option 2: VS Code Extension**
   - Install "Excalidraw" extension in VS Code
   - Open the .excalidraw file directly in VS Code

3. **Option 3: Import as Library**
   - Open Excalidraw
   - Use File → Open to load the diagram

## Color Coding

Using the Professional theme:
- **Light Blue (#e3f2fd)**: Client/External components
- **Light Green (#e8f5e9)**: Database/Storage components
- **Light Orange (#fff3e0)**: Processing/Service components
- **Blue Border (#1976d2)**: All component borders
- **Red (#ffebee)**: Error states/flows

## Diagram Standards

- Grid alignment: 20px
- Component spacing: 40-60px minimum
- Text: 16px font size, centered
- Arrows: Gray (#757575) for normal flow, Red for errors, Green for success

## Future Diagrams

Based on the comprehensive architecture, additional diagrams could include:
- Backend Services Detail (API endpoints and services)
- Frontend Component Architecture (React components and state)
- Deployment Infrastructure (CI/CD, Railway, Render)
- Security Architecture (RLS, JWT flow, OAuth)
- Database Schema Relationships

## Maintenance

When updating diagrams:
1. Maintain consistent color scheme
2. Keep components aligned to 20px grid
3. Update this README with any new diagrams
4. Version diagrams with timestamps in filename
