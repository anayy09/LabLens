from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from typing import Optional, List
from datetime import date, timedelta

from app.database import get_db
from app.models import User, LabResult, Report, MarkerDictionary
from app.schemas import (
    LabResultResponse, 
    LabResultUpdate, 
    LabResultListResponse,
    MarkerSearchResponse,
    MarkerDictionaryResponse,
    MarkerTimeline,
    MarkerTimelinePoint
)
from app.auth import get_current_user
from app.normalizer import is_out_of_range, calculate_delta, detect_trend

router = APIRouter(prefix="/results", tags=["Lab Results"])


@router.get("", response_model=LabResultListResponse)
def list_results(
    marker_id: Optional[str] = None,
    from_date: Optional[date] = Query(None, alias="from"),
    to_date: Optional[date] = Query(None, alias="to"),
    approved_only: bool = True,
    limit: int = 100,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List lab results with optional filters."""
    query = db.query(LabResult).filter(LabResult.user_id == current_user.id)
    
    if approved_only:
        query = query.filter(LabResult.is_approved == True)
    
    if marker_id:
        query = query.filter(LabResult.marker_id == marker_id)
    
    if from_date:
        query = query.filter(LabResult.collected_date >= from_date)
    
    if to_date:
        query = query.filter(LabResult.collected_date <= to_date)
    
    total = query.count()
    results = query.order_by(
        LabResult.collected_date.desc(),
        LabResult.marker_display
    ).offset(offset).limit(limit).all()
    
    # Add computed fields
    result_responses = []
    for result in results:
        response = LabResultResponse.model_validate(result)
        response.is_out_of_range = is_out_of_range(result.value, result.ref_low, result.ref_high)
        
        # Calculate delta from previous
        previous = db.query(LabResult).filter(
            LabResult.user_id == current_user.id,
            LabResult.marker_id == result.marker_id,
            LabResult.collected_date < result.collected_date,
            LabResult.is_approved == True
        ).order_by(LabResult.collected_date.desc()).first()
        
        if previous:
            response.delta_from_previous = calculate_delta(result.value, previous.value)
        
        result_responses.append(response)
    
    return LabResultListResponse(results=result_responses, total=total)


@router.get("/{result_id}", response_model=LabResultResponse)
def get_result(
    result_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific lab result."""
    result = db.query(LabResult).filter(
        LabResult.id == result_id,
        LabResult.user_id == current_user.id
    ).first()
    
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Result not found"
        )
    
    response = LabResultResponse.model_validate(result)
    response.is_out_of_range = is_out_of_range(result.value, result.ref_low, result.ref_high)
    
    return response


@router.patch("/{result_id}", response_model=LabResultResponse)
def update_result(
    result_id: str,
    update_data: LabResultUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update a lab result (for review/edit flow)."""
    result = db.query(LabResult).filter(
        LabResult.id == result_id,
        LabResult.user_id == current_user.id
    ).first()
    
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Result not found"
        )
    
    # Update fields
    update_dict = update_data.model_dump(exclude_unset=True)
    for key, value in update_dict.items():
        setattr(result, key, value)
    
    db.commit()
    db.refresh(result)
    
    response = LabResultResponse.model_validate(result)
    response.is_out_of_range = is_out_of_range(result.value, result.ref_low, result.ref_high)
    
    return response


@router.delete("/{result_id}")
def delete_result(
    result_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a lab result."""
    result = db.query(LabResult).filter(
        LabResult.id == result_id,
        LabResult.user_id == current_user.id
    ).first()
    
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Result not found"
        )
    
    db.delete(result)
    db.commit()
    
    return {"message": "Result deleted successfully"}


@router.get("/timeline/{marker_id}", response_model=MarkerTimeline)
def get_marker_timeline(
    marker_id: str,
    from_date: Optional[date] = Query(None, alias="from"),
    to_date: Optional[date] = Query(None, alias="to"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get timeline data for a specific marker."""
    query = db.query(LabResult).filter(
        LabResult.user_id == current_user.id,
        LabResult.marker_id == marker_id,
        LabResult.is_approved == True
    )
    
    if from_date:
        query = query.filter(LabResult.collected_date >= from_date)
    
    if to_date:
        query = query.filter(LabResult.collected_date <= to_date)
    
    results = query.order_by(LabResult.collected_date).all()
    
    if not results:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No results found for this marker"
        )
    
    # Build timeline points
    points = []
    values = []
    for result in results:
        values.append(result.value)
        points.append(MarkerTimelinePoint(
            date=result.collected_date,
            value=result.value,
            units=result.units,
            ref_low=result.ref_low,
            ref_high=result.ref_high,
            report_id=result.report_id,
            is_out_of_range=is_out_of_range(result.value, result.ref_low, result.ref_high)
        ))
    
    latest = results[-1]
    
    return MarkerTimeline(
        marker_id=marker_id,
        marker_display=latest.marker_display,
        points=points,
        latest_value=latest.value,
        latest_date=latest.collected_date,
        min_value=min(values),
        max_value=max(values),
        trend=detect_trend(values)
    )
