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
    hours = models.FloatField(default=8.0)
    
    class Meta:
        verbose_name_plural = 'Holiday Dates'
    
    def __str__(self):
        return self.holiday_date.strftime('%d-%b-%Y')

    def save(self, *args, **kwargs):
        import traceback
        try:
            user_list = Deptusers.objects.filter(user__is_active=True).values('user').order_by('user').distinct()
            
            for user_object in user_list:
                last = Joblogs.objects.filter(~Q(idx__startswith='N'))\
                .extra({
                    'idx' : "CAST(idx as UNSIGNED)"
                })\
                .order_by('idx').last()

                new_idx = str(int(last.idx) + 1)
            
                joblog_row = Joblogs()
                joblog_row.idx = new_idx
                joblog_row.deptid = Depts.objects.get(id=20)
                joblog_row.costcat = '07:Absence'
                joblog_row.client = 'NF_GENERIQUE'
                joblog_row.project = 'PROJET_NF'
                joblog_row.number = 'JOB_NF'
                joblog_row.user = user_object['user']
                joblog_row.start = str(self.holiday_date) + " 07:00:00"
                joblog_row.end_date = str(self.holiday_date) + " 16:00:00"

                if self.minutes > 0:
                    joblog_row.bt = f'0{self.minutes}:00'
                    joblog_row.hours = round(self.minutes / 60, 2)  # Convert minutes to hours
                else:
                    joblog_row.bt = '08:00'
                    joblog_row.hours = 8.0

                joblog_row.comment = 'Auto logged public holiday'
                joblog_row.save()
            
            super().save(*args, **kwargs)
        except Exception as e:
            # Write error to a file we can read
            error_msg = f"\n{'='*80}\nHOLIDAY DATE ERROR: {str(e)}\n{traceback.format_exc()}\n{'='*80}\n"
            with open('/tmp/holiday_error.log', 'a') as f:
                f.write(error_msg)
            raise