"""
Seed script for LabLens demo data.
Creates a demo user with sample lab reports and results.
"""
import os
import sys
import json
from datetime import date, datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add parent to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.models import Base, User, Report, LabResult, MarkerDictionary
from app.auth import get_password_hash
from app.config import settings


def generate_demo_results():
    """Generate realistic demo lab results for 2 reports."""
    
    # Report 1: 6 months ago - baseline
    report1_date = date.today() - timedelta(days=180)
    report1_results = [
        # Metabolic Panel
        {"marker_id": "glucose_fasting", "marker_display": "Fasting Glucose", "value": 95, "units": "mg/dL", "ref_low": 70, "ref_high": 100},
        {"marker_id": "hba1c", "marker_display": "Hemoglobin A1c", "value": 5.4, "units": "%", "ref_low": 4.0, "ref_high": 5.6},
        {"marker_id": "insulin_fasting", "marker_display": "Fasting Insulin", "value": 8.2, "units": "uIU/mL", "ref_low": 2.6, "ref_high": 24.9},
        
        # Lipid Panel
        {"marker_id": "total_cholesterol", "marker_display": "Total Cholesterol", "value": 195, "units": "mg/dL", "ref_low": 0, "ref_high": 200},
        {"marker_id": "ldl_cholesterol", "marker_display": "LDL Cholesterol", "value": 118, "units": "mg/dL", "ref_low": 0, "ref_high": 100},
        {"marker_id": "hdl_cholesterol", "marker_display": "HDL Cholesterol", "value": 52, "units": "mg/dL", "ref_low": 40, "ref_high": 999},
        {"marker_id": "triglycerides", "marker_display": "Triglycerides", "value": 125, "units": "mg/dL", "ref_low": 0, "ref_high": 150},
        
        # Complete Blood Count
        {"marker_id": "hemoglobin", "marker_display": "Hemoglobin", "value": 14.5, "units": "g/dL", "ref_low": 12.0, "ref_high": 17.5},
        {"marker_id": "hematocrit", "marker_display": "Hematocrit", "value": 43.2, "units": "%", "ref_low": 36, "ref_high": 50},
        {"marker_id": "wbc", "marker_display": "White Blood Cell Count", "value": 6.8, "units": "K/uL", "ref_low": 4.5, "ref_high": 11.0},
        {"marker_id": "rbc", "marker_display": "Red Blood Cell Count", "value": 4.85, "units": "M/uL", "ref_low": 4.0, "ref_high": 5.5},
        {"marker_id": "platelets", "marker_display": "Platelet Count", "value": 245, "units": "K/uL", "ref_low": 150, "ref_high": 400},
        {"marker_id": "mcv", "marker_display": "MCV", "value": 89, "units": "fL", "ref_low": 80, "ref_high": 100},
        {"marker_id": "mch", "marker_display": "MCH", "value": 30, "units": "pg", "ref_low": 27, "ref_high": 33},
        {"marker_id": "mchc", "marker_display": "MCHC", "value": 33.5, "units": "g/dL", "ref_low": 32, "ref_high": 36},
        {"marker_id": "rdw", "marker_display": "RDW", "value": 13.2, "units": "%", "ref_low": 11.5, "ref_high": 14.5},
        
        # Thyroid
        {"marker_id": "tsh", "marker_display": "TSH", "value": 2.1, "units": "mIU/L", "ref_low": 0.4, "ref_high": 4.0},
        {"marker_id": "t4_free", "marker_display": "Free T4", "value": 1.2, "units": "ng/dL", "ref_low": 0.8, "ref_high": 1.8},
        
        # Kidney
        {"marker_id": "creatinine", "marker_display": "Creatinine", "value": 0.95, "units": "mg/dL", "ref_low": 0.6, "ref_high": 1.2},
        {"marker_id": "bun", "marker_display": "Blood Urea Nitrogen", "value": 15, "units": "mg/dL", "ref_low": 7, "ref_high": 20},
        {"marker_id": "egfr", "marker_display": "eGFR", "value": 98, "units": "mL/min/1.73m2", "ref_low": 90, "ref_high": 999},
        
        # Liver
        {"marker_id": "alt", "marker_display": "ALT", "value": 28, "units": "U/L", "ref_low": 7, "ref_high": 56},
        {"marker_id": "ast", "marker_display": "AST", "value": 24, "units": "U/L", "ref_low": 10, "ref_high": 40},
        {"marker_id": "alp", "marker_display": "Alkaline Phosphatase", "value": 72, "units": "U/L", "ref_low": 44, "ref_high": 147},
        {"marker_id": "bilirubin_total", "marker_display": "Total Bilirubin", "value": 0.8, "units": "mg/dL", "ref_low": 0.1, "ref_high": 1.2},
        {"marker_id": "albumin", "marker_display": "Albumin", "value": 4.2, "units": "g/dL", "ref_low": 3.5, "ref_high": 5.0},
        {"marker_id": "protein_total", "marker_display": "Total Protein", "value": 7.1, "units": "g/dL", "ref_low": 6.0, "ref_high": 8.3},
        
        # Electrolytes
        {"marker_id": "sodium", "marker_display": "Sodium", "value": 140, "units": "mEq/L", "ref_low": 136, "ref_high": 145},
        {"marker_id": "potassium", "marker_display": "Potassium", "value": 4.2, "units": "mEq/L", "ref_low": 3.5, "ref_high": 5.0},
        {"marker_id": "chloride", "marker_display": "Chloride", "value": 102, "units": "mEq/L", "ref_low": 98, "ref_high": 106},
        {"marker_id": "co2", "marker_display": "CO2 (Bicarbonate)", "value": 25, "units": "mEq/L", "ref_low": 23, "ref_high": 29},
        {"marker_id": "calcium", "marker_display": "Calcium", "value": 9.5, "units": "mg/dL", "ref_low": 8.5, "ref_high": 10.5},
        
        # Vitamins & Minerals
        {"marker_id": "vitamin_d", "marker_display": "Vitamin D, 25-Hydroxy", "value": 32, "units": "ng/mL", "ref_low": 30, "ref_high": 100},
        {"marker_id": "vitamin_b12", "marker_display": "Vitamin B12", "value": 450, "units": "pg/mL", "ref_low": 200, "ref_high": 900},
        {"marker_id": "iron", "marker_display": "Iron", "value": 95, "units": "ug/dL", "ref_low": 60, "ref_high": 170},
        {"marker_id": "ferritin", "marker_display": "Ferritin", "value": 85, "units": "ng/mL", "ref_low": 12, "ref_high": 300},
    ]
    
    # Report 2: Recent (1 week ago) - some changes
    report2_date = date.today() - timedelta(days=7)
    report2_results = [
        # Metabolic Panel - slight increase in glucose
        {"marker_id": "glucose_fasting", "marker_display": "Fasting Glucose", "value": 102, "units": "mg/dL", "ref_low": 70, "ref_high": 100},
        {"marker_id": "hba1c", "marker_display": "Hemoglobin A1c", "value": 5.7, "units": "%", "ref_low": 4.0, "ref_high": 5.6},
        {"marker_id": "insulin_fasting", "marker_display": "Fasting Insulin", "value": 10.5, "units": "uIU/mL", "ref_low": 2.6, "ref_high": 24.9},
        
        # Lipid Panel - improved with lifestyle changes
        {"marker_id": "total_cholesterol", "marker_display": "Total Cholesterol", "value": 182, "units": "mg/dL", "ref_low": 0, "ref_high": 200},
        {"marker_id": "ldl_cholesterol", "marker_display": "LDL Cholesterol", "value": 98, "units": "mg/dL", "ref_low": 0, "ref_high": 100},
        {"marker_id": "hdl_cholesterol", "marker_display": "HDL Cholesterol", "value": 58, "units": "mg/dL", "ref_low": 40, "ref_high": 999},
        {"marker_id": "triglycerides", "marker_display": "Triglycerides", "value": 115, "units": "mg/dL", "ref_low": 0, "ref_high": 150},
        
        # Complete Blood Count - stable
        {"marker_id": "hemoglobin", "marker_display": "Hemoglobin", "value": 14.8, "units": "g/dL", "ref_low": 12.0, "ref_high": 17.5},
        {"marker_id": "hematocrit", "marker_display": "Hematocrit", "value": 44.1, "units": "%", "ref_low": 36, "ref_high": 50},
        {"marker_id": "wbc", "marker_display": "White Blood Cell Count", "value": 7.2, "units": "K/uL", "ref_low": 4.5, "ref_high": 11.0},
        {"marker_id": "rbc", "marker_display": "Red Blood Cell Count", "value": 4.92, "units": "M/uL", "ref_low": 4.0, "ref_high": 5.5},
        {"marker_id": "platelets", "marker_display": "Platelet Count", "value": 238, "units": "K/uL", "ref_low": 150, "ref_high": 400},
        {"marker_id": "mcv", "marker_display": "MCV", "value": 90, "units": "fL", "ref_low": 80, "ref_high": 100},
        {"marker_id": "mch", "marker_display": "MCH", "value": 30.1, "units": "pg", "ref_low": 27, "ref_high": 33},
        {"marker_id": "mchc", "marker_display": "MCHC", "value": 33.6, "units": "g/dL", "ref_low": 32, "ref_high": 36},
        {"marker_id": "rdw", "marker_display": "RDW", "value": 13.0, "units": "%", "ref_low": 11.5, "ref_high": 14.5},
        
        # Thyroid - stable
        {"marker_id": "tsh", "marker_display": "TSH", "value": 2.3, "units": "mIU/L", "ref_low": 0.4, "ref_high": 4.0},
        {"marker_id": "t4_free", "marker_display": "Free T4", "value": 1.15, "units": "ng/dL", "ref_low": 0.8, "ref_high": 1.8},
        
        # Kidney - stable
        {"marker_id": "creatinine", "marker_display": "Creatinine", "value": 0.92, "units": "mg/dL", "ref_low": 0.6, "ref_high": 1.2},
        {"marker_id": "bun", "marker_display": "Blood Urea Nitrogen", "value": 14, "units": "mg/dL", "ref_low": 7, "ref_high": 20},
        {"marker_id": "egfr", "marker_display": "eGFR", "value": 102, "units": "mL/min/1.73m2", "ref_low": 90, "ref_high": 999},
        
        # Liver - slight elevation in ALT (within range)
        {"marker_id": "alt", "marker_display": "ALT", "value": 35, "units": "U/L", "ref_low": 7, "ref_high": 56},
        {"marker_id": "ast", "marker_display": "AST", "value": 28, "units": "U/L", "ref_low": 10, "ref_high": 40},
        {"marker_id": "alp", "marker_display": "Alkaline Phosphatase", "value": 68, "units": "U/L", "ref_low": 44, "ref_high": 147},
        {"marker_id": "bilirubin_total", "marker_display": "Total Bilirubin", "value": 0.7, "units": "mg/dL", "ref_low": 0.1, "ref_high": 1.2},
        {"marker_id": "albumin", "marker_display": "Albumin", "value": 4.3, "units": "g/dL", "ref_low": 3.5, "ref_high": 5.0},
        {"marker_id": "protein_total", "marker_display": "Total Protein", "value": 7.2, "units": "g/dL", "ref_low": 6.0, "ref_high": 8.3},
        
        # Electrolytes - stable
        {"marker_id": "sodium", "marker_display": "Sodium", "value": 141, "units": "mEq/L", "ref_low": 136, "ref_high": 145},
        {"marker_id": "potassium", "marker_display": "Potassium", "value": 4.4, "units": "mEq/L", "ref_low": 3.5, "ref_high": 5.0},
        {"marker_id": "chloride", "marker_display": "Chloride", "value": 101, "units": "mEq/L", "ref_low": 98, "ref_high": 106},
        {"marker_id": "co2", "marker_display": "CO2 (Bicarbonate)", "value": 26, "units": "mEq/L", "ref_low": 23, "ref_high": 29},
        {"marker_id": "calcium", "marker_display": "Calcium", "value": 9.6, "units": "mg/dL", "ref_low": 8.5, "ref_high": 10.5},
        
        # Vitamins & Minerals - improved vitamin D
        {"marker_id": "vitamin_d", "marker_display": "Vitamin D, 25-Hydroxy", "value": 45, "units": "ng/mL", "ref_low": 30, "ref_high": 100},
        {"marker_id": "vitamin_b12", "marker_display": "Vitamin B12", "value": 480, "units": "pg/mL", "ref_low": 200, "ref_high": 900},
        {"marker_id": "iron", "marker_display": "Iron", "value": 102, "units": "ug/dL", "ref_low": 60, "ref_high": 170},
        {"marker_id": "ferritin", "marker_display": "Ferritin", "value": 92, "units": "ng/mL", "ref_low": 12, "ref_high": 300},
        
        # Additional markers
        {"marker_id": "uric_acid", "marker_display": "Uric Acid", "value": 5.8, "units": "mg/dL", "ref_low": 2.5, "ref_high": 7.0},
        {"marker_id": "hs_crp", "marker_display": "High-Sensitivity CRP", "value": 1.2, "units": "mg/L", "ref_low": 0, "ref_high": 1.0},
        {"marker_id": "magnesium", "marker_display": "Magnesium", "value": 2.0, "units": "mg/dL", "ref_low": 1.7, "ref_high": 2.2},
    ]
    
    return report1_date, report1_results, report2_date, report2_results


