import pytest
from datetime import date
from app.normalizer import (
    normalize_marker_name,
    normalize_units,
    is_out_of_range,
    calculate_delta,
    detect_trend,
    DuplicateHandler
)


class TestNormalization:
    """Tests for marker normalization."""
    
    def test_normalize_known_marker(self):
        """Test normalizing a known marker name."""
        marker_id, display = normalize_marker_name("LDL Cholesterol")
        assert marker_id == "ldl_cholesterol"
        assert display == "LDL Cholesterol"
    
    def test_normalize_synonym(self):
        """Test normalizing a marker by synonym."""
        marker_id, display = normalize_marker_name("HbA1c")
        assert marker_id == "hba1c"
        assert display == "Hemoglobin A1c"
    
    def test_normalize_case_insensitive(self):
        """Test case-insensitive normalization."""
        marker_id, display = normalize_marker_name("GLUCOSE FASTING")
        assert marker_id == "glucose_fasting"
    
    def test_normalize_unknown_marker(self):
        """Test normalizing an unknown marker."""
        marker_id, display = normalize_marker_name("Some Unknown Test")
        assert marker_id == "some_unknown_test"
        assert display == "Some Unknown Test"
    
    def test_normalize_empty_string(self):
        """Test normalizing empty string."""
        marker_id, display = normalize_marker_name("")
        assert marker_id == "unknown"


class TestUnitNormalization:
    """Tests for unit normalization."""
    
    def test_normalize_mg_dl(self):
        """Test normalizing mg/dL variations."""
        assert normalize_units("mg/dl", "glucose") == "mg/dL"
        assert normalize_units("MG/DL", "glucose") == "mg/dL"
        assert normalize_units("mg/DL", "glucose") == "mg/dL"
    
    def test_normalize_meq_l(self):
        """Test normalizing mEq/L variations."""
        assert normalize_units("meq/l", "sodium") == "mEq/L"
        assert normalize_units("MEQ/L", "sodium") == "mEq/L"
    
    def test_normalize_percentage(self):
        """Test normalizing percentage variations."""
        assert normalize_units("percent", "hba1c") == "%"
        assert normalize_units("pct", "hba1c") == "%"
    
    def test_unknown_unit_passthrough(self):
        """Test that unknown units pass through unchanged."""
        assert normalize_units("weird_unit", "test") == "weird_unit"


class TestOutOfRange:
    """Tests for out-of-range detection."""
    
    def test_within_range(self):
        """Test value within range."""
        assert is_out_of_range(95, 70, 100) == False
    
    def test_below_range(self):
        """Test value below range."""
        assert is_out_of_range(60, 70, 100) == True
    
    def test_above_range(self):
        """Test value above range."""
        assert is_out_of_range(110, 70, 100) == True
    
    def test_at_boundary(self):
        """Test values at boundaries."""
        assert is_out_of_range(70, 70, 100) == False
        assert is_out_of_range(100, 70, 100) == False
    
    def test_no_ref_low(self):
        """Test with no lower reference."""
        assert is_out_of_range(50, None, 100) == False
        assert is_out_of_range(110, None, 100) == True
    
    def test_no_ref_high(self):
        """Test with no upper reference."""
        assert is_out_of_range(80, 70, None) == False
        assert is_out_of_range(60, 70, None) == True


class TestDeltaCalculation:
    """Tests for delta/change calculation."""
    
    def test_increase(self):
        """Test percentage increase."""
        delta = calculate_delta(110, 100)
        assert delta == 10.0
    
    def test_decrease(self):
        """Test percentage decrease."""
        delta = calculate_delta(90, 100)
        assert delta == -10.0
    
    def test_no_change(self):
        """Test no change."""
        delta = calculate_delta(100, 100)
        assert delta == 0.0
    
    def test_from_zero(self):
        """Test change from zero."""
        delta = calculate_delta(10, 0)
        assert delta == 100


class TestTrendDetection:
    """Tests for trend detection."""
    
    def test_upward_trend(self):
        """Test detecting upward trend."""
        values = [100, 105, 110, 115, 120]
        assert detect_trend(values) == "up"
    
    def test_downward_trend(self):
        """Test detecting downward trend."""
        values = [120, 115, 110, 105, 100]
        assert detect_trend(values) == "down"
    
    def test_stable_trend(self):
        """Test detecting stable trend."""
        values = [100, 101, 99, 100, 101]
        assert detect_trend(values) == "stable"
    
    def test_single_value(self):
        """Test with single value."""
        assert detect_trend([100]) == "stable"
    
    def test_empty_list(self):
        """Test with empty list."""
        assert detect_trend([]) == "stable"


class TestDuplicateHandling:
    """Tests for duplicate result handling."""
    
    def test_no_duplicate(self):
        """Test when no duplicate exists."""
        handler = DuplicateHandler()
        existing = [
            {"marker_id": "glucose", "collected_date": date(2024, 1, 1), "value": 95}
        ]
        
        is_dup, existing_result = handler.check_duplicate(
            existing, "ldl", date(2024, 1, 1), 110
        )
        
        assert is_dup == False
        assert existing_result is None
        assert len(handler.get_conflicts()) == 0
    
    def test_duplicate_detected(self):
        """Test when duplicate is detected."""
        handler = DuplicateHandler()
        existing = [
            {"marker_id": "glucose", "collected_date": date(2024, 1, 1), "value": 95}
        ]
        
        is_dup, existing_result = handler.check_duplicate(
            existing, "glucose", date(2024, 1, 1), 100
        )
        
        assert is_dup == True
        assert existing_result is not None
        assert existing_result["value"] == 95
        assert len(handler.get_conflicts()) == 1
    
    def test_same_marker_different_date(self):
        """Test same marker on different date is not duplicate."""
        handler = DuplicateHandler()
        existing = [
            {"marker_id": "glucose", "collected_date": date(2024, 1, 1), "value": 95}
        ]
        
        is_dup, _ = handler.check_duplicate(
            existing, "glucose", date(2024, 1, 2), 100
        )
        
        assert is_dup == False
    
    def test_clear_conflicts(self):
        """Test clearing conflict list."""
        handler = DuplicateHandler()
        existing = [
            {"marker_id": "glucose", "collected_date": date(2024, 1, 1), "value": 95}
        ]
        
        handler.check_duplicate(existing, "glucose", date(2024, 1, 1), 100)
        assert len(handler.get_conflicts()) == 1
        
        handler.clear_conflicts()
        assert len(handler.get_conflicts()) == 0
