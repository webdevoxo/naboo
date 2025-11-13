from django.shortcuts import render, redirect
from .models import (Joblogs, Deptusers, Clients, LoginInfo, Hourly,
                     UserCompany, Depts)
from compare_logs.models import Users
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage

from .forms import (HeaderSelectForm, HeaderForm, UserForm, LogInForm,
                    TeamSelectForm, UpdateLogForm, UserCompanyForm,
                    DeptUserForm, CompanySelectForm, IssuerSelectForm)

from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout, login, authenticate
from datetime import date, timedelta
from django.contrib.auth.models import User
from django.views.generic import UpdateView, DeleteView
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.cache import cache

import threading
import queue

import ldap
import datetime
import csv
import time
import os
import sys
import jwt as pjwt


def ssl(request):
    """
    Used for ssl certificate (normally from ssl for free).
    """

    current_dir_path = os.path.dirname(__file__)
    filename = '-tDwbsr1UH3PpdJxrFFPdm3vcHZXVE7iAqrjc7YzqVQ.txt'
    file_path = os.path.join(current_dir_path, filename)

    with open(file_path, 'r') as ssl:
        return HttpResponse(ssl.read());

def get_bill_time(time_str: str) -> float:
    """
    Description:
        Takes a time string and converts it to hours.
        01:30 becomes 1.5

    :param time_str: time as string
    :type time_str: string
    :return: integer or float
    """

    if time_str == 'None':
        return 0

    else:
        time_list = time_str.split(':')
        bt_hr = time_list[0]

        if len(time_list) > 1:
            bt_min = int(time_list[1]) / 60
            return int(bt_hr) + round(bt_min, 3)

        else:
            return bt_hr


def check_mins(hr: int, mins: float) -> tuple:
    """
    Description:
        If minutes is 60, add 1 to hours and change minutes to 0.

    :param hr: hour
    :type hr: int
    :param mins: mins
    :type mins: float
    :return: tuple of (hr, min)
    :type return: float
    """

    if mins == 60:
        hr += 1
        min_z = 0

        return hr, min_z
    else:
        return hr, mins


def get_time(bt: float) -> str:
    """
    Description:
        Converts time as hours to time as time string.
        Ex: 1.5 to 01:30.

    :param bt: Hours to convert.
    :type bt: float
    :return: Hours converted to time.
    :type return: string
    """

    hr = int(bt)
    m_bt = bt - hr
    m_min = round(m_bt * 60)
    hr, m_min = check_mins(hr, m_min)

    if hr < 0 or m_min < 0:
        hr = abs(hr)
        m_min = abs(m_min)

        hr, m_min = check_mins(hr, m_min)

        return "- {0:02d}:{1:02d}".format(hr, m_min)
    else:
        return "{0:02d}:{1:02d}".format(hr, m_min)


def total_per_day_time(all_time_list: list) -> float:
    """
    Description:
        Calculates total hours worked in a day.

    :param all_time_list: list of hours worked for each user.
    :type all_time_list: list
    :return: total hours worked.
    :type return: float
    """

    all_bt = []

    for times in all_time_list:
        all_bt.append(get_time(times))

    return sum(round(all_bt, 3))


def is_saturday(date_is: str) -> bool:
    """
    Description:
        Checks if date is a Saturday.

    :param date_is: date
    :type date_is: string
    :return: True is date is a Saturday
    :type return: bool
    """

    day = datetime.datetime.strptime(date_is, '%Y-%m-%d').strftime('%A')

    if day == 'Saturday':
        return True
    else:
        return False

def separate_tasks(task: str) -> str:
    """
    Description:
        Takes a flowr (pack or evo) "task task_title" and breaks it into [task, task_title].

    :param task: flowr "task task_title" 
    :type task: string

    :return: first element of array after split
    :return type: string
    """
    
    #  Add tasks you want to generate in its own column here.
    tasks = ['Exe', 'Repro', 'Generic', 'Image', 'Optimisation', 'D3d', 
             'Saisie', 'Facturation', 'Pet', 'CloseArtwork',  'Proofing', 
             'Mad']

    for ele in tasks:
        if ele in task:
            return ele
    return '-'