def seed_database():
    """Seed the database with demo data."""
    print("Starting database seed...")
    
    engine = create_engine(settings.database_url)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        # Check if demo user already exists
        demo_email = "demo@lablens.app"
        existing_user = db.query(User).filter(User.email == demo_email).first()
        
        if existing_user:
            print(f"Demo user already exists: {demo_email}")
            return
        
        # Create demo user
        demo_user = User(
            email=demo_email,
            hashed_password=get_password_hash("demo123"),
            full_name="Demo User",
            unit_preference="US",
            theme_preference="system"
        )
        db.add(demo_user)
        db.flush()
        
        print(f"Created demo user: {demo_email}")
        
        # Generate demo data
        report1_date, report1_results, report2_date, report2_results = generate_demo_results()
        
        # Create Report 1 (baseline from 6 months ago)
        report1 = Report(
            user_id=demo_user.id,
            filename="demo/baseline_labs.json",
            original_filename="baseline_labs.json",
            file_size=1024,
            mime_type="application/json",
            source_type="json",
            status="approved",
            collected_date=report1_date,
            processed_at=datetime.utcnow()
        )
        db.add(report1)
        db.flush()
        
        # Add results for Report 1
        for result in report1_results:
            lab_result = LabResult(
                user_id=demo_user.id,
                report_id=report1.id,
                marker_id=result["marker_id"],
                marker_display=result["marker_display"],
                value=result["value"],
                units=result["units"],
                ref_low=result["ref_low"],
                ref_high=result["ref_high"],
                collected_date=report1_date,
                is_approved=True
            )
            db.add(lab_result)
        
        print(f"Created Report 1 with {len(report1_results)} results")
        
        # Create Report 2 (recent)
        report2 = Report(
            user_id=demo_user.id,
            filename="demo/recent_labs.json",
            original_filename="recent_labs.json",
            file_size=1024,
            mime_type="application/json",
            source_type="json",
            status="approved",
            collected_date=report2_date,
            processed_at=datetime.utcnow()
        )
        db.add(report2)
        db.flush()
        
        # Add results for Report 2
        for result in report2_results:
            lab_result = LabResult(
                user_id=demo_user.id,
                report_id=report2.id,
                marker_id=result["marker_id"],
                marker_display=result["marker_display"],
                value=result["value"],
                units=result["units"],
                ref_low=result["ref_low"],
                ref_high=result["ref_high"],
                collected_date=report2_date,
                is_approved=True
            )
            db.add(lab_result)
        
        print(f"Created Report 2 with {len(report2_results)} results")
        
        db.commit()
        print("Database seeded successfully!")
        print(f"\nDemo credentials:")
        print(f"  Email: {demo_email}")
        print(f"  Password: demo123")
        
    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
