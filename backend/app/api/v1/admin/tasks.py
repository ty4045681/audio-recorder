from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from sqlalchemy.orm import Session

from app.core.security import get_current_admin
from app.db.session import get_db
from app.schemas.api import (
    TaskDetail,
    TaskImportResponse,
    TaskListResponse,
    TaskTemplateRequest,
    TaskWrite,
)
from app.services import sheet_import
from app.services import tasks as tasks_svc

router = APIRouter(prefix="/tasks", tags=["admin-tasks"])

TEMPLATE_FILENAME = "task-import-template.xlsx"
XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

_ERROR_STATUS = {
    "task_not_found": 404,
    "task_not_draft": 409,
    "task_requires_items": 409,
    "publish_busy": 409,
    "unknown_category": 422,
    "empty_item_text": 422,
    "category_config_mismatch": 422,
    "invalid_duration_range": 422,
    "invalid_quality_thresholds": 422,
    "unknown_aug_method": 422,
    "recipe_not_allowed": 422,
    "invalid_aug_params": 422,
}


def _http_error(exc: tasks_svc.TaskError) -> HTTPException:
    return HTTPException(status_code=_ERROR_STATUS.get(exc.code, 400), detail=exc.code)


@router.get("", response_model=TaskListResponse)
def list_tasks(
    _admin: Annotated[str, Depends(get_current_admin)],
    db: Session = Depends(get_db),
):
    return TaskListResponse(items=tasks_svc.list_task_summaries(db))


@router.post("", response_model=TaskDetail, status_code=201)
def create_task(
    body: TaskWrite,
    _admin: Annotated[str, Depends(get_current_admin)],
    db: Session = Depends(get_db),
):
    try:
        return tasks_svc.create_task(
            db, title=body.title, items=body.items, config=body.config
        )
    except tasks_svc.TaskError as exc:
        raise _http_error(exc) from exc


@router.post("/import", response_model=TaskImportResponse)
async def import_task(
    _admin: Annotated[str, Depends(get_current_admin)],
    file: UploadFile | None = File(None),
):
    filename = file.filename if file is not None else None
    data = await file.read() if file is not None else b""
    try:
        return sheet_import.parse_task_sheet(filename, data)
    except sheet_import.SheetImportError as exc:
        raise HTTPException(status_code=400, detail=exc.code) from exc


@router.post("/import/template")
def import_template(
    body: TaskTemplateRequest,
    _admin: Annotated[str, Depends(get_current_admin)],
):
    return Response(
        content=sheet_import.build_task_template(body.headers, body.categories),
        media_type=XLSX_MEDIA_TYPE,
        headers={"Content-Disposition": f'attachment; filename="{TEMPLATE_FILENAME}"'},
    )


@router.get("/{task_id}", response_model=TaskDetail)
def get_task(
    task_id: int,
    _admin: Annotated[str, Depends(get_current_admin)],
    db: Session = Depends(get_db),
):
    try:
        return tasks_svc.get_task_detail(db, task_id)
    except tasks_svc.TaskError as exc:
        raise _http_error(exc) from exc


@router.put("/{task_id}", response_model=TaskDetail)
def update_task(
    task_id: int,
    body: TaskWrite,
    _admin: Annotated[str, Depends(get_current_admin)],
    db: Session = Depends(get_db),
):
    try:
        return tasks_svc.update_task(
            db, task_id, title=body.title, items=body.items, config=body.config
        )
    except tasks_svc.TaskError as exc:
        raise _http_error(exc) from exc


@router.delete("/{task_id}", status_code=204)
def delete_task(
    task_id: int,
    _admin: Annotated[str, Depends(get_current_admin)],
    db: Session = Depends(get_db),
):
    try:
        tasks_svc.delete_task(db, task_id)
    except tasks_svc.TaskError as exc:
        raise _http_error(exc) from exc


@router.post("/{task_id}/publish", response_model=TaskDetail)
def publish_task(
    task_id: int,
    _admin: Annotated[str, Depends(get_current_admin)],
    db: Session = Depends(get_db),
):
    try:
        return tasks_svc.publish_task(db, task_id)
    except tasks_svc.TaskError as exc:
        raise _http_error(exc) from exc