def get_users():
    users = Deptusers.objects.filter(user__is_active=True).values('user').order_by('user').distinct()

    user_list = []

    for i in users:
        user_list.append(i['user'])

    return user_list


def get_logs(depts=False, projet='', user='', job='', ref='', start='',
             end='', client='', category='', version='', company='',
             code_affaire='', quote_issuer=False):
    
    jobs = job.split(' ')
    condition = 'LIKE'
    
    end_timedelta = datetime.datetime.strptime(end, '%Y-%m-%d')
    end_actual = end_timedelta + datetime.timedelta(1)
    end = end_actual.strftime("%Y-%m-%d")

    if len(jobs) > 1:
        condition = 'IN'
        job = jobs

    else:
        job += '%'

    logs_list = []
    logs_list_app = logs_list.append  # faster than normal append

    if projet is None:
        projet = ''

    if code_affaire is None:
        code_affaire = ''

    params = {
        'start': start + ' 05:00%', 'end': end + ' 02:00%',
        'job': job , 'client': client + '%',
        'project': projet + '%', 'user': user + '%', 'ref': ref + '%',
        'dept': depts, 'category': '%' + category + '%',
        'version': version + '%', 'code_affaire': code_affaire + '%',
        'quote_issuer': quote_issuer
    }

    if user:
        params['user'] = user
    
    #  if version is not empty filter by version only
    if version:
        null_ver = ''
        
    #  if version is empty add OR sql filter
    if not version or version == "undefined":
        null_ver = 'OR JobLogs.REV IS NULL'
        
    if not code_affaire:
        null_codes = ' OR Jobs.code_affaire IS NULL '
    else:
        null_codes = ''

    project_locking = " AND Jobs.PROJECT = JobLogs.PROJECT "
    '''Overwrite "project_locking": Too many missing logs if we update project on flowr2 but update in naboo fails'''
    project_locking = ""

    sql_no_depts = '''SELECT JobLogs.idx, Depts.NAME, JobLogs.COSTCAT,
JobLogs.CLIENT, JobLogs.REV, JobLogs.PROJECT, JobLogs.NUMBER, Jobs.TITLE,
JobLogs.DESCRIPTION, JobLogs.USER, JobLogs.START, JobLogs.BT,
JobLogs.UPDATED_AT, JobLogs.END_DATE, Jobs.code_affaire, Jobs.est_time,
Jobs.job_updated_at, Jobs.quote_issuer
FROM
JobLogs, Depts, Jobs
WHERE
Depts.deptid = JobLogs.deptid
AND
Jobs.NUMBER = JobLogs.NUMBER
{3}
AND
Jobs.CLIENT = JobLogs.CLIENT
AND
JobLogs.START BETWEEN %(start)s AND %(end)s
AND
JobLogs.NUMBER {1} %(job)s
AND
TIME_TO_SEC(JobLogs.BT) > 120
AND
( Jobs.code_affaire LIKE %(code_affaire)s 
   {2} )
AND
JobLogs.PROJECT LIKE %(project)s
AND
JobLogs.USER LIKE upper(%(user)s)
AND
Jobs.TITLE LIKE %(ref)s
AND
Jobs.CLIENT LIKE %(client)s
AND
JobLogs.COSTCAT LIKE %(category)s
AND
JobLogs.DEPTID NOT IN (6, 5, 4, 3, 21, 19)
AND
(
    JobLogs.REV LIKE %(version)s
    {0}
)
ORDER BY JobLogs.USER, JobLogs.START, JobLogs.COSTCAT'''.format(null_ver, 
                                                                condition,
                                                                null_codes,
                                                                project_locking)

    sql_depts = '''SELECT JobLogs.idx, Depts.NAME, JobLogs.COSTCAT,
JobLogs.CLIENT, JobLogs.PROJECT, JobLogs.NUMBER, Jobs.TITLE,
JobLogs.DESCRIPTION, JobLogs.USER, JobLogs.START, JobLogs.BT,
JobLogs.UPDATED_AT, JobLogs.END_DATE, Jobs.code_affaire, Jobs.est_time,
Jobs.job_updated_at, Jobs.quote_issuer
FROM
JobLogs, Depts, Jobs
WHERE
Depts.deptid = JobLogs.deptid
AND
Jobs.NUMBER = JobLogs.NUMBER
{3}
AND
Jobs.CLIENT = JobLogs.CLIENT
AND
JobLogs.START BETWEEN %(start)s AND %(end)s
AND
JobLogs.NUMBER {1} %(job)s
AND
TIME_TO_SEC(JobLogs.BT) > 120
AND
 ( Jobs.code_affaire LIKE %(code_affaire)s 
   {2} )
AND
JobLogs.PROJECT LIKE %(project)s
AND
JobLogs.USER LIKE upper(%(user)s)
AND
Depts.NAME IN %(dept)s
AND
Jobs.TITLE LIKE %(ref)s
AND
Jobs.CLIENT LIKE %(client)s
AND
JobLogs.COSTCAT LIKE %(category)s
AND
JobLogs.DEPTID NOT IN (6, 5, 4, 3, 21, 19)
AND
(
    JobLogs.REV LIKE %(version)s
    {0}
)
ORDER BY JobLogs.USER, JobLogs.START, JobLogs.COSTCAT'''.format(null_ver, 
                                                                condition,
                                                                null_codes,
                                                                project_locking)
    
    if not depts or 'null' in depts:
        logs = Joblogs.objects.raw(sql_no_depts, params)

    else:
        logs = Joblogs.objects.raw(sql_depts, params)
    
    def process_log(log_queue, logs_list_app):
        """
        Worker thread to work on multple items from logs
        in 'parallel'
        """
        while True:
            log = log_queue.get()

            # stop queue
            if log is None:
                break

            cached_log = cache.get(log.idx)

            try:
                #  If cache exists AND Jobs AND JobLogs have NOT been
                #  updated, use cache.
                if cached_log is not None:
                    joblogs_not_updated = cached_log['updated'] == log.UPDATED_AT
                    logs_not_updated = cached_log['job_updated_at'] == log.job_updated_at
                    use_cache = joblogs_not_updated and logs_not_updated

                    if cached_log is not None and use_cache:
                        if (company and 'null' not in company) and cached_log['company'] in company:
                            logs_list_app(cached_log)
                        elif not company or 'null' in company:
                            logs_list_app(cached_log)
                        else:
                            pass

                        continue
            
            except KeyError as e:
                pass

            #  team = ([team],)
            # team = Users.get_primary_team(log.user)

            team = ''
            # if team is not None:
            #     team = team[0]
            # else:
            #     team = ''

            logs_dict = {
                'idx': log.idx, 'p_team': team,
                'name': log.NAME, 'project': log.project, 'user': log.user.upper(),
                'job': log.number, 'title': log.TITLE, 'start': log.start,
                'end': log.end_date, 'bt': log.bt,
                'description': log.description, 'version': log.rev,
                'costcat': log.costcat, 'client': log.client,
                'company': UserCompany.get_company(log.user),
                'updated': log.UPDATED_AT, 'code_affaire': log.code_affaire,
                'job_updated_at': log.job_updated_at, 'est_time': log.est_time,
                'quote_issuer': log.quote_issuer
            }

            if cached_log is None:
                cache.set(log.idx, logs_dict, None)

            if (company and 'null' not in company) and logs_dict['company'] in \
                company:
                logs_list_app(logs_dict)
            elif not company or 'null' in company:
                logs_list_app(logs_dict)
            else:
                pass

            log_queue.task_done()

    log_queue = queue.Queue()

    # Used to prevent race when killing threads.
    threads = []

    start_range = 1
    end_range = 4

    for i in range(start_range, end_range):
        # create i number of threads
        t = threading.Thread(target=process_log, args=(log_queue, 
                                                       logs_list_app))
        t.start()
        threads.append(t)

    for log in logs:
        if quote_issuer and str(log.quote_issuer) not in quote_issuer:
            continue
        log_queue.put(log)

    #  Stop workers
    for i in range(start_range, end_range):
        log_queue.put(None)

    # Make sure all threads are getting killed.
    for t in threads:
        t.join()
    
    return logs_list


