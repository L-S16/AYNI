import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import func, select

from app.api.deps import SessionDep, require_role
from app.models import (
    Item,
    ItemCreate,
    ItemPublic,
    ItemsPublic,
    ItemUpdate,
    Message,
    User,
    UserRole,
)

router = APIRouter(prefix="/items", tags=["items"])


@router.get("/", response_model=ItemsPublic)
async def read_items(
    session: SessionDep,
    current_user: User = Depends(
        require_role(
            UserRole.VIEWER, UserRole.ANALYST, UserRole.MANAGER, UserRole.OWNER
        )
    ),
    skip: int = 0,
    limit: int = 100,
) -> Any:
    """
    Retrieve items.
    """

    if current_user.is_superuser:
        count_statement = select(func.count()).select_from(Item)
        count_result = await session.execute(count_statement)
        count = count_result.scalar_one()
        statement = select(Item).offset(skip).limit(limit)
        items_result = await session.execute(statement)
        items = items_result.scalars().all()
    else:
        count_statement = (
            select(func.count())
            .select_from(Item)
            .where(Item.owner_id == current_user.id)
        )
        count_result = await session.execute(count_statement)
        count = count_result.scalar_one()
        statement = (
            select(Item)
            .where(Item.owner_id == current_user.id)
            .offset(skip)
            .limit(limit)
        )
        items_result = await session.execute(statement)
        items = items_result.scalars().all()

    return ItemsPublic(data=items, count=count)


@router.get("/{id}", response_model=ItemPublic)
async def read_item(
    id: uuid.UUID,
    session: SessionDep,
    current_user: User = Depends(
        require_role(
            UserRole.VIEWER, UserRole.ANALYST, UserRole.MANAGER, UserRole.OWNER
        )
    ),
) -> Any:
    """
    Get item by ID.
    """
    item = await session.get(Item, id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    # Check tenant isolation: users can only access items created by users in their tenant
    if not current_user.is_superuser:
        # Load the item owner to check tenant_id
        owner = await session.get(User, item.owner_id)
        if not owner or owner.tenant_id != current_user.tenant_id:
            raise HTTPException(status_code=400, detail="Not enough permissions")
    return item


@router.post("/", response_model=ItemPublic)
async def create_item(
    *,
    session: SessionDep,
    current_user: User = Depends(require_role(UserRole.OWNER, UserRole.MANAGER)),
    item_in: ItemCreate,
) -> Any:
    """
    Create new item.
    """
    item = Item.model_validate(item_in, update={"owner_id": current_user.id})
    session.add(item)
    await session.commit()
    await session.refresh(item)
    return item


@router.put("/{id}", response_model=ItemPublic)
async def update_item(
    *,
    session: SessionDep,
    current_user: User = Depends(require_role(UserRole.OWNER, UserRole.MANAGER)),
    id: uuid.UUID,
    item_in: ItemUpdate,
) -> Any:
    """
    Update an item.
    """
    item = await session.get(Item, id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    # Check tenant isolation: users can only update items created by users in their tenant
    if not current_user.is_superuser:
        # Load the item owner to check tenant_id
        owner = await session.get(User, item.owner_id)
        if not owner or owner.tenant_id != current_user.tenant_id:
            raise HTTPException(status_code=400, detail="Not enough permissions")

    update_dict = item_in.model_dump(exclude_unset=True)
    item.sqlmodel_update(update_dict)
    session.add(item)
    await session.commit()
    await session.refresh(item)
    return item


@router.delete("/{id}")
async def delete_item(
    id: uuid.UUID,
    session: SessionDep,
    current_user: User = Depends(require_role(UserRole.OWNER, UserRole.MANAGER)),
) -> Message:
    """
    Delete an item.
    """
    item = await session.get(Item, id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    # Check tenant isolation: users can only delete items created by users in their tenant
    if not current_user.is_superuser:
        # Load the item owner to check tenant_id
        owner = await session.get(User, item.owner_id)
        if not owner or owner.tenant_id != current_user.tenant_id:
            raise HTTPException(status_code=400, detail="Not enough permissions")

    await session.delete(item)
    await session.commit()
    return Message(message="Item deleted successfully")
