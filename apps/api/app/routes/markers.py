from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import Optional, List
from datetime import datetime

from app.database import get_db
from app.models import User, MarkerDictionary, LabResult, Report
from app.schemas import MarkerSearchResponse, MarkerDictionaryResponse, LabResultResponse
from app.auth import get_current_user
from app.normalizer import load_marker_dictionary

router = APIRouter(prefix="/markers", tags=["Markers"])


@router.get("/search", response_model=MarkerSearchResponse)
def search_markers(
    q: str = Query(..., min_length=1),
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """Search markers by name or synonym."""
    q_lower = q.lower()
    markers_dict = load_marker_dictionary()
    
    results = []
    for marker_id, marker in markers_dict.items():
        score = 0
        
        # Check display name
        if q_lower in marker['display_name'].lower():
            score = 100 if marker['display_name'].lower().startswith(q_lower) else 50
        
        # Check marker_id
        if q_lower in marker_id:
            score = max(score, 80 if marker_id.startswith(q_lower) else 40)
        
        # Check synonyms
        for synonym in marker.get('synonyms', []):
            if q_lower in synonym.lower():
                score = max(score, 90 if synonym.lower().startswith(q_lower) else 45)
                break
        
        if score > 0:
            results.append((score, marker))
    
    # Sort by score descending
    results.sort(key=lambda x: x[0], reverse=True)
    
    # Convert to response format
    markers = [
        MarkerDictionaryResponse(
            marker_id=m['marker_id'],
            display_name=m['display_name'],
            category=m.get('category'),
            synonyms=m.get('synonyms', []),
            typical_units=m.get('typical_units'),
            us_units=m.get('us_units'),
            si_units=m.get('si_units'),
            description_stub=m.get('description_stub'),
            ref_low_typical=m.get('ref_low_typical'),
            ref_high_typical=m.get('ref_high_typical')
        )
        for _, m in results[:limit]
    ]
    
    return MarkerSearchResponse(markers=markers)


@router.get("/{marker_id}", response_model=MarkerDictionaryResponse)
def get_marker(marker_id: str, db: Session = Depends(get_db)):
    """Get marker information by ID."""
    markers_dict = load_marker_dictionary()
    marker = markers_dict.get(marker_id)
    
    if not marker:
        raise HTTPException(status_code=404, detail="Marker not found")
    
    return MarkerDictionaryResponse(
        marker_id=marker['marker_id'],
        display_name=marker['display_name'],
        category=marker.get('category'),
        synonyms=marker.get('synonyms', []),
        typical_units=marker.get('typical_units'),
        us_units=marker.get('us_units'),
        si_units=marker.get('si_units'),
        description_stub=marker.get('description_stub'),
        ref_low_typical=marker.get('ref_low_typical'),
        ref_high_typical=marker.get('ref_high_typical')
    )


@router.get("", response_model=MarkerSearchResponse)
def list_markers(
    category: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """List all markers, optionally filtered by category."""
    markers_dict = load_marker_dictionary()
    
    results = []
    for marker_id, marker in markers_dict.items():
        if category and marker.get('category', '').lower() != category.lower():
            continue
        
        results.append(MarkerDictionaryResponse(
            marker_id=marker['marker_id'],
            display_name=marker['display_name'],
            category=marker.get('category'),
            synonyms=marker.get('synonyms', []),
            typical_units=marker.get('typical_units'),
            us_units=marker.get('us_units'),
            si_units=marker.get('si_units'),
            description_stub=marker.get('description_stub'),
            ref_low_typical=marker.get('ref_low_typical'),
            ref_high_typical=marker.get('ref_high_typical')
        ))
    
    # Sort by display name
    results.sort(key=lambda x: x.display_name)
    
    return MarkerSearchResponse(markers=results[:limit])


@router.get("/categories/list")
def list_categories(db: Session = Depends(get_db)):
    """List all marker categories."""
    markers_dict = load_marker_dictionary()
    
    categories = set()
    for marker in markers_dict.values():
        if marker.get('category'):
            categories.add(marker['category'])
    
    return {"categories": sorted(list(categories))}


@router.get("/{marker_id}/timeline", response_model=List[LabResultResponse])
def get_marker_timeline(
    marker_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    from_date: Optional[str] = Query(None, alias="from"),
    to_date: Optional[str] = Query(None, alias="to"),
):
    """Get timeline of results for a specific marker."""
    query = (
        db.query(LabResult)
        .join(Report)
        .filter(
            LabResult.user_id == current_user.id,
            LabResult.marker_id == marker_id,
            Report.status == "approved"
        )
    )
    
    if from_date:
        try:
            from_dt = datetime.fromisoformat(from_date)
            query = query.filter(LabResult.collected_date >= from_dt)
        except ValueError:
            pass
    
    if to_date:
        try:
            to_dt = datetime.fromisoformat(to_date)
            query = query.filter(LabResult.collected_date <= to_dt)
        except ValueError:
            pass
    
    results = query.order_by(desc(LabResult.collected_date)).all()
    
    return [
        LabResultResponse(
            id=str(r.id),
            report_id=str(r.report_id),
            marker_id=r.marker_id,
            marker_display=r.marker_display,
            value=r.value,
            value_text=r.value_text,
            units=r.units,
            ref_low=r.ref_low,
            ref_high=r.ref_high,
            collected_date=r.collected_date.isoformat() if r.collected_date else None,
            notes=r.notes,
            is_approved=r.is_approved,
        )
        for r in results
    ]
