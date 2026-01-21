import pytest
from app.ai_service import (
    MockAIProvider,
    contains_unsafe_content,
    SAFETY_DISCLAIMER
)


class TestMockAIProvider:
    """Tests for the mock AI provider."""
    
    def setup_method(self):
        self.provider = MockAIProvider()
    
    def test_explain_marker_returns_all_fields(self):
        """Test that explain_marker returns all required fields."""
        result = self.provider.explain_marker(
            marker_id="glucose_fasting",
            recent_values=[95, 98, 102],
            ref_low=70,
            ref_high=100,
            units="mg/dL"
        )
        
        assert "explanation" in result
        assert "what_it_means" in result
        assert "when_to_ask_doctor" in result
        assert "disclaimer" in result
    
    def test_explain_marker_includes_disclaimer(self):
        """Test that explanation includes safety disclaimer."""
        result = self.provider.explain_marker(
            marker_id="ldl_cholesterol",
            recent_values=[110],
            ref_low=0,
            ref_high=100,
            units="mg/dL"
        )
        
        assert "disclaimer" in result["disclaimer"].lower() or "medical advice" in result["disclaimer"].lower()
    
    def test_explain_marker_detects_high_value(self):
        """Test that explanation acknowledges high values."""
        result = self.provider.explain_marker(
            marker_id="ldl_cholesterol",
            recent_values=[150],
            ref_low=0,
            ref_high=100,
            units="mg/dL"
        )
        
        assert "above" in result["explanation"].lower() or "outside" in result["explanation"].lower()
    
    def test_explain_marker_detects_low_value(self):
        """Test that explanation acknowledges low values."""
        result = self.provider.explain_marker(
            marker_id="hemoglobin",
            recent_values=[10],
            ref_low=12,
            ref_high=17.5,
            units="g/dL"
        )
        
        assert "below" in result["explanation"].lower() or "outside" in result["explanation"].lower()
    
    def test_explain_marker_within_range(self):
        """Test that explanation acknowledges normal values."""
        result = self.provider.explain_marker(
            marker_id="glucose_fasting",
            recent_values=[85],
            ref_low=70,
            ref_high=100,
            units="mg/dL"
        )
        
        assert "within" in result["explanation"].lower() or "typical" in result["explanation"].lower()
    
    def test_generate_questions_returns_list(self):
        """Test that generate_questions returns a list."""
        result = self.provider.generate_questions(
            selected_markers=["glucose_fasting", "hba1c"],
            trends_summary="glucose increased 5%"
        )
        
        assert "questions" in result
        assert isinstance(result["questions"], list)
        assert len(result["questions"]) > 0
    
    def test_generate_questions_includes_disclaimer(self):
        """Test that questions include disclaimer."""
        result = self.provider.generate_questions(
            selected_markers=["ldl_cholesterol"],
            trends_summary="LDL increased"
        )
        
        assert "disclaimer" in result


class TestSafetyFilters:
    """Tests for AI safety content filters."""
    
    def test_detects_diagnosis_language(self):
        """Test detection of diagnosis language."""
        unsafe_texts = [
            "You have diabetes",
            "This indicates that you have heart disease",
            "The diagnosis is hypertension",
            "You are diagnosed with anemia"
        ]
        
        for text in unsafe_texts:
            assert contains_unsafe_content(text) == True, f"Should detect: {text}"
    
    def test_detects_medication_advice(self):
        """Test detection of medication recommendations."""
        unsafe_texts = [
            "You should take medication for this",
            "I prescribe metformin",
            "Get a prescription for statins"
        ]
        
        for text in unsafe_texts:
            assert contains_unsafe_content(text) == True, f"Should detect: {text}"
    
    def test_detects_urgent_language(self):
        """Test detection of urgent/alarming language."""
        unsafe_texts = [
            "You must immediately go to the hospital",
            "Call 911 right now",
            "This is a medical emergency"
        ]
        
        for text in unsafe_texts:
            assert contains_unsafe_content(text) == True, f"Should detect: {text}"
    
    def test_allows_safe_content(self):
        """Test that safe content is allowed."""
        safe_texts = [
            "Your glucose level is within the typical range",
            "Consider discussing this with your healthcare provider",
            "This marker measures blood sugar levels",
            "You may want to ask your doctor about follow-up testing",
            "Values outside the reference range can have many causes"
        ]
        
        for text in safe_texts:
            assert contains_unsafe_content(text) == False, f"Should allow: {text}"
    
    def test_safety_disclaimer_present(self):
        """Test that safety disclaimer exists and has key elements."""
        assert "not medical advice" in SAFETY_DISCLAIMER.lower()
        assert "healthcare provider" in SAFETY_DISCLAIMER.lower() or "clinician" in SAFETY_DISCLAIMER.lower()


class TestAIResponseSafety:
    """Integration tests for AI response safety."""
    
    def setup_method(self):
        self.provider = MockAIProvider()
    
    def test_explanation_never_diagnoses(self):
        """Test that explanations never contain diagnosis language."""
        markers = ["glucose_fasting", "ldl_cholesterol", "tsh", "hemoglobin"]
        
        for marker_id in markers:
            result = self.provider.explain_marker(
                marker_id=marker_id,
                recent_values=[999],  # Extreme value
                ref_low=0,
                ref_high=10,
                units="units"
            )
            
            full_response = " ".join([
                result["explanation"],
                result["what_it_means"],
                result["when_to_ask_doctor"]
            ])
            
            assert not contains_unsafe_content(full_response), \
                f"Unsafe content in response for {marker_id}"
    
    def test_questions_never_prescribe(self):
        """Test that generated questions never prescribe treatment."""
        result = self.provider.generate_questions(
            selected_markers=["glucose_fasting", "hba1c", "insulin_fasting"],
            trends_summary="All markers significantly elevated"
        )
        
        for question in result["questions"]:
            assert "prescribe" not in question.lower()
            assert "take medication" not in question.lower()
            assert "you must" not in question.lower()
