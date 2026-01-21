import json
import csv
import io
from datetime import datetime, date
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from app.models import Report, LabResult
from app.normalizer import normalize_marker_name, normalize_units, DuplicateHandler
from app.storage import download_file


def parse_json_report(content: bytes) -> List[Dict[str, Any]]:
    """Parse a JSON lab report file."""
    data = json.loads(content.decode('utf-8'))
    
    results = []
    
    # Support multiple JSON formats
    if isinstance(data, list):
        # Array of results
        items = data
    elif isinstance(data, dict):
        # Object with results array
        items = data.get('results', data.get('markers', data.get('labs', [data])))
        if not isinstance(items, list):
            items = [items]
    else:
        return []
    
    for item in items:
        if not isinstance(item, dict):
            continue
            
        # Extract marker name (try multiple keys)
        marker_name = (
            item.get('marker_id') or
            item.get('marker') or 
            item.get('marker_name') or
            item.get('marker_display') or
            item.get('test') or 
            item.get('name') or
            item.get('test_name') or
            ''
        )
        
        if not marker_name:
            continue
        
        # Extract value
        value = item.get('value') or item.get('result') or item.get('result_value')
        if value is None:
            continue
        
        # Try to convert to float
        try:
            if isinstance(value, str):
                # Handle common non-numeric values
                value_clean = value.replace('<', '').replace('>', '').replace(',', '').strip()
                value_float = float(value_clean)
            else:
                value_float = float(value)
        except (ValueError, TypeError):
            # Keep as text if not numeric
            value_float = 0
        
        # Extract date
        date_str = item.get('date') or item.get('collected_date') or item.get('collection_date')
        if date_str:
            if isinstance(date_str, str):
                # Try multiple date formats
                for fmt in ['%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y', '%Y/%m/%d']:
                    try:
                        collected_date = datetime.strptime(date_str, fmt).date()
                        break
                    except ValueError:
                        continue
                else:
                    collected_date = date.today()
            elif isinstance(date_str, date):
                collected_date = date_str
            else:
                collected_date = date.today()
        else:
            collected_date = date.today()
        
        # Normalize marker
        marker_id, marker_display = normalize_marker_name(marker_name)
        
        # Extract units and reference range
        units = item.get('units') or item.get('unit') or ''
        units = normalize_units(units, marker_id)
        
        ref_low = item.get('ref_low') or item.get('reference_low') or item.get('low')
        ref_high = item.get('ref_high') or item.get('reference_high') or item.get('high')
        
        # Handle reference range string like "70-100"
        ref_range = item.get('reference_range') or item.get('ref_range') or item.get('normal_range')
        if ref_range and isinstance(ref_range, str) and '-' in ref_range:
            try:
                parts = ref_range.split('-')
                if len(parts) == 2:
                    ref_low = float(parts[0].strip())
                    ref_high = float(parts[1].strip())
            except ValueError:
                pass
        
        try:
            ref_low = float(ref_low) if ref_low is not None else None
        except (ValueError, TypeError):
            ref_low = None
            
        try:
            ref_high = float(ref_high) if ref_high is not None else None
        except (ValueError, TypeError):
            ref_high = None
        
        results.append({
            'marker_id': marker_id,
            'marker_display': marker_display,
            'value': value_float,
            'value_text': str(value) if not isinstance(value, (int, float)) else None,
            'units': units,
            'ref_low': ref_low,
            'ref_high': ref_high,
            'collected_date': collected_date,
            'notes': item.get('notes') or item.get('comment') or None
        })
    
    return results