@login_required(login_url='/login_user/')
def report_index(request, depts=False, projet='', user='',
                 job='', ref='', start='', client='',
                 end='', make_csv=False, category='', version='', teams='', 
                 company='', code_affaire='', quote_issuer=''):

    user_ob = User.objects.get(username=request.user)

    if make_csv:
        depts = [d for d in request.GET.get('name', '').split(',') if d]
        if not depts:
            depts = False
        projet = request.GET.get('projet')
        user = request.GET.get('user')
        job = request.GET.get('job')
        ref = request.GET.get('ref')
        start = request.GET.get('start')
        end = request.GET.get('end')
        client = request.GET.get('client')
        category = request.GET.get('category')
        version = request.GET.get('version')
        company = [c for c in request.GET.get('company', '').split(',') if c]
        if not company:
            company = False
        code_affaire = request.GET.get('code_affaire')
        quote_issuer = [q for q in request.GET.get('quote_issuer', '').split(',') if q]
        
        if quote_issuer and 'null' in quote_issuer:
            quote_issuer.remove('null')
        
        if not quote_issuer:
            quote_issuer = False

        if user:
            file_name = user + '_' + start + '_' + end
        else:
            file_name = start + '_' + end

        disposition = 'attachment;filename={0}.csv'.format(file_name)
        response = HttpResponse(content_type='text/csv', charset='utf-8')
        response['Content-Disposition'] = disposition

        logs = get_logs(projet=projet, user=user, job=job, ref=ref,
                        start=start, end=end, depts=depts, client=client,
                        category=category, version=version, company=company,
                        code_affaire=code_affaire, quote_issuer=quote_issuer)

        title_row = ('Departement', 'Société', 'Quote Issuer', 'Client', 'Site', 'Category',
                     'Version','Project', 'User', 'Job', 'Code Affaire', 
                     'References', 'Start', 'End', 'Description', 'En Heures', 
                     'Bill Time', 'EST_REF_TIME', 'Task')

        writer = csv.writer(response)
        writer.writerow(title_row)
        total_time = []
        #  First row in csv already contains Ref's Est Time
        est_times_ok = []

        #  Properly format output csv headers and footers
        REMOVE_FROM_TOTAL_CELLS = 5

        for user_is in get_users():
            user_is = user_is.upper()
            bt_list = []
            total_row = ['-'] * ( len(title_row) - REMOVE_FROM_TOTAL_CELLS )
            last_row = ("-",) * len(title_row)
            total_row.insert(0, 'TOTAL')

            for log in logs:
                if log['user'] == user_is:
                    if log['bt']:
                        bt_num = get_bill_time(log['bt'])
                        bt_list.append(bt_num)

                        client = Clients.objects.filter(client=log['client'])

                        try:
                            site = "" # we don't need site anymore
                            # site = [i.site.name if i.site_id else '-' for i in
                            #         client][0]
                        except IndexError as e:
                            #  Client is MISSING from this log, so move 
                            #  to next log
                            continue

                        #  Excel gives "bad" data if this is not treated like
                        #  this.
                        if log['description'] is not None:
                            desc = " ".join(log['description'].split()).strip()
                        else:
                            desc = ""

                        try:
                            log['quote_issuer']
                        except KeyError as e:
                            log['quote_issuer'] = ''

                        log_row = (log['name'], log['company'], 
                                   log['quote_issuer'], log['client'],
                                   site, log['costcat'],
                                   log['version'],
                                   log['project'], log['user'], log['job'],
                                   log['code_affaire'], log['title'], log['start'], 
                                   log['end'], desc, bt_num, log['bt'])


                        if log['title'] not in est_times_ok:
                            
                            if log['est_time'] is not None:
                                log_row += ( log['est_time'], )

                            else:
                                log_row += ( '-', )

                            est_times_ok.append(log['title'])

                        else:
                            log_row += ( '-', )

                        #  Add columns AFER EST REF TIME
                        log_row += ( separate_tasks(log['costcat']), )
                        
                        writer.writerow(log_row)

            if bt_list:
                total = round(sum(bt_list), 3)

                total_row.append(str(total))
                total_row.append(get_time(total))

                writer.writerow(total_row)
                writer.writerow(last_row)

                # Used to calculate total time passed.
                total_time.append(total)

        all_total_row = ['-'] * ( len(title_row) - REMOVE_FROM_TOTAL_CELLS )
        all_total_row.insert(0, 'ALL TOTAL')

        sum_total_time = sum(total_time)

        all_total_row.append(sum_total_time)
        total_row.append('-')

        all_total_row.append(get_time(sum_total_time))
        all_total_row.append('-')

        writer.writerow(all_total_row)
        return response

    user_groups = [i.name for i in user_ob.groups.all()]

    if not user_ob.is_staff and 'admin' not in user_groups:
        users = [user_ob.username]
    else:
        users = get_users()

    p_user = Paginator(users, 10)
    page = request.GET.get('page')

    try:
        #  Show users on current page
        objects = p_user.page(page)
    except PageNotAnInteger:
        #  If first page
        objects = p_user.page(1)
    except EmptyPage:
        #  If last page.
        objects = p_user.page(p_user.num_pages)

    if request.method == 'POST':
        dform = HeaderSelectForm(request.POST)
        hform = HeaderForm(request.POST)
        tform = TeamSelectForm(request.POST)
        cform = CompanySelectForm(request.POST)
        iform = IssuerSelectForm(request.POST)

        if tform.is_valid():
            teams = tform.cleaned_data['team']

        if dform.is_valid():
            depts = dform.cleaned_data['name']

        if cform.is_valid():
            company = cform.cleaned_data['company']

        if iform.is_valid():
            quote_issuer = iform.cleaned_data['quote_issuer']

        if hform.is_valid():
            projet = hform.cleaned_data['projet']

            if not user_ob.is_staff and 'admin' not in user_groups:
                user = user_ob.username
            else:
                user = hform.cleaned_data['user']

            job = hform.cleaned_data['job']
            ref = hform.cleaned_data['référence']
            start = hform.cleaned_data['start']
            end = hform.cleaned_data['end']
            client = hform.cleaned_data['client']
            category = hform.cleaned_data['category']
            version = hform.cleaned_data['version']
            code_affaire = hform.cleaned_data['code_affaire']

    if date.isoweekday(date.today()) == 1:
        #  Get saturday's date.
        saturday = True
        start_date = str(date.today() - timedelta(2))
    else:
        #  Else get yesterday's date.
        saturday = False
        start_date = str(date.today())# - timedelta(1))

    end_date = str(date.today())

    if len(users) == 1:
        start_date = str(date.today())
        end_date = str(date.today() + timedelta(1))

    #  forms.select and forms.headerform display form in template.
    forms = {
        'select': HeaderSelectForm,
        'company_select': CompanySelectForm,
        'headerform': HeaderForm(initial={
            'start': start_date,
            'end': end_date
        }),

        'teamform': TeamSelectForm,
        'qiform': IssuerSelectForm
    }

    #  create list object.
    logs_temp = []
    #  assign method append() to local variable for faster processing.
    logs_temp_append = logs_temp.append
    #  context variable passed to render to access data in templates.
    context = {'forms': forms, 'obj': objects}
    context['admin'] = request.user.groups.filter(name='admin').exists()

    template = 'reporting/reporting.html'

    context['debut'] = start_date
    context['fin'] = end_date

    sql_times = """SELECT idx, BT FROM JobLogs
                WHERE START BETWEEN %(start)s AND %(end)s"""

    params_sql_times = {
        'start': start_date + ' 05:00%',
        'end': end_date + ' 02:00%'
    }

    times = Joblogs.objects.raw(sql_times, params_sql_times)

    all_users_bt = []
    for log in times:
        if log.bt:
            all_users_bt.append(get_bill_time(log.bt))

    context['day_total'] = get_time(sum(all_users_bt))

    if not request.headers.get('x-requested-with') == 'XMLHttpRequest':
        #  Get logs per number of users per page.
        for user_is in objects.object_list:
            user_is = user_is.upper()
            bt_list = []

            if not start:
                start = start_date

            if not end:
                end = end_date

            logs = get_logs(projet=projet, user=user_is, job=job, ref=ref,
                            start=start, end=end, depts=depts,
                            category=category, version=version, 
                            company=company, code_affaire=code_affaire, 
                            quote_issuer=quote_issuer)

            for log in logs:
                if log:
                    if log['bt']:
                        bt_num = get_bill_time(log['bt'])
                        bt_list.append(bt_num)

                    logs_temp_append(log)

            if bt_list:
                total = round(sum(bt_list), 3)
                total_time = str(get_time(total))

                try:

                    if is_saturday(start):
                        expected = 5.0
                    else:
                        hourly = Hourly.objects.filter(deptuser__user=user_is)
                        expected = [i.hours for i in hourly][0]

                    expected_time = get_time(expected)
                    diff = total - expected
                    time_diff = get_time(diff)

                except Exception:
                    expected_time = ''
                    diff = ''
                    time_diff = ''

                logs_temp_append({
                    'total': total_time,
                    'user_is': user_is,
                    'entries': len(bt_list),
                    'expected': expected_time,
                    'time_diff': time_diff,
                    'diff': diff
                })

        context['logs'] = logs_temp

    else:
        logs = get_logs(projet=projet, user=user, job=job, ref=ref,
                        start=start, end=end, depts=depts, client=client,
                        category=category, version=version, 
                        company=company, code_affaire=code_affaire, 
                        quote_issuer=quote_issuer)

        page = request.POST['page'].strip()
        objects = p_user.page(page)

        worked_time = []

        if (projet or user or job or ref or depts or client or version or
            category or teams or company or code_affaire):
            ajax_users = get_users()
            context['filter'] = True
        else:
            ajax_users = objects.object_list

        for user_is in ajax_users:
            user_is = user_is.upper()
            bt_list = []

            for log in logs:
                if user_is == log['user']:
                    if teams:
                        #  if filtering by primary teams
                        for team in teams:
                            if team == log['p_team']:
                                if log['bt']:
                                    bt_num = get_bill_time(log['bt'])
                                    bt_list.append(bt_num)

                                logs_temp_append(log)

                    else:
                        if log['bt']:
                            bt_num = get_bill_time(log['bt'])
                            bt_list.append(bt_num)

                        logs_temp_append(log)

            if bt_list:
                total = round(sum(bt_list), 3)
                worked_time.append(total)
                total_time = str(get_time(total))

                try:
                    if is_saturday(start):
                        expected = 5.0
                    else:
                        hourly = Hourly.objects.filter(deptuser__user=user_is)
                        expected = [i.hours for i in hourly][0]

                    expected_time = get_time(expected)
                    diff = total - expected
                    time_diff = get_time(diff)

                except Exception:
                    expected_time = ''
                    diff = ''
                    time_diff = ''

                logs_temp_append({
                    'total': total_time,
                    'user_is': user_is,
                    'entries': len(bt_list),
                    'expected': expected_time,
                    'time_diff': time_diff,
                    'diff': diff
                })

        context['day_total'] = str(get_time(sum(worked_time)))
        context['logs'] = logs_temp

        template = 'reporting/logs.html'

    return render(request, template, context)


