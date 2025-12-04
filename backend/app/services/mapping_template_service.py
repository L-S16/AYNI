"""
Mapping Template Service for Story 4.9: Saved Mapping Templates.

This service handles CRUD operations for mapping templates, which allow users
to save and reuse column mappings for CSV uploads.

Key features:
- List templates with optional location filter
- Create templates with is_default logic (clears previous default)
- Update templates including default toggling
- Delete templates
- Get default template for auto-loading
- Update last_used_at timestamp when template is used

Security:
- RLS automatically filters by tenant_id (company_id → tenant_id)
- RBAC enforced at API layer: Read (all roles), Write (Owner/Manager only)
"""

from datetime import datetime

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import MappingTemplate
from app.schemas.data import MappingTemplateCreate, MappingTemplateUpdate


class MappingTemplateService:
    """
    Service for managing mapping templates.

    Usage:
        service = MappingTemplateService(session)
        templates = await service.list_templates(company_id=1)
    """

    def __init__(self, session: AsyncSession):
        """Initialize with async database session."""
        self.session = session

    async def list_templates(
        self, company_id: int, location_id: int | None = None
    ) -> list[MappingTemplate]:
        """
        List all mapping templates for a company.

        Args:
            company_id: The company ID to filter by
            location_id: Optional location ID to filter (None = all templates)

        Returns:
            List of MappingTemplate objects, ordered by last_used_at DESC, name ASC
        """
        stmt = select(MappingTemplate).where(MappingTemplate.company_id == company_id)

        if location_id is not None:
            # Filter by specific location OR company-wide templates (location_id is NULL)
            stmt = stmt.where(
                (MappingTemplate.location_id == location_id)
                | (MappingTemplate.location_id.is_(None))
            )

        # Order: is_default DESC, last_used DESC, name ASC
        stmt = stmt.order_by(
            MappingTemplate.is_default.desc(),
            MappingTemplate.last_used_at.desc().nulls_last(),
            MappingTemplate.name.asc(),
        )

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_template_by_id(
        self, template_id: int, company_id: int
    ) -> MappingTemplate | None:
        """
        Get a single template by ID, verifying company ownership.

        Args:
            template_id: The template ID
            company_id: The company ID (for ownership verification)

        Returns:
            MappingTemplate if found and owned by company, None otherwise
        """
        stmt = select(MappingTemplate).where(
            and_(
                MappingTemplate.id == template_id,
                MappingTemplate.company_id == company_id,
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_template(
        self, company_id: int, template_data: MappingTemplateCreate
    ) -> MappingTemplate:
        """
        Create a new mapping template.

        If is_default=True, clears any existing default for the same location.

        Args:
            company_id: The company ID
            template_data: Template creation data

        Returns:
            The created MappingTemplate
        """
        # If setting as default, clear previous default for same location
        if template_data.is_default:
            await self._clear_default_for_location(
                company_id, template_data.location_id
            )

        # Create the template
        template = MappingTemplate(
            company_id=company_id,
            location_id=template_data.location_id,
            name=template_data.name,
            mapping_config=template_data.mapping_config,
            format_config=template_data.format_config,
            detected_pos_system=template_data.detected_pos_system,
            is_default=template_data.is_default,
        )

        self.session.add(template)
        await self.session.commit()
        await self.session.refresh(template)
        return template

    async def update_template(
        self, template_id: int, company_id: int, template_data: MappingTemplateUpdate
    ) -> MappingTemplate | None:
        """
        Update an existing mapping template.

        If is_default changes to True, clears any existing default for the same location.

        Args:
            template_id: The template ID to update
            company_id: The company ID (for ownership verification)
            template_data: Template update data

        Returns:
            The updated MappingTemplate, or None if not found
        """
        # Get existing template
        template = await self.get_template_by_id(template_id, company_id)
        if not template:
            return None

        # Track if we're setting a new default
        setting_new_default = (
            template_data.is_default is True and not template.is_default
        )

        # If setting as new default, clear previous default for same location
        if setting_new_default:
            await self._clear_default_for_location(company_id, template.location_id)

        # Update fields if provided
        if template_data.name is not None:
            template.name = template_data.name
        if template_data.mapping_config is not None:
            template.mapping_config = template_data.mapping_config
        if template_data.format_config is not None:
            template.format_config = template_data.format_config
        if template_data.detected_pos_system is not None:
            template.detected_pos_system = template_data.detected_pos_system
        if template_data.is_default is not None:
            template.is_default = template_data.is_default

        # Update timestamp
        template.updated_at = datetime.utcnow()

        await self.session.commit()
        await self.session.refresh(template)
        return template

    async def delete_template(self, template_id: int, company_id: int) -> bool:
        """
        Delete a mapping template.

        Note: If the deleted template was default, no automatic cascade to another template.
        The user must explicitly set a new default if desired.

        Args:
            template_id: The template ID to delete
            company_id: The company ID (for ownership verification)

        Returns:
            True if deleted, False if not found
        """
        template = await self.get_template_by_id(template_id, company_id)
        if not template:
            return False

        await self.session.delete(template)
        await self.session.commit()
        return True

    async def get_default_template(
        self, company_id: int, location_id: int
    ) -> MappingTemplate | None:
        """
        Get the default template for a location.

        Priority:
        1. Location-specific default (location_id = provided)
        2. Company-wide default (location_id IS NULL)

        Args:
            company_id: The company ID
            location_id: The location ID to find default for

        Returns:
            The default MappingTemplate if found, None otherwise
        """
        # First try location-specific default
        stmt = select(MappingTemplate).where(
            and_(
                MappingTemplate.company_id == company_id,
                MappingTemplate.location_id == location_id,
                MappingTemplate.is_default.is_(True),
            )
        )
        result = await self.session.execute(stmt)
        template = result.scalar_one_or_none()

        if template:
            return template

        # Fall back to company-wide default
        stmt = select(MappingTemplate).where(
            and_(
                MappingTemplate.company_id == company_id,
                MappingTemplate.location_id.is_(None),
                MappingTemplate.is_default.is_(True),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def update_last_used(self, template_id: int, company_id: int) -> bool:
        """
        Update the last_used_at timestamp for a template.

        Called when a template is used during upload.

        Args:
            template_id: The template ID
            company_id: The company ID (for ownership verification)

        Returns:
            True if updated, False if not found
        """
        template = await self.get_template_by_id(template_id, company_id)
        if not template:
            return False

        template.last_used_at = datetime.utcnow()
        await self.session.commit()
        return True

    async def _clear_default_for_location(
        self, company_id: int, location_id: int | None
    ) -> None:
        """
        Clear is_default for all templates with the same company_id and location_id.

        Args:
            company_id: The company ID
            location_id: The location ID (None = company-wide templates)
        """
        if location_id is not None:
            stmt = select(MappingTemplate).where(
                and_(
                    MappingTemplate.company_id == company_id,
                    MappingTemplate.location_id == location_id,
                    MappingTemplate.is_default.is_(True),
                )
            )
        else:
            # Company-wide templates
            stmt = select(MappingTemplate).where(
                and_(
                    MappingTemplate.company_id == company_id,
                    MappingTemplate.location_id.is_(None),
                    MappingTemplate.is_default.is_(True),
                )
            )

        result = await self.session.execute(stmt)
        templates = result.scalars().all()

        for template in templates:
            template.is_default = False
            template.updated_at = datetime.utcnow()

        if templates:
            await self.session.commit()

    async def is_template_default(
        self, template_id: int, company_id: int
    ) -> bool | None:
        """
        Check if a template is currently set as default.

        Useful for showing warnings when deleting a default template.

        Args:
            template_id: The template ID
            company_id: The company ID (for ownership verification)

        Returns:
            True if default, False if not default, None if not found
        """
        template = await self.get_template_by_id(template_id, company_id)
        if not template:
            return None
        return template.is_default


def get_mapping_template_service(session: AsyncSession) -> MappingTemplateService:
    """
    Factory function to create a MappingTemplateService instance.

    Usage in routes:
        service = get_mapping_template_service(session)

    Args:
        session: AsyncSession from dependency injection

    Returns:
        MappingTemplateService instance
    """
    return MappingTemplateService(session)
