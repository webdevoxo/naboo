import sys
import os
import pymysql

from django.shortcuts import render, redirect
from django.http import JsonResponse, HttpResponse
import time
from django.contrib.auth.decorators import login_required
from logsaver.forms import ClientForm, SiteForm, JobForm, SimpleForm
from reporting.views import get_time
from django.db.models import Q

from reporting.models import (Jobs, Joblogs, Deptusers, Sites, Projects,
                              Costcats, Clients, Depts)
from user_mapping.models import UserMapping
import datetime


@login_required(login_url='reporting:login_main')
def index(request):
    mins = {'one': 0.016666, 'five': 0.08333, 'fifteen': 0.25, 'thirty': 0.5}
    start = interval = mins['five']   

    times = []
    while start < 8.01:
        times.append(get_time(start))
        start += interval

    user = {'user': request.user.username}
    context = {
        'clientform': ClientForm,
        'siteform': SiteForm,
        'jobform': JobForm,
        'simpleform': SimpleForm,
        'times': times
    }

    sql_depts = """SELECT DeptUsers.id, DeptUsers.deptid, Depts.NAME FROM
    DeptUsers, Depts
    WHERE
    Depts.deptid = DeptUsers.deptid
    AND
    DeptUsers.USER=%(user)s
    AND
    Depts.is_active=1
    """

    context['depts'] = [(i.NAME, i.deptid.deptid)
                        for i in Deptusers.objects.raw(sql_depts, user)]

    context['clients'] = Clients.objects.values('client').distinct()\
                         .filter(active=1)
    context['sites'] = Sites.objects.values('id', 'name').distinct()

    return render(request, 'logsaver/index.html', context)


@login_required(login_url='reporting:login_main')
def get_projects(request):
    client = request.POST.get('client')

    if client is None:
        return redirect('logsaver:index')

    projects = Projects.objects.filter(client=client, active=True)
    context = {'projects': projects}

    return render(request, 'logsaver/project.html', context)


@login_required(login_url='reporting:login_main')
def get_jobs(request):
    client = request.POST.get('client')
    project = request.POST.get('project')
    show_title = request.POST.get('show_title', False)  # Nouveau paramètre
    
    # Si project est vide, récupérer tous les jobs du client
    if project:
        jobs = Jobs.objects.filter(client=client, project=project, active=True)
    elif client:
        jobs = Jobs.objects.filter(client=client, active=True)
    else:
        jobs = Jobs.objects.none()
    
    # Filtrer les jobs archivés/annulés en vérifiant le statut dans flowr_db
    # Utilise PyMySQL directement pour supporter MariaDB 10.0+
    if jobs.exists():
        jobs_with_flowr_id = jobs.exclude(flowr_job_id__isnull=True)
        if jobs_with_flowr_id.exists():
            flowr_job_ids = list(jobs_with_flowr_id.values_list('flowr_job_id', flat=True))
            
            # Vérifier qu'on a au moins un job avec flowr_id
            if flowr_job_ids:
                try:
                    flowr_conn = pymysql.connect(
                        host=os.environ.get('FLOWR_DB_HOST', os.environ.get('DB_HOST', 'localhost')),
                        port=int(os.environ.get('FLOWR_DB_PORT', os.environ.get('DB_PORT', 3306))),
                        user=os.environ.get('FLOWR_DB_USER', ''),
                        password=os.environ.get('FLOWR_DB_PASSWORD', ''),
                        database=os.environ.get('FLOWR_DB_NAME', ''),
                        charset='utf8mb4',
                    )
                    cursor = flowr_conn.cursor()
                    
                    # Récupérer les IDs des jobs archivés/annulés/facturés ou avec clients inactifs
                    placeholders = ','.join(['%s'] * len(flowr_job_ids))
                    # Construire la liste de paramètres: flowr_job_ids + patterns LIKE
                    query_params = list(flowr_job_ids) + ['%archived%', '%cancel%', '%a archiver%', '%invoiced%', '%partially%']
                    cursor.execute(f"""
                        SELECT j.id FROM job j
                        LEFT JOIN client c ON j.client_id = c.id
                        WHERE j.id IN ({placeholders})
                          AND (
                            j.status LIKE %s 
                            OR j.status LIKE %s
                            OR j.status LIKE %s
                            OR (j.status LIKE %s AND j.status NOT LIKE %s)
                            OR c.active = 0
                          )
                    """, query_params)
                    
                    excluded_flowr_ids = [row[0] for row in cursor.fetchall()]
                    cursor.close()
                    flowr_conn.close()
                    
                    # Exclure les jobs archivés/annulés ou avec clients inactifs de la liste
                    if excluded_flowr_ids:
                        jobs = jobs.exclude(flowr_job_id__in=excluded_flowr_ids)
                        
                except Exception as e:
                    print(f"Error checking flowr_db status: {e}")
                    print(f"flowr_job_ids count: {len(flowr_job_ids)}")
                    print(f"query_params count: {len(query_params) if 'query_params' in locals() else 'not created'}")
                    # En cas d'erreur, retourner tous les jobs actifs sans filtrage supplémentaire
    
    context = {'jobs': jobs, 'show_title': show_title}

    return render(request, 'logsaver/job.html', context)


