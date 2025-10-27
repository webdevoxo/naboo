from django.shortcuts import render
from .flowr_pack_models import Users, Job
from reporting.models import Joblogs
from django.contrib.auth.decorators import user_passes_test, login_required
from reporting.views import get_bill_time, get_time
from .forms import SearchFields
from django.http import HttpResponse
import csv

def is_admin(user):
    user_groups = [i.name for i in user.groups.all()]
    return 'admin' in user_groups


def est_to_bt(flowr_est):
    return int(get_bill_time(flowr_est[:-3]))


def calc_dates(startdate, enddate):
    """
    Calculate start and end dates.
    :param startdate:
    :param enddate:
    :return:
    """

    if not startdate and not enddate:
        return '', ''

    start = "{0} 02:00%".format(startdate)
    end = "{0} 05:00%".format(enddate)

    return start, end


def get_logs(**kwargs):
    """
    Get log.

    :param kwargs: user, number, start/end
    :return:
    """
    sql = """SELECT
idx
FROM
JobLogs
WHERE
USER = %(user)s
AND
NUMBER LIKE %(number)s
AND
CLIENT LIKE %(client)s
"""
    if 'start' in kwargs:
        time_log = kwargs['start'][:-2] + '%'
        sql += "AND START LIKE %(time)s"

    else:
        time_log = kwargs['end'][:-2] + '%'
        sql += "AND END_DATE LIKE %(time)s"

    params = {
        'user': kwargs['user'],
        'number': kwargs['number'] + '%',
        'client': kwargs['client'] + '%',
        'time': time_log
    }

    return Joblogs.objects.raw(sql, params)


def get_times(comments):
    try:
        str_list = comments[comments.find('prod'): ].split()
        est_prod = str_list[str_list.index('prod:') + 1]
        est_ctrl = str_list[str_list.index('ctrl:') + 1]

        return est_prod, est_ctrl
    except Exception:
        return None, None

