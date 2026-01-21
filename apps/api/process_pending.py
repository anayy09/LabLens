"""
Process pending extraction jobs manually (Windows workaround)
"""
import os
os.environ['DATABASE_URL'] = 'postgresql://postgres:postgres@localhost:5432/lablens'

from app.database import SessionLocal
from app.models import Report
from app.extraction import extract_report, parse_json_report, parse_csv_report
from app.storage import download_file

def process_pending_reports():
    db = SessionLocal()
    try:
        pending_reports = db.query(Report).filter(Report.status == 'pending').all()
        print(f'Found {len(pending_reports)} pending reports')
        
        for report in pending_reports:
            print(f'\nProcessing report: {report.original_filename} (ID: {report.id})')
            print(f'  Source type: {report.source_type}')
            print(f'  Filename: {report.filename}')
            
            # Debug: Try to parse the file manually
            try:
                content = download_file(report.filename)
                print(f'  Downloaded {len(content)} bytes')
                
                if report.source_type == 'json':
                    results = parse_json_report(content)
                elif report.source_type == 'csv':
                    results = parse_csv_report(content)
                else:
                    results = []
                
                print(f'  Parsed {len(results)} results')
                if results:
                    print(f'  First result: {results[0]}')
                else:
                    print(f'  Raw content preview: {content[:500]}')
                
            except Exception as e:
                print(f'  Debug error: {e}')
                import traceback
                traceback.print_exc()
            
            # Now actually process
            try:
                extract_report(str(report.id), os.environ['DATABASE_URL'])
                print(f'[OK] Successfully processed {report.original_filename}')
            except Exception as e:
                print(f'[ERROR] Error processing {report.original_filename}: {e}')
                import traceback
                traceback.print_exc()
    finally:
        db.close()

if __name__ == '__main__':
    process_pending_reports()
