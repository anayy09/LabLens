import re
from typing import List, Optional
from openai import OpenAI
from app.config import settings
from app.normalizer import get_marker_info


# Safety disclaimer that must be included in all responses
SAFETY_DISCLAIMER = """
**Important Disclaimer:** This information is for educational purposes only and is not medical advice. 
Lab results should always be interpreted by a qualified healthcare provider who knows your complete medical history. 
Do not make any medical decisions based solely on this information. Always consult your clinician.
"""

# System prompt that enforces safety
SYSTEM_PROMPT = """You are a helpful health education assistant that explains lab test results in plain English.

CRITICAL SAFETY RULES - You MUST follow these:
1. NEVER provide a diagnosis or suggest what condition the user might have
2. NEVER recommend medications, supplements, or treatments
3. NEVER use urgent language like "you must", "immediately", or "emergency"
4. NEVER say results are "dangerous" or "critical" - use "outside the typical range"
5. ALWAYS suggest the user "discuss with your clinician" or "talk to your healthcare provider"
6. ALWAYS remind users that you provide general education, not personalized medical advice
7. Keep explanations factual and educational
8. If a value seems significantly abnormal, gently suggest discussing it with a healthcare provider without causing alarm

You explain:
- What the marker measures in simple terms
- What the typical reference range means
- General factors that can affect results
- Questions the user might want to ask their doctor

You do NOT:
- Diagnose conditions
- Recommend treatments
- Interpret results in the context of specific diseases
- Provide personalized medical advice"""


class MockAIProvider:
    """Deterministic mock AI provider for when API key is not set."""
    
    def explain_marker(
        self,
        marker_id: str,
        recent_values: List[float],
        ref_low: Optional[float],
        ref_high: Optional[float],
        units: Optional[str]
    ) -> dict:
        """Generate a mock explanation for a marker."""
        marker_info = get_marker_info(marker_id)
        display_name = marker_info['display_name'] if marker_info else marker_id.replace('_', ' ').title()
        description = marker_info.get('description_stub', 'a common laboratory test') if marker_info else 'a laboratory test'
        
        latest_value = recent_values[-1] if recent_values else 0
        is_low = ref_low is not None and latest_value < ref_low
        is_high = ref_high is not None and latest_value > ref_high
        
        status = "within the typical reference range"
        if is_low:
            status = "below the typical reference range"
        elif is_high:
            status = "above the typical reference range"
        
        explanation = f"{display_name} {description}. Your most recent value of {latest_value} {units or ''} is {status}."
        
        what_it_means = f"This test helps healthcare providers understand how your body is functioning. "
        if is_low or is_high:
            what_it_means += "Values outside the typical range can have many causes and don't necessarily indicate a problem. "
        what_it_means += "Your healthcare provider can best interpret this result in the context of your overall health."
        
        when_to_ask = "Consider discussing this result with your clinician if you have questions. "
        if is_low or is_high:
            when_to_ask += f"Since your value is {status}, you may want to ask your healthcare provider about what factors might contribute to this and whether any follow-up is recommended."
        
        return {
            "explanation": explanation,
            "what_it_means": what_it_means,
            "when_to_ask_doctor": when_to_ask,
            "disclaimer": SAFETY_DISCLAIMER.strip()
        }
    
    def generate_questions(
        self,
        selected_markers: List[str],
        trends_summary: str
    ) -> dict:
        """Generate mock questions for a clinician visit."""
        questions = [
            "What do these lab results mean for my overall health?",
            "Are there any lifestyle changes that might help improve these values?",
            "How often should I have these tests repeated?",
            "Are there any other tests you would recommend based on these results?",
            "What are the most important things I should be monitoring?",
        ]
        
        # Add marker-specific questions
        for marker_id in selected_markers[:3]:
            marker_info = get_marker_info(marker_id)
            display_name = marker_info['display_name'] if marker_info else marker_id.replace('_', ' ').title()
            questions.append(f"Can you explain what my {display_name} results indicate?")
        
        return {
            "questions": questions[:7],
            "disclaimer": SAFETY_DISCLAIMER.strip()
        }


