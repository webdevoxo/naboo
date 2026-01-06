from django.db import models
from reporting.models import Joblogs, Deptusers, Depts
from django.db.models import Q
from django.core.validators import MinValueValidator, MaxValueValidator


# This is to be run ONLY when no one is logging their time.
class HolidayDates(models.Model):
    holiday_date = models.DateField()
    minutes = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(59)], 
        default=0,
        blank=True,
        help_text='Leave at 0 for default 8 hours. Set 1-59 for custom minutes.'
    )
    
    class Meta:
        verbose_name_plural = 'Holiday Dates'
    
    def __str__(self):
        return self.holiday_date.strftime('%d-%b-%Y')

    def save(self, *args, **kwargs):
        # #region agent log
        import json
        import os
        import logging
        import traceback
        logger = logging.getLogger(__name__)
        
        try:
            log_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'holiday_debug.log')
            with open(log_path, 'a') as f:
                f.write(json.dumps({'location':'models.py:23','message':'save() entry','data':{'holiday_date':str(self.holiday_date),'minutes':self.minutes},'timestamp':__import__('time').time()*1000,'sessionId':'debug-session','runId':'prod-test','hypothesisId':'START'})+'\n')
        except Exception as log_err:
            logger.error(f"HOLIDAY_DEBUG: Failed to write log: {log_err}")
        
        logger.error(f"HOLIDAY_DEBUG: save() called - date={self.holiday_date}, minutes={self.minutes}")
        # #endregion
        
        try:
            user_list = Deptusers.objects.filter(user__is_active=True).values('user').order_by('user').distinct()
            
            # #region agent log
            with open(log_path, 'a') as f:
                f.write(json.dumps({'location':'models.py:24','message':'users fetched','data':{'user_count':len(user_list),'users':[u['user'] for u in user_list][:5]},'timestamp':__import__('time').time()*1000,'sessionId':'debug-session','runId':'prod-test','hypothesisId':'C'})+'\n')
            # #endregion
            
            for user_object in user_list:
                # #region agent log
                with open(log_path, 'a') as f:
                    f.write(json.dumps({'location':'models.py:26','message':'processing user','data':{'user':user_object['user']},'timestamp':__import__('time').time()*1000,'sessionId':'debug-session','runId':'prod-test','hypothesisId':'C'})+'\n')
                # #endregion
                
                last = Joblogs.objects.filter(~Q(idx__startswith='N'))\
                .extra({
                    'idx' : "CAST(idx as UNSIGNED)"
                })\
                .order_by('idx').last()

                # #region agent log
                with open(log_path, 'a') as f:
                    f.write(json.dumps({'location':'models.py:32','message':'last joblog fetched','data':{'last_exists':last is not None,'last_idx':last.idx if last else None},'timestamp':__import__('time').time()*1000,'sessionId':'debug-session','runId':'prod-test','hypothesisId':'B'})+'\n')
                # #endregion

                new_idx = str(int(last.idx) + 1)
            
                joblog_row = Joblogs()
                joblog_row.idx = new_idx
                
                # #region agent log
                try:
                    dept = Depts.objects.get(id=20)
                    with open(log_path, 'a') as f:
                        f.write(json.dumps({'location':'models.py:45','message':'dept found','data':{'dept_id':20,'dept_name':dept.name if hasattr(dept,'name') else 'unknown'},'timestamp':__import__('time').time()*1000,'sessionId':'debug-session','runId':'prod-test','hypothesisId':'A'})+'\n')
                    joblog_row.deptid = dept
                except Exception as e:
                    with open(log_path, 'a') as f:
                        f.write(json.dumps({'location':'models.py:45','message':'dept lookup failed','data':{'error':str(e),'error_type':type(e).__name__},'timestamp':__import__('time').time()*1000,'sessionId':'debug-session','runId':'prod-test','hypothesisId':'A'})+'\n')
                    raise
                # #endregion
                
                joblog_row.costcat = '07:Absence'
                joblog_row.client = 'NF_GENERIQUE'
                joblog_row.project = 'PROJET_NF'
                joblog_row.number = 'JOB_NF'
                joblog_row.user = user_object['user']
                joblog_row.start = str(self.holiday_date) + " 07:00:00"
                joblog_row.end_date = str(self.holiday_date) + " 16:00:00"

                if self.minutes > 0:
                    joblog_row.bt = f'0{self.minutes}:00'
                else:
                    joblog_row.bt = '08:00'

                joblog_row.comment = 'Auto logged public holiday'
                
                # #region agent log
                try:
                    with open(log_path, 'a') as f:
                        f.write(json.dumps({'location':'models.py:71','message':'before joblog save','data':{'idx':joblog_row.idx,'user':joblog_row.user,'bt':joblog_row.bt},'timestamp':__import__('time').time()*1000,'sessionId':'debug-session','runId':'prod-test','hypothesisId':'E'})+'\n')
                    joblog_row.save()
                    with open(log_path, 'a') as f:
                        f.write(json.dumps({'location':'models.py:72','message':'joblog saved successfully','data':{'idx':joblog_row.idx},'timestamp':__import__('time').time()*1000,'sessionId':'debug-session','runId':'prod-test','hypothesisId':'E'})+'\n')
                except Exception as e:
                    with open(log_path, 'a') as f:
                        f.write(json.dumps({'location':'models.py:72','message':'joblog save failed','data':{'error':str(e),'error_type':type(e).__name__},'timestamp':__import__('time').time()*1000,'sessionId':'debug-session','runId':'prod-test','hypothesisId':'E'})+'\n')
                    raise
                # #endregion
        
            # #region agent log
            try:
                with open(log_path, 'a') as f:
                    f.write(json.dumps({'location':'models.py:80','message':'before super save','data':{},'timestamp':__import__('time').time()*1000,'sessionId':'debug-session','runId':'prod-test','hypothesisId':'START'})+'\n')
            except:
                pass
            
            logger.error(f"HOLIDAY_DEBUG: About to call super().save()")
            # #endregion
            
            super().save(*args, **kwargs)
            
            # #region agent log
            logger.error(f"HOLIDAY_DEBUG: save() completed successfully!")
            # #endregion
        
        except Exception as main_error:
            # #region agent log
            error_details = {
                'error': str(main_error),
                'error_type': type(main_error).__name__,
                'traceback': traceback.format_exc()
            }
            logger.error(f"HOLIDAY_DEBUG: EXCEPTION CAUGHT: {json.dumps(error_details)}")
            try:
                with open(log_path, 'a') as f:
                    f.write(json.dumps({'location':'models.py:ERROR','message':'exception caught','data':error_details,'timestamp':__import__('time').time()*1000,'sessionId':'debug-session','runId':'prod-test','hypothesisId':'ERROR'})+'\n')
            except:
                pass
            raise
            # #endregion