def parse_csv_report(content: bytes) -> List[Dict[str, Any]]:
    """Parse a CSV lab report file."""
    results = []
    
    # Decode content
    text = content.decode('utf-8')
    reader = csv.DictReader(io.StringIO(text))
    
    for row in reader:
        # Normalize column names (case-insensitive)
        row_lower = {k.lower().strip(): v for k, v in row.items()}
        
        # Extract marker name
        marker_name = (
            row_lower.get('marker_id') or
            row_lower.get('marker') or
            row_lower.get('marker_name') or
            row_lower.get('marker_display') or
            row_lower.get('test') or
            row_lower.get('name') or
            row_lower.get('test_name') or
            row_lower.get('analyte') or
            ''
        )
        
        if not marker_name or not marker_name.strip():
            continue
        
        # Extract value
        value_str = (
            row_lower.get('value') or
            row_lower.get('result') or
            row_lower.get('result_value') or
            ''
        )
        
        if not value_str:
            continue
        
        # Try to convert to float
        try:
            value_clean = str(value_str).replace('<', '').replace('>', '').replace(',', '').strip()
            value_float = float(value_clean)
        except (ValueError, TypeError):
            value_float = 0
        
        # Extract date
        date_str = (
            row_lower.get('date') or
            row_lower.get('collected_date') or
            row_lower.get('collection_date') or
            ''
        )
        
        if date_str:
            for fmt in ['%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y', '%Y/%m/%d']:
                try:
                    collected_date = datetime.strptime(str(date_str).strip(), fmt).date()
                    break
                except ValueError:
                    continue
            else:
                collected_date = date.today()
        else:
            collected_date = date.today()
        
        # Normalize marker
        marker_id, marker_display = normalize_marker_name(marker_name)
        
        # Extract units and reference range
        units = row_lower.get('units') or row_lower.get('unit') or ''
        units = normalize_units(str(units).strip(), marker_id)
        
        ref_low = row_lower.get('ref_low') or row_lower.get('reference_low') or row_lower.get('low')
        ref_high = row_lower.get('ref_high') or row_lower.get('reference_high') or row_lower.get('high')
        
        # Handle reference range string
        ref_range = row_lower.get('reference_range') or row_lower.get('ref_range') or row_lower.get('normal_range')
        if ref_range and '-' in str(ref_range):
            try:
                parts = str(ref_range).split('-')
                if len(parts) == 2:
                    ref_low = float(parts[0].strip())
                    ref_high = float(parts[1].strip())
            except ValueError:
                pass
        
        try:
            ref_low = float(ref_low) if ref_low else None
        except (ValueError, TypeError):
            ref_low = None
            
        try:
            ref_high = float(ref_high) if ref_high else None
        except (ValueError, TypeError):
            ref_high = None
        
        results.append({
            'marker_id': marker_id,
            'marker_display': marker_display,
            'value': value_float,
            'value_text': str(value_str) if value_float == 0 else None,
            'units': units,
            'ref_low': ref_low,
            'ref_high': ref_high,
            'collected_date': collected_date,
            'notes': row_lower.get('notes') or row_lower.get('comment') or None
        })
    
    return results


def parse_pdf_report(content: bytes) -> List[Dict[str, Any]]:
    """Parse a PDF lab report file (best effort, no OCR)."""
    try:
        import pdfplumber
        
        results = []
        
        with pdfplumber.open(io.BytesIO(content)) as pdf:
            for page in pdf.pages:
                text = page.extract_text() or ""
                tables = page.extract_tables() or []
                
                # Try to parse tables first
                for table in tables:
                    if not table or len(table) < 2:
                        continue
                    
                    # Try to identify header row
                    header = [str(h).lower().strip() if h else '' for h in table[0]]
                    
                    # Look for common column names
                    marker_col = None
                    value_col = None
                    units_col = None
                    ref_col = None
                    
                    for i, h in enumerate(header):
                        if 'test' in h or 'marker' in h or 'name' in h or 'analyte' in h:
                            marker_col = i
                        elif 'result' in h or 'value' in h:
                            value_col = i
                        elif 'unit' in h:
                            units_col = i
                        elif 'ref' in h or 'range' in h or 'normal' in h:
                            ref_col = i
                    
                    if marker_col is None or value_col is None:
                        continue
                    
                    # Parse data rows
                    for row in table[1:]:
                        if not row or len(row) <= max(marker_col, value_col):
                            continue
                        
                        marker_name = str(row[marker_col] or '').strip()
                        if not marker_name:
                            continue
                        
                        value_str = str(row[value_col] or '').strip()
                        if not value_str:
                            continue
                        
                        try:
                            value_clean = value_str.replace('<', '').replace('>', '').replace(',', '')
                            value_float = float(value_clean)
                        except ValueError:
                            value_float = 0
                        
                        marker_id, marker_display = normalize_marker_name(marker_name)
                        
                        units = ''
                        if units_col is not None and len(row) > units_col:
                            units = normalize_units(str(row[units_col] or '').strip(), marker_id)
                        
                        ref_low = None
                        ref_high = None
                        if ref_col is not None and len(row) > ref_col:
                            ref_str = str(row[ref_col] or '').strip()
                            if '-' in ref_str:
                                try:
                                    parts = ref_str.split('-')
                                    ref_low = float(parts[0].strip())
                                    ref_high = float(parts[1].strip())
                                except ValueError:
                                    pass
                        
                        results.append({
                            'marker_id': marker_id,
                            'marker_display': marker_display,
                            'value': value_float,
                            'value_text': value_str if value_float == 0 else None,
                            'units': units,
                            'ref_low': ref_low,
                            'ref_high': ref_high,
                            'collected_date': date.today(),
                            'notes': None
                        })
        
        return results
        
    except Exception as e:
        # PDF parsing is best-effort
        return []


