from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional
from datetime import datetime
import uuid
import redis
from rq import Queue

from app.database import get_db
from app.models import User, Report, LabResult
from app.schemas import ReportResponse, ReportListResponse
from app.auth import get_current_user
from app.storage import upload_file
from app.config import settings

router = APIRouter(prefix="/reports", tags=["Reports"])


def get_redis_connection():
    return redis.from_url(settings.redis_url)


def get_source_type(filename: str, content_type: str) -> str:
    """Determine source type from filename and content type."""
    filename_lower = filename.lower()
    
    if filename_lower.endswith('.json'):
        return 'json'
    elif filename_lower.endswith('.csv'):
        return 'csv'
    elif filename_lower.endswith('.pdf'):
        return 'pdf'
    elif filename_lower.endswith(('.png', '.jpg', '.jpeg')):
        return 'image'
    
    # Check content type
    if 'json' in content_type:
        return 'json'
    elif 'csv' in content_type:
        return 'csv'
    elif 'pdf' in content_type:
        return 'pdf'
    elif 'image' in content_type:
        return 'image'
    
    return 'unknown'


@router.post("/upload", response_model=ReportResponse)
async def upload_report(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload a new lab report file."""
    # Validate file type
    source_type = get_source_type(file.filename, file.content_type)
    if source_type == 'unknown':
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Please upload JSON, CSV, PDF, or image files."
        )
    
    # Read file content
    content = await file.read()
    file_size = len(content)
    
    # Generate unique filename
    ext = file.filename.rsplit('.', 1)[-1] if '.' in file.filename else ''
    stored_filename = f"{current_user.id}/{uuid.uuid4()}.{ext}"
    
    # Upload to MinIO
    try:
        upload_file(content, stored_filename, file.content_type)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload file: {str(e)}"
        )
    
    # Create report record
    report = Report(
        user_id=current_user.id,
        filename=stored_filename,
        original_filename=file.filename,
        file_size=file_size,
        mime_type=file.content_type,
        source_type=source_type,
        status='pending'
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    
    # Queue extraction job
    try:
        conn = get_redis_connection()
        queue = Queue('default', connection=conn)
        queue.enqueue(
            'app.extraction.extract_report',
            report.id,
            settings.database_url,
            job_timeout=300  # 5 minutes
        )
    except Exception as e:
        # If queue fails, still return the report
        print(f"Failed to queue extraction job: {e}")
    
    return ReportResponse.model_validate(report)


@router.get("", response_model=ReportListResponse)
def list_reports(
    status: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all reports for the current user."""
    query = db.query(Report).filter(Report.user_id == current_user.id)
    
    if status:
        query = query.filter(Report.status == status)
    
    total = query.count()
    reports = query.order_by(Report.uploaded_at.desc()).offset(offset).limit(limit).all()
    
    # Add result counts
    report_responses = []
    for report in reports:
        response = ReportResponse.model_validate(report)
        response.result_count = db.query(LabResult).filter(
            LabResult.report_id == report.id
        ).count()
        report_responses.append(response)
    
    return ReportListResponse(reports=report_responses, total=total)


@router.get("/{report_id}", response_model=ReportResponse)
def get_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific report."""
    report = db.query(Report).filter(
        Report.id == report_id,
        Report.user_id == current_user.id
    ).first()
    
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )
    
    response = ReportResponse.model_validate(report)
    response.result_count = db.query(LabResult).filter(
        LabResult.report_id == report.id
    ).count()
    
    return response


@router.get("/{report_id}/results")
def get_report_results(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get extracted results for a report."""
    report = db.query(Report).filter(
        Report.id == report_id,
        Report.user_id == current_user.id
    ).first()
    
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )
    
    results = db.query(LabResult).filter(
        LabResult.report_id == report_id
    ).order_by(LabResult.marker_display).all()
    
    return {
        "results": [
            {
                "id": r.id,
                "marker_id": r.marker_id,
                "marker_display": r.marker_display,
                "value": r.value,
                "value_text": r.value_text,
                "units": r.units,
                "ref_low": r.ref_low,
                "ref_high": r.ref_high,
                "collected_date": r.collected_date.isoformat() if r.collected_date else None,
                "notes": r.notes,
                "is_approved": r.is_approved
            }
            for r in results
        ],
        "total": len(results)
    }


@router.post("/{report_id}/approve")
def approve_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Approve all extracted results for a report."""
    report = db.query(Report).filter(
        Report.id == report_id,
        Report.user_id == current_user.id
    ).first()
    
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )
    
    if report.status != 'extracted':
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Report must be in 'extracted' status to approve"
        )
    
    # Approve all results
    db.query(LabResult).filter(
        LabResult.report_id == report_id
    ).update({"is_approved": True})
    
    # Update report status
    report.status = 'approved'
    db.commit()
    
    return {"message": "Report approved successfully"}


@router.delete("/{report_id}")
def delete_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a report and its results."""
    report = db.query(Report).filter(
        Report.id == report_id,
        Report.user_id == current_user.id
    ).first()
    
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Report not found"
        )
    
    # Delete from database (cascade will delete results)
    db.delete(report)
    db.commit()
    
    return {"message": "Report deleted successfully"}