@user_passes_test(is_admin)
@login_required(login_url='reporting:login_main')
def index(request):
    """
    Used to generate compiled report of estimated Vs actual prod time.
    """

    context = {}
    data_arr = []
    all_data = []
    main_arr = []
    for_display = []
    current_user = ''

    tasks = date = end = client = user = ref = ''
    log_start_date = log_end_date = ''

    if request.method == 'POST':
        #  multiple values
        context['tasks_f'] = tasks = request.POST.getlist('task')
        context['client_f'] = client = request.POST.getlist('client')

        #  HTML is NOT correct, posted values for single fields are coming as
        #  list of 2 values. The data resides at index 0 of that list.
        context['start_f'] = date = request.POST.getlist('start_date')[0]
        context['end_f'] = end = request.POST.getlist('end_date')[0]
        context['ref_f'] = ref = request.POST.getlist('job')[0]
        context['user_f'] = user = request.POST.getlist('user')[0]

        log_start_date, log_end_date = calc_dates(date, end)

        context['form'] = SearchFields()

        sql = """SELECT
        job.id,
        task.id as tid,
        job.job_number as job_name,
        client.name as client_name,
        task.est_time_prod,
        task.est_time_ctrl,
        users.username,
        comment.body as comment_body,
        comment.created as comment_created,
        task.task_type,
        task.title as task_title,
        transition.from as from_field,
        transition.to as to_field
        from
        job
        LEFT JOIN task ON job.id=task.job_id
        LEFT JOIN comment ON comment.task_id=task.id
        LEFT JOIN project ON job.project_id=project.id
        JOIN client ON job.client_id=client.id
        JOIN transition ON transition.comment_id=comment.id
        JOIN users ON comment.user_id=users.id
        WHERE
        job.name LIKE %(job)s
        AND
        comment.user_id LIKE %(user)s
        AND
        transition.transition_type = 'status'
        """

        user_id = Users.get_user_id(user)
        
        if not user_id:
            user_id = '%'

        params = {
            'job': ref + '%',
            'user': user_id
        }

        if log_start_date and log_end_date:
            sql += " AND comment.created BETWEEN %(start)s AND %(end)s"
            params['start'] = log_start_date
            params['end'] = log_end_date

        if tasks:
            sql += " AND task.task_type in %(tasks)s"
            params['tasks'] = tasks

        if client:
            sql += " AND client.name in %(client)s"
            params['client'] = client

        sql += " ORDER BY job.job_number, comment.created ASC"

        jobs = Job.objects.raw(sql, params).using('flowrpack')

         #  This can be saved to a db table and retrieved from there.
        prod_from = ('En cours',)
        prod_to = ('A faire', 'A controller', 'A faire envoi',
                   'Verif. Correction')#, 'Attention required')

        qc_from = ('En cours CTRL',)
        qc_to = ('A faire', 'A faire envoi', 'A controller')#, 'Attention required')

        for data in jobs:
            data.comment_created = data.comment_created.strftime(
                "%Y-%m-%d %H:%M:%S")
            data.est_time_prod = data.est_time_prod.strftime("%H:%M:%S")
            data.est_time_ctrl = data.est_time_ctrl.strftime("%H:%M:%S")

            est_prod, est_ctrl = get_times(data.comment_body)
            
            if est_prod is not None:
                data.est_time_prod = est_prod

            if est_ctrl is not None:
                data.est_time_ctrl = est_ctrl

            if data.task_title is None:
                data.task_title = ''

            if data.from_field in prod_from and data.to_field in prod_to:
                data_arr.append([
                    data.username, {'end_time': data.comment_created},
                    data.job_name, data.client_name, data.est_time_prod,
                    data.task_type + ' ' + str(data.task_title), data.from_field, 
                    data.to_field
                ])

            if data.from_field in qc_from and data.to_field in qc_to:
                data_arr.append([
                    data.username, {'end_time': data.comment_created},
                    data.job_name, data.client_name, data.est_time_ctrl,
                    data.task_type + ' QC ' + str(data.task_title), data.from_field, 
                    data.to_field
                ])

        for i in data_arr:
            user = i[0]

            if not current_user or current_user != user:
                current_user = user
                all_data.append([])

            current_index = len(all_data) - 1
            all_data[current_index].append(i)

    
        for num in range(0, len(all_data)):
            main_arr.append([])

        for index, data in enumerate(all_data):
            try:
                for info in data:
                    if 'end_time' in info[1]:
                        log = get_logs(user=info[0], number=info[2],
                                       client=info[3],
                                       end=info[1]['end_time'])

                        for i in log:
                            key = "{user}**{ref}**{task}**{rev}**{client}**{estimated}"
                            key = key.format(user=i.user, ref=info[2], rev=i.rev,
                                             client=i.client, estimated=info[4],
                                             task=info[5])

                            if not main_arr[index]:
                                main_arr[index].append({})

                            if key not in main_arr[index][0]:
                                main_arr[index][0][key] = []

                                #  Holds dates
                                main_arr[index][0][key].append([])

                                #  Holds BT
                                main_arr[index][0][key].append([])

                                #  Holds time difference ( estimated - worked )
                                main_arr[index][0][key].append([])

                            if i.start not in main_arr[index][0][key][0]:
                                main_arr[index][0][key][0].append(i.start)
                                main_arr[index][0][key][1].append(i.bt)
            except Exception as e:
                continue

        for i in main_arr:
            try:
                for key, value in i[0].items():
                    datas =  key.split('**')
                    est_bt = get_bill_time(datas[-1])

                    x = round(sum([get_bill_time(i) for i in value[1]]), 3)

                    diff = get_time(round(est_bt - x, 3))
                    value[2] = diff

                    for_display.append({})
                    current_in = len(for_display) - 1

                    for_display[current_in]['user'] = datas[0]
                    for_display[current_in]['ref'] = datas[1]
                    for_display[current_in]['task'] = datas[2]

                     # for export csv
                    task_type, task = datas[2].split(' ', 1)
                    for_display[current_in]['task_type'] = task_type
                    for_display[current_in]['task_name'] = task

                    for_display[current_in]['client'] = datas[4]
                    for_display[current_in]['est'] = datas[5]
                    for_display[current_in]['dates'] = value[0]
                    for_display[current_in]['actual'] = value[1]
                    for_display[current_in]['diff'] = value[2]
                    for_display[current_in]['rev'] = datas[3]
                    for_display[current_in]['total'] = get_time(x)
            except Exception as e:
                import sys
                exc_type, exc_obj, tb = sys.exc_info()
                print('error: ', e)
                print('error art line: ', tb.tb_lineno)
                continue

    else:
        context['form'] = SearchFields()

    context['data'] = for_display

    if 'export' in request.POST:
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="compiled.csv"'
        writer = csv.writer(response)

        headers = ['Client', 'Job', 'Task', 'QC Task', 'Revision',
                   'estimated task time', 'User', 'date', 'actual times', 
                   'total time', 'difference']
        
        writer.writerow(headers)

        for infos in for_display:
            for key, date in enumerate(infos['dates']):
                data = [
                    infos['client'], infos['ref'], infos['task_type'], 
                    infos['task_name'], infos['rev'], infos['user'], 
                    date, infos['actual'][key]
                ]

                if key == 0:
                    data.append(infos['total'])
                    data.insert(5, infos['est'])
                    data.append(infos['diff'])
                else:
                    data.insert(5, '')

                writer.writerow(data)

        return response

    return render(request, 'compilation/main.html', context)