@login_required(login_url='reporting:login_main')
def get_refs(request):
    client = request.POST.get('client')
    project = request.POST.get('project')
    jobs = Jobs.objects.filter(client=client, project=project)
    context = {'jobs': jobs}

    return render(request, 'logsaver/title.html', context)


@login_required(login_url='reporting:login_main')
def get_job_by_ref(request):
    client = request.POST.get('client')
    project = request.POST.get('project')
    ref = request.POST.get('title')
    jobs = Jobs.objects.filter(client=client, project=project, title=ref)
    context = {'jobs': jobs, 'number': [i.number for i in jobs][0]}

    return render(request, 'logsaver/job.html', context)


@login_required(login_url='reporting:login_main')
def get_ref_by_job(request):
    client = request.POST.get('client')
    project = request.POST.get('project')
    job = request.POST.get('job')
    jobs = Jobs.objects.filter(client=client, project=project, number=job)
    context = {'jobs': jobs, 'title': [i.title for i in jobs][0]}

    return render(request, 'logsaver/title.html', context)


@login_required(login_url='reporting:login_main')
def get_cost_cat(request):
    client = request.POST.get('client')
    dept = request.POST.get('dept')
    
    # if client == 'NF_GENERIQUE':
    #     #  Cost category Non facturable que pour client NF_GENERIQUE 
    #     costcats = Costcats.objects.filter(client__client=client, active=True)
    # else:
    costcats = Costcats.objects.filter(deptid__deptid=dept, active=True)

    context = {'costcats': costcats}

    return render(request, 'logsaver/costcat.html', context)


@login_required(login_url='reporting:login_main')
def check_data(request):
    client = request.POST.get('client')
    project = request.POST.get('project')
    number = request.POST.get('job')
    title = request.POST.get('title')

    number = Jobs.objects.filter(client=client, project=project,
                                 number=number, title=title)
    context = {'job': number}

    return render(request, 'logsaver/action.html', context)


@login_required(login_url='reporting:login_main')
def get_site(request):
    client = request.POST.get('client')

    try:
        site_id = [i.site_id for i in Clients.objects.filter(client=client)][0]
    except Exception:
        site_id = ''

    sites = Sites.objects.all()

    context = {'site': site_id, 'sites': sites}

    return render(request, 'logsaver/site.html', context)


def get_latest_idx():
    last = Joblogs.objects.filter(~Q(idx__startswith='N')) \
        .extra({
        'idx': "CAST(idx as UNSIGNED)"
    }) \
        .order_by('idx').last()

    return str(int(last.idx) + 1)


