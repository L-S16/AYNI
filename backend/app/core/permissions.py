"""
Role-Based Access Control (RBAC) Permissions Matrix

This module documents the permissions for each user role in the Ayni platform.
Actual enforcement is done via the @require_role decorator in app.api.deps.

Role Hierarchy (from highest to lowest privilege):
1. OWNER - Full access to all features
2. MANAGER - All operational features except billing and user management
3. ANALYST - Read-only access with export capabilities
4. VIEWER - Limited read-only access

Permissions Matrix:
==================

OWNER (Full Access):
-------------------
✓ Billing: Create subscriptions, manage payment methods, view invoices
✓ User Management: Invite users, assign roles, remove users
✓ Company Settings: Update company details, manage locations
✓ Dashboards: View all dashboard types (annual, monthly, location breakdown)
✓ Analytics: Full access to performance index, benchmarking data
✓ Data Export: Export all reports and analytics
✓ CSV Upload: Upload and process transaction data
✓ Saved Mappings: Create, update, delete CSV mapping templates

Endpoint Examples:
- POST /api/v1/billing/*
- POST /api/v1/users/invite
- DELETE /api/v1/users/invitations/{id}
- PUT /api/v1/companies/{id}
- DELETE /api/v1/companies/{id}
- All location, analytics, and data management endpoints


MANAGER (No Billing):
--------------------
✓ Company Settings: Update company details, manage locations
✓ Location Management: Create, update, delete locations
✓ Dashboards: View all dashboard types
✓ Analytics: Full access to performance index, benchmarking data
✓ Data Export: Export all reports and analytics
✓ CSV Upload: Upload and process transaction data
✓ Saved Mappings: Create, update, delete CSV mapping templates
✗ Billing: Cannot access billing or payment features
✗ User Management: Cannot invite users or manage roles

Endpoint Examples:
- POST /api/v1/companies/{id}/locations
- PUT /api/v1/locations/{id}
- DELETE /api/v1/locations/{id}
- GET /api/v1/analytics/*
- GET /api/v1/analytics/export/*
- POST /api/v1/csv/upload


ANALYST (Read + Export):
-----------------------
✓ Dashboards: View all dashboard types (read-only)
✓ Analytics: View performance index and benchmarking data
✓ Data Export: Export reports and analytics
✗ Company Settings: Cannot modify company or location details
✗ Location Management: Cannot create, update, or delete locations
✗ CSV Upload: Cannot upload new data
✗ Billing: Cannot access billing features
✗ User Management: Cannot manage users

Endpoint Examples:
- GET /api/v1/analytics/*
- GET /api/v1/analytics/export/*
- GET /api/v1/analytics/dashboard
- GET /api/v1/analytics/performance-index


VIEWER (Read-Only Limited):
--------------------------
✓ Dashboard: Basic dashboard view only
✗ Data Export: Cannot export data
✗ Analytics: Cannot access detailed analytics or benchmarking
✗ Company Settings: Cannot modify company or location details
✗ Location Management: Cannot create, update, or delete locations
✗ CSV Upload: Cannot upload new data
✗ Billing: Cannot access billing features
✗ User Management: Cannot manage users

Endpoint Examples:
- GET /api/v1/analytics/dashboard (basic view only)


Implementation Pattern:
======================

from app.api.deps import require_role
from app.models import UserRole
from fastapi import Depends

# Owner-only endpoint
@router.post("/billing/checkout")
async def create_checkout(
    current_user: User = Depends(require_role(UserRole.OWNER))
):
    pass

# Owner or Manager (multiple roles)
@router.post("/companies/{id}/locations")
async def add_location(
    current_user: User = Depends(require_role(UserRole.OWNER, UserRole.MANAGER))
):
    pass

# All authenticated users (all roles)
@router.get("/analytics/dashboard")
async def get_dashboard(
    current_user: User = Depends(
        require_role(UserRole.OWNER, UserRole.MANAGER, UserRole.ANALYST, UserRole.VIEWER)
    )
):
    pass


Error Response Format (403 Forbidden):
======================================

{
  "detail": "Insufficient permissions. Required roles: ['owner']"
}

or for multiple allowed roles:

{
  "detail": "Insufficient permissions. Required roles: ['owner', 'manager']"
}


Security Notes:
==============

1. Role checks are enforced via FastAPI dependency injection
2. JWT tokens include role claim for stateless permission checks
3. Role checks are ADDITIONAL to tenant isolation via RLS policies
4. All endpoints except public ones (health, login, register) require authentication
5. First user of a company is automatically assigned OWNER role
6. Role changes require OWNER privileges (via future endpoint PUT /api/v1/users/{id}/role)
"""