class OpenAIProvider:
    """AI provider using OpenAI-compatible API."""
    
    def __init__(self):
        self.client = OpenAI(
            api_key=settings.ai_api_key,
            base_url=settings.ai_base_url
        )
        self.model = settings.ai_model
    
    def _filter_unsafe_content(self, text: str) -> str:
        """Filter out unsafe content from AI responses."""
        # Patterns to remove
        unsafe_patterns = [
            r'\b(you have|you might have|you probably have|indicates? that you have)\b',
            r'\b(you must|you need to immediately|emergency|critical|dangerous)\b',
            r'\b(take|start taking|stop taking|prescribe|medication|supplement|drug)\b',
            r'\b(diagnos(is|e|ed|ing)|disease|condition|disorder)\b',
        ]
        
        result = text
        for pattern in unsafe_patterns:
            matches = re.findall(pattern, result, re.IGNORECASE)
            if matches:
                # Replace with safer alternatives
                result = re.sub(
                    r'\byou have\b',
                    'your results show',
                    result,
                    flags=re.IGNORECASE
                )
                result = re.sub(
                    r'\byou must\b',
                    'you may want to',
                    result,
                    flags=re.IGNORECASE
                )
                result = re.sub(
                    r'\b(emergency|critical|dangerous)\b',
                    'notable',
                    result,
                    flags=re.IGNORECASE
                )
        
        return result
    
    def explain_marker(
        self,
        marker_id: str,
        recent_values: List[float],
        ref_low: Optional[float],
        ref_high: Optional[float],
        units: Optional[str]
    ) -> dict:
        """Generate an explanation for a marker using AI."""
        marker_info = get_marker_info(marker_id)
        display_name = marker_info['display_name'] if marker_info else marker_id.replace('_', ' ').title()
        
        values_str = ", ".join([f"{v}" for v in recent_values])
        ref_range_str = ""
        if ref_low is not None and ref_high is not None:
            ref_range_str = f"Reference range: {ref_low} - {ref_high} {units or ''}"
        elif ref_low is not None:
            ref_range_str = f"Reference range: > {ref_low} {units or ''}"
        elif ref_high is not None:
            ref_range_str = f"Reference range: < {ref_high} {units or ''}"
        
        prompt = f"""Please explain the following lab result in plain English:

Marker: {display_name}
Recent values: {values_str} {units or ''}
{ref_range_str}

Provide your response in this exact format:
EXPLANATION: (2-3 sentences explaining what this marker measures)
WHAT_IT_MEANS: (2-3 sentences about what the values generally indicate, without diagnosing)
WHEN_TO_ASK: (1-2 sentences about when to discuss with a healthcare provider)

Remember: Do not diagnose, do not recommend treatments, do not use alarming language."""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=500
            )
            
            content = response.choices[0].message.content
            content = self._filter_unsafe_content(content)
            
            # Parse response
            explanation = ""
            what_it_means = ""
            when_to_ask = ""
            
            if "EXPLANATION:" in content:
                parts = content.split("EXPLANATION:")[1]
                if "WHAT_IT_MEANS:" in parts:
                    explanation = parts.split("WHAT_IT_MEANS:")[0].strip()
                    parts = parts.split("WHAT_IT_MEANS:")[1]
                    if "WHEN_TO_ASK:" in parts:
                        what_it_means = parts.split("WHEN_TO_ASK:")[0].strip()
                        when_to_ask = parts.split("WHEN_TO_ASK:")[1].strip()
                    else:
                        what_it_means = parts.strip()
                else:
                    explanation = parts.strip()
            else:
                explanation = content
            
            return {
                "explanation": explanation or content,
                "what_it_means": what_it_means or "Please discuss with your healthcare provider for personalized interpretation.",
                "when_to_ask_doctor": when_to_ask or "Consider discussing these results at your next appointment.",
                "disclaimer": SAFETY_DISCLAIMER.strip()
            }
            
        except Exception as e:
            # Fall back to mock provider on error
            mock = MockAIProvider()
            return mock.explain_marker(marker_id, recent_values, ref_low, ref_high, units)
    
    def generate_questions(
        self,
        selected_markers: List[str],
        trends_summary: str
    ) -> dict:
        """Generate questions for a clinician visit using AI."""
        marker_names = []
        for marker_id in selected_markers:
            marker_info = get_marker_info(marker_id)
            name = marker_info['display_name'] if marker_info else marker_id.replace('_', ' ').title()
            marker_names.append(name)
        
        prompt = f"""Based on these lab markers and trends, generate 5-7 helpful questions a patient could ask their healthcare provider:

Markers: {', '.join(marker_names)}
Trends summary: {trends_summary}

Generate thoughtful questions that:
1. Help the patient understand their results
2. Explore potential lifestyle factors
3. Discuss monitoring and follow-up
4. Are open-ended and not leading toward specific diagnoses

Format: Return only a numbered list of questions, one per line."""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=400
            )
            
            content = response.choices[0].message.content
            content = self._filter_unsafe_content(content)
            
            # Parse questions
            lines = content.strip().split('\n')
            questions = []
            for line in lines:
                line = line.strip()
                if line and (line[0].isdigit() or line.startswith('-')):
                    # Remove number or bullet
                    question = re.sub(r'^[\d\.\-\)\s]+', '', line).strip()
                    if question and '?' in question:
                        questions.append(question)
            
            if not questions:
                questions = [content]
            
            return {
                "questions": questions[:7],
                "disclaimer": SAFETY_DISCLAIMER.strip()
            }
            
        except Exception as e:
            # Fall back to mock provider on error
            mock = MockAIProvider()
            return mock.generate_questions(selected_markers, trends_summary)


def get_ai_provider():
    """Get the appropriate AI provider based on configuration."""
    if settings.ai_api_key:
        return OpenAIProvider()
    return MockAIProvider()


def contains_unsafe_content(text: str) -> bool:
    """Check if text contains unsafe medical content."""
    unsafe_patterns = [
        r'\b(diagnos(is|e|ed)|you have [a-z]+ disease)\b',
        r'\b(take [a-z]+ medication|prescribe|prescription)\b',
        r'\b(you must immediately|emergency room|call 911)\b',
        r'\b(will cause|will lead to|will result in) (death|harm|damage)\b',
    ]
    
    for pattern in unsafe_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            return True
    return False
