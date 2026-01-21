import json
import os
import re
from typing import Optional, List, Dict, Tuple
from datetime import date

# Load marker dictionary
MARKER_DICT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "packages", "shared", "marker_dictionary.json"
)

# Fallback to workspace root relative path
if not os.path.exists(MARKER_DICT_PATH):
    # Try from workspace root (apps/api -> ../.. -> workspace)
    alt_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))),
        "packages", "shared", "marker_dictionary.json"
    )
    if os.path.exists(alt_path):
        MARKER_DICT_PATH = alt_path
    else:
        # Docker fallback
        MARKER_DICT_PATH = "/app/packages/shared/marker_dictionary.json"

_marker_cache: Optional[Dict] = None


def load_marker_dictionary() -> Dict:
    """Load and cache the marker dictionary."""
    global _marker_cache
    if _marker_cache is None:
        try:
            with open(MARKER_DICT_PATH, 'r') as f:
                data = json.load(f)
                _marker_cache = {m['marker_id']: m for m in data['markers']}
        except FileNotFoundError:
            # Return empty dict if file not found (tests may not have it)
            _marker_cache = {}
    return _marker_cache


def normalize_marker_name(name: str) -> Tuple[str, str]:
    """
    Normalize a marker name to its canonical ID.
    Returns (marker_id, display_name).
    """
    if not name:
        return ("unknown", name or "Unknown")
    
    name_lower = name.lower().strip()
    markers = load_marker_dictionary()
    
    # Direct match on marker_id
    if name_lower in markers:
        return (name_lower, markers[name_lower]['display_name'])
    
    # Check display_name match
    for marker_id, marker in markers.items():
        if marker['display_name'].lower() == name_lower:
            return (marker_id, marker['display_name'])
    
    # Check synonyms
    for marker_id, marker in markers.items():
        synonyms = [s.lower() for s in marker.get('synonyms', [])]
        if name_lower in synonyms:
            return (marker_id, marker['display_name'])
    
    # Partial match on synonyms (for variations)
    for marker_id, marker in markers.items():
        synonyms = [s.lower() for s in marker.get('synonyms', [])]
        for syn in synonyms:
            if syn in name_lower or name_lower in syn:
                return (marker_id, marker['display_name'])
    
    # No match found - create a normalized ID from the name
    normalized_id = re.sub(r'[^a-z0-9]+', '_', name_lower).strip('_')
    return (normalized_id, name)


def normalize_units(units: str, marker_id: str) -> str:
    """Normalize units to a standard format."""
    if not units:
        return units
    
    # Common unit normalizations
    unit_map = {
        'mg/dl': 'mg/dL',
        'mg/DL': 'mg/dL',
        'MG/DL': 'mg/dL',
        'g/dl': 'g/dL',
        'g/DL': 'g/dL',
        'G/DL': 'g/dL',
        'ng/ml': 'ng/mL',
        'ng/ML': 'ng/mL',
        'NG/ML': 'ng/mL',
        'pg/ml': 'pg/mL',
        'pg/ML': 'pg/mL',
        'ug/dl': 'ug/dL',
        'μg/dl': 'ug/dL',
        'mcg/dl': 'ug/dL',
        'meq/l': 'mEq/L',
        'mEq/l': 'mEq/L',
        'MEQ/L': 'mEq/L',
        'mmol/l': 'mmol/L',
        'MMOL/L': 'mmol/L',
        'u/l': 'U/L',
        'U/l': 'U/L',
        'iu/l': 'IU/L',
        'IU/l': 'IU/L',
        'miu/l': 'mIU/L',
        'mIU/l': 'mIU/L',
        'k/ul': 'K/uL',
        'K/UL': 'K/uL',
        'K/μL': 'K/uL',
        'm/ul': 'M/uL',
        'M/UL': 'M/uL',
        'M/μL': 'M/uL',
        'x10^9/l': 'x10^9/L',
        'x10^12/l': 'x10^12/L',
        'percent': '%',
        'pct': '%',
    }
    
    return unit_map.get(units, units)


def get_marker_info(marker_id: str) -> Optional[Dict]:
    """Get marker information from the dictionary."""
    markers = load_marker_dictionary()
    return markers.get(marker_id)


def is_out_of_range(value: float, ref_low: Optional[float], ref_high: Optional[float]) -> bool:
    """Check if a value is outside the reference range."""
    if ref_low is not None and value < ref_low:
        return True
    if ref_high is not None and value > ref_high:
        return True
    return False


def calculate_delta(current: float, previous: float) -> float:
    """Calculate percentage change between two values."""
    if previous == 0:
        return 0 if current == 0 else 100
    return ((current - previous) / abs(previous)) * 100


def detect_trend(values: List[float]) -> str:
    """Detect trend from a list of values (oldest to newest)."""
    if len(values) < 2:
        return "stable"
    
    # Simple linear regression
    n = len(values)
    x_mean = (n - 1) / 2
    y_mean = sum(values) / n
    
    numerator = sum((i - x_mean) * (v - y_mean) for i, v in enumerate(values))
    denominator = sum((i - x_mean) ** 2 for i in range(n))
    
    if denominator == 0:
        return "stable"
    
    slope = numerator / denominator
    
    # Relative slope (as percentage of mean)
    if y_mean == 0:
        relative_slope = 0
    else:
        relative_slope = (slope / abs(y_mean)) * 100
    
    # Threshold for trend detection (5% change per data point)
    if relative_slope > 5:
        return "up"
    elif relative_slope < -5:
        return "down"
    return "stable"


class DuplicateHandler:
    """Handle duplicate lab results (same marker, same date)."""
    
    def __init__(self):
        self.conflicts: List[Dict] = []
    
    def check_duplicate(
        self,
        existing_results: List[Dict],
        new_marker_id: str,
        new_date: date,
        new_value: float
    ) -> Tuple[bool, Optional[Dict]]:
        """
        Check if a result is a duplicate.
        Returns (is_duplicate, existing_result_if_duplicate)
        """
        for result in existing_results:
            if result['marker_id'] == new_marker_id and result['collected_date'] == new_date:
                self.conflicts.append({
                    'marker_id': new_marker_id,
                    'date': new_date,
                    'existing_value': result['value'],
                    'new_value': new_value
                })
                return (True, result)
        return (False, None)
    
    def get_conflicts(self) -> List[Dict]:
        """Get list of detected conflicts."""
        return self.conflicts
    
    def clear_conflicts(self):
        """Clear the conflict list."""
        self.conflicts = []
