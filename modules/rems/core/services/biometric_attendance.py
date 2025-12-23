"""
Biometric Attendance Integration Service
Framework for integrating with biometric attendance systems (ZKTeco, etc.)
"""

import logging
import requests
from datetime import datetime, date
from decimal import Decimal
from typing import List, Dict, Optional
from django.conf import settings
from django.utils import timezone

from core.models import EmployeeRecord, TimeAndAttendanceRecord

logger = logging.getLogger(__name__)


class BiometricAttendanceService:
    """
    Biometric Attendance System Integration
    
    Supports ZKTeco and other biometric devices via REST API
    """
    
    def __init__(self):
        self.device_ip = getattr(settings, 'BIOMETRIC_DEVICE_IP', '')
        self.device_port = getattr(settings, 'BIOMETRIC_DEVICE_PORT', 80)
        self.api_key = getattr(settings, 'BIOMETRIC_API_KEY', '')
        self.base_url = f"http://{self.device_ip}:{self.device_port}/api"
        
    def test_connection(self) -> bool:
        """Test connection to biometric device"""
        try:
            response = requests.get(
                f"{self.base_url}/ping",
                timeout=5
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Biometric device connection error: {str(e)}")
            return False
    
    def fetch_attendance_logs(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> List[Dict]:
        """
        Fetch attendance logs from biometric device
        
        Args:
            start_date: Start date for log retrieval
            end_date: End date for log retrieval
            
        Returns:
            List of attendance log dictionaries
        """
        try:
            if not start_date:
                start_date = date.today()
            if not end_date:
                end_date = date.today()
            
            response = requests.get(
                f"{self.base_url}/attendance/logs",
                params={
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat()
                },
                headers={'X-API-Key': self.api_key},
                timeout=30
            )
            
            if response.status_code == 200:
                logs = response.json()
                logger.info(f"Fetched {len(logs)} attendance logs")
                return logs
            else:
                logger.error(f"Failed to fetch logs: {response.status_code}")
                return []
                
        except Exception as e:
            logger.error(f"Error fetching attendance logs: {str(e)}")
            return []
    
    def sync_attendance_to_database(
        self,
        logs: List[Dict],
        create_missing: bool = True
    ) -> Dict:
        """
        Sync fetched attendance logs to database
        
        Args:
            logs: List of attendance log dictionaries
            create_missing: Create records if they don't exist
            
        Returns:
            Dict with sync statistics
        """
        stats = {
            'processed': 0,
            'created': 0,
            'updated': 0,
            'errors': 0,
            'skipped': 0
        }
        
        for log in logs:
            try:
                # Parse log data
                user_id = log.get('user_id')  # Biometric user ID (usually staff number)
                punch_time = datetime.fromisoformat(log.get('punch_time'))
                punch_type = log.get('punch_type')  # 'check_in' or 'check_out'
                
                # Find employee by staff number (assuming user_id == staff_number)
                try:
                    employee = EmployeeRecord.objects.get(staff_number=user_id)
                except EmployeeRecord.DoesNotExist:
                    logger.warning(f"Employee not found: {user_id}")
                    stats['skipped'] += 1
                    continue
                
                # Get or create attendance record for that date
                attendance_date = punch_time.date()
                record, created = TimeAndAttendanceRecord.objects.get_or_create(
                    employee=employee,
                    date=attendance_date,
                    defaults={
                        'status': 'PRESENT',
                        'created_by': None  # System-created
                    }
                )
                
                if created:
                    stats['created'] += 1
                else:
                    stats['updated'] += 1
                
                # Update clock in/out times
                if punch_type == 'check_in' and not record.clock_in_time:
                    record.clock_in_time = punch_time.time()
                elif punch_type == 'check_out':
                    record.clock_out_time = punch_time.time()
                    
                    # Calculate hours worked
                    if record.clock_in_time:
                        clock_in_dt = datetime.combine(attendance_date, record.clock_in_time)
                        clock_out_dt = datetime.combine(attendance_date, record.clock_out_time)
                        
                        total_hours = (clock_out_dt - clock_in_dt).total_seconds() / 3600
                        
                        # Subtract break time (default 1 hour)
                        working_hours = total_hours - (record.break_time_minutes / 60)
                        
                        # Normal hours (max 8) and overtime
                        record.normal_hours_worked = Decimal(str(min(working_hours, 8)))
                        record.overtime_hours = Decimal(str(max(0, working_hours - 8)))
                
                record.save()
                stats['processed'] += 1
                
            except Exception as e:
                logger.error(f"Error processing log {log}: {str(e)}")
                stats['errors'] += 1
        
        logger.info(f"Attendance sync completed: {stats}")
        return stats
    
    def register_employee_on_device(self, employee: EmployeeRecord) -> bool:
        """
        Register employee on biometric device
        
        Args:
            employee: EmployeeRecord instance
            
        Returns:
            True if registration successful
        """
        try:
            payload = {
                'user_id': employee.staff_number,
                'name': employee.get_full_name(),
                'card_no': employee.national_id,  # Optional
                'privilege': 0  # 0=User, 14=Admin
            }
            
            response = requests.post(
                f"{self.base_url}/users/register",
                json=payload,
                headers={'X-API-Key': self.api_key},
                timeout=10
            )
            
            if response.status_code == 200:
                logger.info(f"Employee {employee.staff_number} registered on biometric device")
                return True
            else:
                logger.error(f"Employee registration failed: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error registering employee: {str(e)}")
            return False
    
    def remove_employee_from_device(self, staff_number: str) -> bool:
        """
        Remove employee from biometric device (on termination)
        
        Args:
            staff_number: Employee staff number
            
        Returns:
            True if removal successful
        """
        try:
            response = requests.delete(
                f"{self.base_url}/users/{staff_number}",
                headers={'X-API-Key': self.api_key},
                timeout=10
            )
            
            if response.status_code == 200:
                logger.info(f"Employee {staff_number} removed from biometric device")
                return True
            else:
                logger.error(f"Employee removal failed: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error removing employee: {str(e)}")
            return False
    
    def get_device_info(self) -> Optional[Dict]:
        """Get biometric device information"""
        try:
            response = requests.get(
                f"{self.base_url}/device/info",
                headers={'X-API-Key': self.api_key},
                timeout=5
            )
            
            if response.status_code == 200:
                return response.json()
            return None
            
        except Exception as e:
            logger.error(f"Error getting device info: {str(e)}")
            return None
    
    def auto_sync_daily(self):
        """
        Automated daily sync task (call this from Celery task)
        """
        logger.info("Starting daily biometric attendance sync")
        
        # Fetch yesterday and today's logs
        yesterday = date.today() - timezone.timedelta(days=1)
        today = date.today()
        
        logs = self.fetch_attendance_logs(start_date=yesterday, end_date=today)
        
        if logs:
            stats = self.sync_attendance_to_database(logs)
            logger.info(f"Daily sync completed: {stats}")
            return stats
        else:
            logger.warning("No attendance logs fetched")
            return None


# Celery Task Integration
"""
Add to core/tasks_hr_compliance.py:

@shared_task
def sync_biometric_attendance():
    '''
    Daily task to sync biometric attendance data
    '''
    from core.services.biometric_attendance import BiometricAttendanceService
    
    service = BiometricAttendanceService()
    
    if not service.test_connection():
        logger.error("Biometric device not reachable")
        return {'error': 'Device not reachable'}
    
    return service.auto_sync_daily()

# Add to Celery Beat schedule:
'sync-biometric-attendance': {
    'task': 'core.tasks_hr_compliance.sync_biometric_attendance',
    'schedule': crontab(hour=7, minute=0),  # 7 AM daily
},
"""


# Usage Example:
"""
from core.services.biometric_attendance import BiometricAttendanceService

# Initialize service
bio_service = BiometricAttendanceService()

# Test connection
if bio_service.test_connection():
    print("Device connected")
    
    # Get device info
    info = bio_service.get_device_info()
    print(f"Device: {info}")
    
    # Register new employee
    employee = EmployeeRecord.objects.get(staff_number='EMP-001')
    bio_service.register_employee_on_device(employee)
    
    # Fetch and sync attendance
    logs = bio_service.fetch_attendance_logs()
    stats = bio_service.sync_attendance_to_database(logs)
    print(f"Sync stats: {stats}")
    
    # Remove employee (on termination)
    bio_service.remove_employee_from_device('EMP-001')
"""