@login_required(login_url='reporting:login_main')
def save_logs(request):
    dept_id = request.POST.get('dept')

    user = request.POST.get('user').upper()
    project = request.POST.get('project')
    number = request.POST.get('number')
    costcat = request.POST.get('costcat')
    comment = request.POST.get('comment')
    bt = request.POST.get('bt')
    client = request.POST.get('client')

    time_now = time.strftime("%H:%M:%S")
    date = request.POST.get('date') + ' ' + time_now
    end_date = request.POST.get('end_date') + ' ' + time_now

    #  Change idx to unsigned int so that sorting is easy.
    # last = Joblogs.objects.filter(~Q(idx__startswith='N'))\
    #     .extra({
    #         'idx' : "CAST(idx as UNSIGNED)"
    #     })\
    #     .order_by('idx').last()

    new_idx = get_latest_idx()

    dept = Depts.objects.get(deptid=dept_id)

    if not request.POST.get('end_date'):
        joblog = Joblogs(idx=new_idx, deptid=dept, costcat=costcat, client=client,
                         project=project, number=number, description=comment,
                         user=user, start=date, end_date=date, bt=bt)
        joblog.save()

        find = Joblogs.objects.filter(idx=new_idx)
        json_dict = {'message': 'logs non sauvegarder'}

        if find:
            # if logs saved, override message to 'saved'.
            json_dict['message'] = 'logs sauvegarder'

        return JsonResponse(json_dict)

    else:
        start_year, start_month, start_date = [int(i) for i in request.POST.get('date').split('-')]
        end_year = start_year
        end_month = start_month
        end_date = start_date

        if request.POST.get('end_date'):
            end_year, end_month, end_date = [int(i) for i in request.POST.get('end_date').split('-')]

        # could rewrite this using a list comprehension, but might be confusing later on.
        the_hour = int(time.strftime("%H"))
        the_minute = int(time.strftime("%M"))
        the_seconds = int(time.strftime("%S"))

        start_date_time = datetime.datetime(start_year, start_month, start_date, the_hour, the_minute, the_seconds)
        end_date_time = datetime.datetime(end_year, end_month, end_date, the_hour, the_minute, the_seconds)
        days = (end_date_time-start_date_time).days

        for day in range(0, days+1):
            new_idx = get_latest_idx()
            date = start_date_time + datetime.timedelta(days=day)
            
            # ignore weekends
            if dept.deptid == "26" and date.weekday() > 4:
                continue
            
            joblog = Joblogs(idx=new_idx, deptid=dept, costcat=costcat, client=client,
                             project=project, number=number, description=comment,
                             user=user, start=date, end_date=date, bt=bt)
            joblog.save()

        return JsonResponse({'message': 'done'})


@login_required(login_url='reporting:login_main')
def fetch(request):
    client = request.POST.get('client')
    number = request.POST.get('number')

    try:
        job = Jobs.objects.get(client=client, number=number)

        json_data = {
            'project': job.project,
            'title': job.title
        }
    except Exception:
        json_data = {'title': ''}

    return JsonResponse(json_data)


@login_required(login_url='reporting:login_main')
def create_job(request):
    client = request.POST.get('client')
    project = request.POST.get('project')
    number = request.POST.get('number')
    title = request.POST.get('title')

    json_data = {
        'project': 'projet existe, NON CRÉER !',
        'job': 'job existe, NON CRÉER !'
    }

    if not project:
        project = 'Default'

    project_exists = Projects.objects.filter(client=client, project=project)

    if not project_exists:
        project_idx = Projects.objects.all().last().idx
        new_project_idx = int(project_idx) + 1

        new_project = Projects(idx=new_project_idx, client=client,
                               project=project)
        new_project.save()

        json_data['project'] = 'NOUVEAU PROJET CRÉER.'

    job_exists = Jobs.objects.filter(client=client, number=number)

    if not job_exists:
        jobs_idx = Jobs.objects.all().last().idx
        new_job_idx = int(jobs_idx) + 1

        new_job = Jobs(idx=new_job_idx, client=client, project=project,
                       number=number, title=title)
        new_job.save()

        json_data['job'] = 'NOUVEAU JOB CRÉER.'

    return JsonResponse(json_data)


@login_required(login_url='reporting:login_main')
def create_client(request):
    client = request.POST.get('client')
    client_exists = Clients.objects.filter(client=client)
    json_data = {'client': 'Client existe'}

    if not client_exists:
        last_idx = Clients.objects.all().last().idx
        new_idx = int(last_idx) + 1

        client = Clients(idx=new_idx, client=client, active=1)
        client.save()

        json_data['client'] = 'NOUVEAU CLIENT CRÉER'

    return JsonResponse(json_data)


@login_required(login_url='reporting:login_main')
def create_site(request):
    site = request.POST.get('site')
    site_exists = Sites.objects.filter(name=site)
    json_data = {'site': 'Site existe'}

    if not site_exists:
        site = Sites(name=site)
        site.save()

        json_data['site'] = 'NOUVEAU SITE CRÉER'

    return JsonResponse(json_data)


@login_required(login_url='reporting:login_main')
def assign_site(request):
    client = request.POST.get('client')
    site_id = request.POST.get('site')

    client_obj = Clients.objects.get(client=client)
    site_obj = Sites.objects.get(pk=site_id)

    client_obj.site = site_obj
    client_obj.save()

    return JsonResponse({})


