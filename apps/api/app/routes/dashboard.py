from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional
from datetime import date, timedelta

from app.database import get_db
from app.models import User, Report, LabResult
from app.schemas import (
    DashboardSummary,
    ReportResponse,
    CompareReportsRequest,
    CompareReportsResponse
)
from app.auth import get_current_user
from app.normalizer import is_out_of_range, calculate_delta

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get dashboard summary data."""
    # Get latest upload
    latest_report = db.query(Report).filter(
        Report.user_id == current_user.id,
        Report.status == 'approved'
    ).order_by(Report.uploaded_at.desc()).first()
    
    latest_upload = None
    if latest_report:
        latest_upload = ReportResponse.model_validate(latest_report)
        latest_upload.result_count = db.query(LabResult).filter(
            LabResult.report_id == latest_report.id
        ).count()
    
    # Get out of range count (from approved results)
    approved_results = db.query(LabResult).filter(
        LabResult.user_id == current_user.id,
        LabResult.is_approved == True
    ).all()
    
    out_of_range_count = sum(
        1 for r in approved_results 
        if is_out_of_range(r.value, r.ref_low, r.ref_high)
    )
    
    # Get unique markers count
    total_markers = db.query(func.count(func.distinct(LabResult.marker_id))).filter(
        LabResult.user_id == current_user.id,
        LabResult.is_approved == True
    ).scalar() or 0
    
    # Calculate biggest deltas (comparing most recent to second most recent)
    # Group results by marker
    markers = {}
    for result in approved_results:
        if result.marker_id not in markers:
            markers[result.marker_id] = []
        markers[result.marker_id].append(result)
    
    biggest_deltas = []
    for marker_id, results in markers.items():
        if len(results) >= 2:
            # Sort by date
            sorted_results = sorted(results, key=lambda x: x.collected_date, reverse=True)
            latest = sorted_results[0]
            previous = sorted_results[1]
            
            delta = calculate_delta(latest.value, previous.value)
            
            if abs(delta) > 5:  # Only include significant changes
                biggest_deltas.append({
                    'marker_id': marker_id,
                    'marker_display': latest.marker_display,
                    'latest_value': latest.value,
                    'previous_value': previous.value,
                    'delta_percent': round(delta, 1),
                    'units': latest.units,
                    'latest_date': latest.collected_date.isoformat(),
                    'previous_date': previous.collected_date.isoformat()
                })
    
    # Sort by absolute delta and take top 5
    biggest_deltas.sort(key=lambda x: abs(x['delta_percent']), reverse=True)
    biggest_deltas = biggest_deltas[:5]
    
    return DashboardSummary(
        latest_upload=latest_upload,
        out_of_range_count=out_of_range_count,
        total_markers_tracked=total_markers,
        biggest_deltas=biggest_deltas
    )


@router.post("/compare", response_model=CompareReportsResponse)
def compare_reports(
    request: CompareReportsRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Compare two reports and show differences."""
    # Get reports
    report1 = db.query(Report).filter(
        Report.id == request.report_id_1,
        Report.user_id == current_user.id
    ).first()
    
    report2 = db.query(Report).filter(
        Report.id == request.report_id_2,
        Report.user_id == current_user.id
    ).first()
    
    if not report1 or not report2:
        raise HTTPException(status_code=404, detail="One or both reports not found")
    
    # Get results for each report
    results1 = db.query(LabResult).filter(
        LabResult.report_id == request.report_id_1,
        LabResult.is_approved == True
    ).all()
    
    results2 = db.query(LabResult).filter(
        LabResult.report_id == request.report_id_2,
        LabResult.is_approved == True
    ).all()
    
    # Create lookup by marker_id
    markers1 = {r.marker_id: r for r in results1}
    markers2 = {r.marker_id: r for r in results2}
    
    # Find common markers and differences
    all_markers = set(markers1.keys()) | set(markers2.keys())
    common_markers = list(set(markers1.keys()) & set(markers2.keys()))
    
    differences = []
    for marker_id in all_markers:
        r1 = markers1.get(marker_id)
        r2 = markers2.get(marker_id)
        
        if r1 and r2:
            delta = calculate_delta(r2.value, r1.value)
            differences.append({
                'marker_id': marker_id,
                'marker_display': r1.marker_display,
                'value_1': r1.value,
                'value_2': r2.value,
                'delta_percent': round(delta, 1),
                'units': r1.units,
                'in_both': True
            })
        elif r1:
            differences.append({
                'marker_id': marker_id,
                'marker_display': r1.marker_display,
                'value_1': r1.value,
                'value_2': None,
                'delta_percent': None,
                'units': r1.units,
                'in_both': False,
                'only_in': 'report_1'
            })
        else:
            differences.append({
                'marker_id': marker_id,
                'marker_display': r2.marker_display,
                'value_1': None,
                'value_2': r2.value,
                'delta_percent': None,
                'units': r2.units,
                'in_both': False,
                'only_in': 'report_2'
            })
    
    # Sort by absolute delta (for common markers) then by marker name
    differences.sort(
        key=lambda x: (
            not x['in_both'],
            -abs(x['delta_percent'] or 0),
            x['marker_display']
        )
    )
    
    return CompareReportsResponse(
        report_1=ReportResponse.model_validate(report1),
        report_2=ReportResponse.model_validate(report2),
        differences=differences,
        common_markers=common_markers
    )


@router.get("/markers-summary")
def get_markers_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get summary of all tracked markers with latest values."""
    # Get all approved results grouped by marker
    results = db.query(LabResult).filter(
        LabResult.user_id == current_user.id,
        LabResult.is_approved == True
    ).order_by(LabResult.collected_date.desc()).all()
    
    # Group by marker
    markers = {}
    for result in results:
        if result.marker_id not in markers:
            markers[result.marker_id] = {
                'marker_id': result.marker_id,
                'marker_display': result.marker_display,
                'latest_value': result.value,
                'latest_date': result.collected_date.isoformat(),
                'units': result.units,
                'ref_low': result.ref_low,
                'ref_high': result.ref_high,
                'is_out_of_range': is_out_of_range(result.value, result.ref_low, result.ref_high),
                'data_points': 1
            }
        else:
            markers[result.marker_id]['data_points'] += 1
    
    # Convert to list and sort by display name
    summary = list(markers.values())
    summary.sort(key=lambda x: x['marker_display'])
    
    return {"markers": summary}
