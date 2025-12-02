from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional

from backend.app.db.session import get_db
from backend.app.services.task_service import TaskService
from backend.app.schemas.task import (
    TaskCreate,
    TaskUpdate,
    TaskResponse,
    TaskWithProgress,
    TaskAssignmentCreate,
    TaskAssignmentResponse,
    TaskStatus,
    TaskStatsResponse
)

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    task_in: TaskCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create new task."""
    service = TaskService(db)
    try:
        return await service.create_task(task_in)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/", response_model=List[TaskResponse])
async def list_tasks(
    dataset_id: Optional[int] = Query(None, description="Filter by datasets"),
    user_id: Optional[int] = Query(None, description="Filter by assigned user"),
    status: Optional[TaskStatus] = Query(None, description="Filter by status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
):
    """Get list of tasks with filters."""
    service = TaskService(db)
    return await service.get_tasks(dataset_id, user_id, status, skip, limit)


@router.get("/{task_id}", response_model=TaskWithProgress)
async def get_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get task by ID with progress."""
    service = TaskService(db)
    task = await service.get_task(task_id, with_progress=True)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} not found"
        )
    return task


@router.patch("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: int,
    task_in: TaskUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update task."""
    service = TaskService(db)
    task = await service.update_task(task_id, task_in)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} not found"
        )
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Delete task."""
    service = TaskService(db)
    deleted = await service.delete_task(task_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} not found"
        )


@router.post("/assign", response_model=TaskAssignmentResponse)
async def assign_task(
    assignment_in: TaskAssignmentCreate,
    db: AsyncSession = Depends(get_db),
):
    """Assign task to user."""
    service = TaskService(db)
    try:
        return await service.assign_task(assignment_in)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/{task_id}/assign/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def unassign_task(
    task_id: int,
    user_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Unassign task from user."""
    service = TaskService(db)
    unassigned = await service.unassign_task(task_id, user_id)
    if not unassigned:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assignment not found"
        )


@router.get("/{task_id}/stats", response_model=TaskStatsResponse)
async def get_task_stats(
    task_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get detailed statistics for a task."""
    service = TaskService(db)
    stats = await service.get_task_stats(task_id)
    if not stats:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} not found"
        )
    return stats


@router.post("/{task_id}/update-progress", status_code=status.HTTP_200_OK)
async def update_task_progress(
    task_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Manually trigger task progress update."""
    service = TaskService(db)
    updated = await service.update_task_progress(task_id)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} not found"
        )
    return {"message": "Progress updated successfully"}