def google_signin(request):
    import jwt as pyjwt

    jwtoken = request.POST['credential']
    payload = pyjwt.decode(jwt=jwtoken, algorithms=["RS256"], options={"verify_signature": False})
    username = payload.get('email').split('@')[0]
    user = User.objects.get(username=username)

    if user:
        login(request, user, backend='django.contrib.auth.backends.ModelBackend')
        from django.http import JsonResponse
        return JsonResponse({"success": "true"})
        # return redirect('reporting:reports')

    return HttpResponse('User does not exist in naboo!')


def logout_view(request):
    logout(request)
    return redirect('reporting:reports')


def login_user(request):
    context = {'form': LogInForm}

    if request.method == 'POST':
        form_data = LogInForm(request.POST)

        if form_data.is_valid():
            user_n = form_data.cleaned_data['username']
            pass_w = form_data.cleaned_data['password']

            ldaps_data = {
                'andco_lan': [
                        { 'url' : 'ldap://andco.lan:389' },
                        { 'pwd' : 'k0rEk0Ra' },
                        { 'ou_main': 'CN=KOMALJEET RAMBARUN,OU=Mobile_VPN,DC=andco,DC=lan' },
                        { 'ous': [
                                    'OU=EVOLUTION,OU=ANDCO_USERS,DC=andco,DC=lan',
                                    # 'OU=PACKAGING_USERS,DC=andco,DC=lan',
                                    'OU=OXO,OU=ANDCO_USERS,DC=andco,DC=lan',
                                    'OU=MANDCO,OU=ANDCO_USERS,DC=andco,DC=lan',
                                    'OU=INEDI,OU=ANDCO_USERS,DC=andco,DC=lan',
                                    'OU=Mobile_VPN,DC=andco,DC=lan',
                                ]
                        }
                ],

                'diadeismu': [
                        { 'url' : 'ldap://diadeismu.lan:389' },
                        { 'pwd' : 'LD@p.53!' },
                        { 'ou_main': 'CN=LDAPSEARCH,OU=diadeismu_Users,DC=diadeismu,DC=lan' },
                        { 'ous' : [
                                    'OU=diadeismu_Users,DC=diadeismu,DC=lan'
                                ]
                        }
                ],

                'sgsco_one': [
                        { 'url' : 'ldap://mau-addc03.ad.sgsco.int:389' },
                        { 'pwd': 'LD@p.53!' },
                        { 'ou_main' : 'CN=ldapsearch,OU=Service Accounts,OU=Accounts,OU=ITGS,DC=ad,DC=sgsco,DC=int' },
                        { 'ous' : [
                                    'OU=Accounts,DC=ad,DC=sgsco,DC=int'
                                ]
                        }
                ],

                'sgsco_two': [
                        {'url': 'ldap://mau-addc04.ad.sgsco.int:389'},
                        {'pwd': 'LD@p.53!'},
                        {'ou_main': 'CN=ldapsearch,OU=Service Accounts,OU=Accounts,OU=ITGS,DC=ad,DC=sgsco,DC=int'},
                        {'ous': ['OU=Accounts,DC=ad,DC=sgsco,DC=int']}
                ]
            }

            for keys, values in ldaps_data.items():
                url_ldap = values[0]['url']
                ou_main = values[2]['ou_main']
                password_ldap = values[1]['pwd']
                ous = values[3]['ous']

                for ou in ous:
                    try:
                        conn = ldap.initialize(url_ldap)
                        conn.simple_bind_s(ou_main, password_ldap)

                        r = conn.search_s(ou, ldap.SCOPE_SUBTREE,
                                        "(sAMAccountName={0})".format(user_n))
                        dn = r[0][1]['distinguishedName'][0].decode('utf-8')

                        if not dn:
                            continue

                        try:
                            conn.simple_bind_s(dn, pass_w)
                            # Connected - proceed to login / create user.

                            try:
                                user = User.objects.get(username=user_n)
                            except User.DoesNotExist:
                                # If user not found in database
                                new_user = User()

                                new_user.username = user_n
                                new_user.set_password(pass_w)

                                new_user.is_active = True

                                new_user.first_name = r[0][1]['givenName'][0].decode('utf-8')
                                new_user.last_name = r[0][1]['sn'][0].decode('utf-8')

                                new_user.save()

                                user_comp = UserCompany()
                                user_comp.user_id = new_user.id
                                user_comp.company_id = 1
                                user_comp.save()

                                deptusers = Deptusers()
                                deptusers.user = new_user.username
                                deptusers.deptid = 10
                                deptusers.save()

                                auth_user = authenticate(username=user_n,
                                                        password=pass_w)

                                if auth_user is not None:
                                    login(request, auth_user)

                            else:
                                # If user found
                                auth_user = authenticate(username=user_n,
                                                        password=pass_w)
                                if not auth_user:
                                    # If ldap password does not match naboo
                                    # password
                                    user.set_password(pass_w)
                                    user.save()

                                    # retry authentication
                                    auth_user = authenticate(username=user_n,
                                                            password=pass_w)

                                if auth_user is not None and auth_user.is_active:
                                    if not auth_user.first_name:
                                        auth_user.first_name = r[0][1]['givenName'][0].decode('utf-8')
                                        auth_user.save()

                                    if not auth_user.last_name:
                                        auth_user.last_name = r[0][1]['sn'][0].decode('utf-8')
                                        auth_user.save()

                                    login(request, auth_user)

                            return redirect('reporting:reports')

                        except Exception as f:
                            exc_type, exc_obj, exc_tb = sys.exc_info()
                            print('f', ou, f)
                            print(exc_tb.tb_lineno)
                            #  Keep trying in all OUs
                            continue
                            #  If user in ldap and password not ok DO NOT ALLOW
                            #  login
                            # return redirect('reporting:reports')
                    except Exception as e:
                        exc_type, exc_obj, exc_tb = sys.exc_info()
                        print(ou, e)
                        print(exc_tb.tb_lineno)
                        continue

            # If an attacker manages to get the correct password on his retries
            # he/ she will still not be able to login for 5 minutes.
            checked = check_retries(user_n)
            if checked is not None:
                if checked < 300:
                    # If time passed since 3rd failed retry is less than
                    # 5mins, DO NOT ALLOW LOG IN!
                    context['rem'] = round(300 - checked)
                    return render(request, 'authen/login.html', context)
                else:
                    # Reset try count if 5 mins passed.
                    info = LoginInfo.objects.get(user=user_n)
                    info.try_count = 1
                    info.save()

            user = authenticate(username=user_n,
                                password=pass_w)

            if user is not None and user.is_active:
                #  If authenticated and active user.
                info = LoginInfo.objects.get(user=user)
                info.try_count = 0
                info.save()

                login(request, user)
                return redirect('reporting:reports')

    return render(request, 'authen/login.html', context)


