from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.models import User, LabResult
from app.schemas import (
    ExplainMarkerRequest,
    ExplainMarkerResponse,
    GenerateQuestionsRequest,
    GenerateQuestionsResponse,
    VisitBriefRequest,
    VisitBriefResponse
)
from app.auth import get_current_user
from app.ai_service import get_ai_provider
from app.normalizer import detect_trend, is_out_of_range

router = APIRouter(prefix="/ai", tags=["AI"])


@router.post("/explain-marker", response_model=ExplainMarkerResponse)
def explain_marker(
    request: ExplainMarkerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get an AI explanation for a marker and its values."""
    provider = get_ai_provider()
    
    result = provider.explain_marker(
        marker_id=request.marker_id,
        recent_values=request.recent_values,
        ref_low=request.ref_low,
        ref_high=request.ref_high,
        units=request.units
    )
    
    return ExplainMarkerResponse(**result)


@router.post("/generate-questions", response_model=GenerateQuestionsResponse)
def generate_questions(
    request: GenerateQuestionsRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate questions to ask a clinician."""
    provider = get_ai_provider()
    
    result = provider.generate_questions(
        selected_markers=request.selected_markers,
        trends_summary=request.trends_summary
    )
    
    return GenerateQuestionsResponse(**result)


@router.post("/visit-brief", response_model=VisitBriefResponse)
def generate_visit_brief(
    request: VisitBriefRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate a visit brief with summary and questions."""
    from datetime import datetime
    
    # Build query
    query = db.query(LabResult).filter(
        LabResult.user_id == current_user.id,
        LabResult.is_approved == True,
        LabResult.marker_id.in_(request.marker_ids)
    )
    
    if request.date_from:
        try:
            from_dt = datetime.fromisoformat(request.date_from)
            query = query.filter(LabResult.collected_date >= from_dt)
        except ValueError:
            pass
    
    if request.date_to:
        try:
            to_dt = datetime.fromisoformat(request.date_to)
            query = query.filter(LabResult.collected_date <= to_dt)
        except ValueError:
            pass
    
    results = query.order_by(LabResult.collected_date).all()
    
    if not results:
        # Return empty brief with helpful message
        return VisitBriefResponse(
            summary=["No lab results found for the selected markers and date range."],
            questions=["Consider uploading lab reports to track your health markers over time."],
            disclaimer="This information is for educational purposes only. Always consult with a qualified healthcare provider for medical advice.",
            marker_summaries=[]
        )
    
    # Group by marker
    markers_data = {}
    for result in results:
        if result.marker_id not in markers_data:
            markers_data[result.marker_id] = {
                'display_name': result.marker_display,
                'values': [],
                'units': result.units or '',
                'ref_low': result.ref_low,
                'ref_high': result.ref_high
            }
        markers_data[result.marker_id]['values'].append(result.value)
    
    # Generate summary and marker summaries
    summary = []
    marker_summaries = []
    trends_parts = []
    
    for marker_id, data in markers_data.items():
        values = data['values']
        latest = values[-1]
        units = data['units'] or ''
        ref_low = data['ref_low']
        ref_high = data['ref_high']
        
        # Determine status
        status = "normal"
        if ref_low is not None and latest < ref_low:
            status = "low"
        elif ref_high is not None and latest > ref_high:
            status = "high"
        
        # Determine trend
        trend = "stable"
        if len(values) >= 2:
            first_half_avg = sum(values[:len(values)//2]) / max(1, len(values)//2)
            second_half_avg = sum(values[len(values)//2:]) / max(1, len(values) - len(values)//2)
            if second_half_avg > first_half_avg * 1.05:
                trend = "increasing"
            elif second_half_avg < first_half_avg * 0.95:
                trend = "decreasing"
        
        # Build ref range string
        ref_range = None
        if ref_low is not None and ref_high is not None:
            ref_range = f"{ref_low}-{ref_high} {units}"
        elif ref_low is not None:
            ref_range = f">{ref_low} {units}"
        elif ref_high is not None:
            ref_range = f"<{ref_high} {units}"
        
        marker_summaries.append({
            'marker_id': marker_id,
            'marker_display': data['display_name'],
            'latest_value': latest,
            'units': units,
            'ref_range': ref_range,
            'status': status,
            'trend': trend
        })
        
        # Build summary text
        if len(values) >= 2:
            delta = ((values[-1] - values[0]) / abs(values[0]) * 100) if values[0] != 0 else 0
            trend_desc = "stable"
            if delta > 5:
                trend_desc = f"increased by {abs(delta):.1f}%"
            elif delta < -5:
                trend_desc = f"decreased by {abs(delta):.1f}%"
            summary.append(f"{data['display_name']}: {trend_desc} (from {values[0]} to {values[-1]} {units})")
            trends_parts.append(f"{data['display_name']}: {trend_desc}")
        else:
            status_text = "within range" if status == "normal" else f"{status} ({status} range)"
            summary.append(f"{data['display_name']}: {latest} {units} ({status_text})")
            trends_parts.append(f"{data['display_name']}: single value, {status}")
    
    # Generate questions using AI
    provider = get_ai_provider()
    trends_summary = "; ".join(trends_parts)
    
    questions_result = provider.generate_questions(
        selected_markers=list(markers_data.keys()),
        trends_summary=trends_summary
    )
    
    return VisitBriefResponse(
        summary=summary,
        questions=questions_result['questions'],
        disclaimer=questions_result['disclaimer'],
        marker_summaries=marker_summaries
    )