@login_required(login_url='reporting:login_main')
def bulk_timesheet_entry(request):
    """
    Vue principale pour l'interface de saisie des temps en bulk.
    Permet la saisie hebdomadaire de temps sur plusieurs jobs.
    """
    user = {'user': request.user.username}
    
    # Récupération des départements de l'utilisateur (même requête que index)
    sql_depts = """SELECT DeptUsers.id, DeptUsers.deptid, Depts.NAME FROM
    DeptUsers, Depts
    WHERE
    Depts.deptid = DeptUsers.deptid
    AND
    DeptUsers.USER=%(user)s
    AND
    Depts.is_active=1
    """
    
    depts = [(i.NAME, i.deptid.deptid)
             for i in Deptusers.objects.raw(sql_depts, user)]
    
    # Récupération des clients actifs
    clients = Clients.objects.values('client').distinct().filter(active=1).order_by('client')
    
    # Récupération de tous les jobs actifs (pour Section 2)
    all_active_jobs = Jobs.objects.filter(active=1).order_by('client', 'number')
    
    # Récupération de toutes les cost categories actives
    costcats = Costcats.objects.filter(active=True)
    
    # Récupérer le flowr_user_id de l'utilisateur connecté
    try:
        user_mapping = UserMapping.objects.get(user=request.user)
        flowr_user_id = user_mapping.flowr_user_id
        
        # Nouvelle approche : Récupérer les jobs actifs directement depuis flowr_db
        # puis enrichir avec les données de naboo si disponibles
        # Utilise PyMySQL directement pour supporter MariaDB 10.0+
        
        # Récupérer les jobs actifs pour CE creator dans flowr_db
        my_jobs = []
        flowr_conn = None
        try:
            flowr_conn = pymysql.connect(
                host=os.environ.get('FLOWR_DB_HOST', os.environ.get('DB_HOST', 'localhost')),
                port=int(os.environ.get('FLOWR_DB_PORT', os.environ.get('DB_PORT', 3306))),
                user=os.environ.get('FLOWR_DB_USER', ''),
                password=os.environ.get('FLOWR_DB_PASSWORD', ''),
                database=os.environ.get('FLOWR_DB_NAME', ''),
                charset='utf8mb4',
            )
            cursor = flowr_conn.cursor()
            cursor.execute("""
                SELECT 
                    j.id as flowr_job_id,
                    j.job_number,
                    j.name as title,
                    c.name as client,
                    p.name as project,
                    j.creator,
                    j.state
                FROM job j
                LEFT JOIN client c ON j.client_id = c.id
                LEFT JOIN project p ON j.project_id = p.id
                WHERE j.state = 1 
                  AND j.creator = %s
                ORDER BY c.name, j.job_number
            """, [flowr_user_id])
            
            columns = [col[0] for col in cursor.description]
            flowr_jobs = [dict(zip(columns, row)) for row in cursor.fetchall()]
            cursor.close()
            flowr_conn.close()
        except Exception as e:
            print(f"Error connecting to flowr_db: {e}")
            flowr_jobs = []
            if flowr_conn:
                flowr_conn.close()
        
        # Enrichir avec les données naboo si disponibles
        for job in flowr_jobs:
            # Chercher le job correspondant dans naboo
            try:
                naboo_job = Jobs.objects.filter(flowr_job_id=job['flowr_job_id']).first()
                if naboo_job:
                    job['naboo_id'] = naboo_job.id
                    job['naboo_number'] = naboo_job.number
                    job['code_affaire'] = naboo_job.code_affaire
                else:
                    job['naboo_id'] = None
                    job['naboo_number'] = None
                    job['code_affaire'] = None
            except:
                job['naboo_id'] = None
                job['naboo_number'] = None
                job['code_affaire'] = None
        
        my_jobs = flowr_jobs
            
    except UserMapping.DoesNotExist:
        my_jobs = []
        flowr_user_id = None
    
    context = {
        'username': request.user.username,
        'depts': depts,
        'clients': clients,
        'all_active_jobs': all_active_jobs,
        'costcats': costcats,
        'my_jobs': my_jobs,
        'flowr_user_id': flowr_user_id,
    }
    
    return render(request, 'logsaver/bulk_entry.html', context)