def extract_report(report_id: str, db_url: str):
    """
    Background job to extract lab results from a report file.
    This is called by the RQ worker.
    """
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    
    engine = create_engine(db_url)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    
    try:
        report = db.query(Report).filter(Report.id == report_id).first()
        if not report:
            return
        
        # Update status to processing
        report.status = 'processing'
        db.commit()
        
        # Download file from MinIO
        content = download_file(report.filename)
        
        # Parse based on source type
        if report.source_type == 'json':
            results = parse_json_report(content)
        elif report.source_type == 'csv':
            results = parse_csv_report(content)
        elif report.source_type == 'pdf':
            results = parse_pdf_report(content)
        else:
            # Unsupported format
            report.status = 'failed'
            report.extraction_error = f"Unsupported file type: {report.source_type}"
            db.commit()
            return
        
        if not results:
            report.status = 'failed'
            report.extraction_error = "No lab results could be extracted from the file"
            db.commit()
            return
        
        # Handle duplicates
        duplicate_handler = DuplicateHandler()
        existing_results = db.query(LabResult).filter(
            LabResult.user_id == report.user_id
        ).all()
        existing_data = [
            {'marker_id': r.marker_id, 'collected_date': r.collected_date, 'value': r.value}
            for r in existing_results
        ]
        
        # Create LabResult records
        for result in results:
            is_dup, existing = duplicate_handler.check_duplicate(
                existing_data,
                result['marker_id'],
                result['collected_date'],
                result['value']
            )
            
            # If duplicate, we still add it but mark with a note
            lab_result = LabResult(
                user_id=report.user_id,
                report_id=report.id,
                marker_id=result['marker_id'],
                marker_display=result['marker_display'],
                value=result['value'],
                value_text=result.get('value_text'),
                units=result['units'],
                ref_low=result['ref_low'],
                ref_high=result['ref_high'],
                collected_date=result['collected_date'],
                notes=result.get('notes') or (
                    f"Duplicate detected (existing value: {existing['value']})" if is_dup else None
                ),
                is_approved=False
            )
            db.add(lab_result)
            
            # Add to existing data for subsequent duplicate checks
            existing_data.append({
                'marker_id': result['marker_id'],
                'collected_date': result['collected_date'],
                'value': result['value']
            })
        
        # Update report status
        report.status = 'extracted'
        report.processed_at = datetime.utcnow()
        
        # Set collected_date from results if not set
        if not report.collected_date and results:
            dates = [r['collected_date'] for r in results if r['collected_date']]
            if dates:
                report.collected_date = min(dates)
        
        db.commit()
        
    except Exception as e:
        db.rollback()
        report = db.query(Report).filter(Report.id == report_id).first()
        if report:
            report.status = 'failed'
            report.extraction_error = str(e)
            db.commit()
        raise
    finally:
        db.close()