def register(request):
    context = {'form': UserForm, 'usercom': UserCompanyForm,
               'dept_user': DeptUserForm}

    if request.method == 'POST':
        form = UserForm(request.POST)

        if form.is_valid():
            user = form.save()

            #  Assign user to company
            user_comp = UserCompany()

            user_comp.user_id = user.id
            user_comp.company_id = request.POST.get('company')

            user_comp.save()

            #  Assign user to selected Depts
            for deptid in request.POST.getlist('deptid'):
                if deptid:
                    deptusers = Deptusers()
                    dept = Depts.objects.filter(deptid=deptid).first()

                    deptusers.user = user
                    deptusers.deptid = dept

                    deptusers.save()

            #  Authenticate and login fail since users no longer create a
            #  password when creating account.

            # Authenticates the user.
            user_auth = authenticate(username=request.POST.get('username'),
                                     password=request.POST.get('password1'),)

            # Log in the user after authentication.
            if user_auth is not None:
                login(request, user_auth)

            return redirect('reporting:reports')

        else:
            context['form_err'] = form

    return render(request, 'reporting/register.html', context)


def back_to_reports(request):
    return redirect('reporting:reports')


def check_retries(user):
    info = LoginInfo.objects.filter(user=user)

    if not info:
        #  if user not found in loginfo table, add user.
        info = LoginInfo(user=user)
        info.save()
    else:
        info = LoginInfo.objects.get(user=user)

        if info.try_count < 3:
            # If user found and has tried to log in without success three
            # increment try count up to 3.
            tries = info.try_count + 1
            info.try_count = tries
            info.save()

        else:
            # If user failed to login after 3 times, check time passed since
            # last retry.
            timestamp = info.last_try.timestamp()
            elapsed = time.time() - timestamp
            return elapsed

class UpdateLog(LoginRequiredMixin, UpdateView):
    model = Joblogs
    form_class = UpdateLogForm
    template_name = 'reporting/updatelog.html'
    success_url = reverse_lazy('reporting:reports')
    login_url = '/login_user/'



class DeleteLog(LoginRequiredMixin, DeleteView):
    model = Joblogs
    success_url = reverse_lazy('reporting:reports')
    login_url = '/login_user/'