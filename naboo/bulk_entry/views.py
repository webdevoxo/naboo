from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.db import connections

from reporting.models import Joblogs, Jobs, Deptusers, Clients, Costcats, Depts
from user_mapping.models import UserMapping
import json
import hashlib
import os
import pymysql
from datetime import datetime


@login_required(login_url='reporting:login_main')
def index(request):
    """
    Vue principale pour l'interface de saisie des temps en bulk.
    Permet la saisie hebdomadaire de temps sur plusieurs jobs.
    """
    user = {'user': request.user.username}
    
    # Récupération des départements de l'utilisateur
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
    
    # Récupération des cost categories actives pour les départements de l'utilisateur
    user_dept_ids = [dept_id for dept_name, dept_id in depts]
    costcats = Costcats.objects.filter(active=True, deptid__deptid__in=user_dept_ids)

    # Récupérer le flowr_user_id de l'utilisateur connecté
    try:
        user_mapping = UserMapping.objects.get(user=request.user)
        flowr_user_id = user_mapping.flowr_user_id
        
        # Récupérer les jobs actifs directement depuis flowr_db
        # Source de vérité : flowr_db.job (state=1, creator=X)
        # Utilise PyMySQL directement pour supporter MariaDB 10.0+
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
                    j.state,
                    j.status
                FROM job j
                LEFT JOIN client c ON j.client_id = c.id
                LEFT JOIN project p ON j.project_id = p.id
                WHERE j.state = 1 
                  AND j.creator = %s
                  AND (j.status NOT LIKE '%%archived%%' OR j.status IS NULL)
                  AND (j.status NOT LIKE '%%cancel%%' OR j.status IS NULL)
                  AND (j.status NOT LIKE '%%a archiver%%' OR j.status IS NULL)
                  AND NOT (j.status LIKE '%%invoiced%%' AND j.status NOT LIKE '%%partially%%')
                  AND (c.active = 1 OR c.active IS NULL)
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
        
        # Enrichir avec les données naboo si disponibles (pour code_affaire, etc.)
        for job in flowr_jobs:
            try:
                naboo_job = Jobs.objects.filter(flowr_job_id=job['flowr_job_id']).first()
                if naboo_job:
                    job['naboo_id'] = naboo_job.id
                    job['naboo_number'] = naboo_job.number
                    job['code_affaire'] = naboo_job.code_affaire
                    job['deptid'] = naboo_job.deptid
                else:
                    job['naboo_id'] = None
                    job['naboo_number'] = None
                    job['code_affaire'] = None
                    job['deptid'] = None
            except:
                job['naboo_id'] = None
                job['naboo_number'] = None
                job['code_affaire'] = None
                job['deptid'] = None
        
        my_jobs = flowr_jobs
            
    except UserMapping.DoesNotExist:
        my_jobs = []
        flowr_user_id = None

    context = {
        'username': request.user.username,
        'depts': depts,
        'clients': clients,
        'costcats': costcats,
        'my_jobs': my_jobs,
        'flowr_user_id': flowr_user_id,
    }
    
    return render(request, 'bulk_entry/index.html', context)


@login_required(login_url='reporting:login_main')
@require_POST
def save_bulk_logs(request):
    """
    Sauvegarde les temps en bulk (Section 1 + Section 2 + Section 3)
    
    Format des données reçues :
    {
        'start_date': '2025-10-24',
        'end_date': '2025-10-24',
        'section1_lines': [...],  # Mes Jobs (RDP)
        'section2_lines': [...],  # Autres Jobs
        'section3_lines': [...]   # Temps Admin
    }
    """
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Méthode non autorisée'}, status=405)
    
    try:
        # Parser les données JSON
        data = json.loads(request.body)
        
        username = request.user.username
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        
        # Utiliser la date de FIN comme date du log (règle métier)
        # Format avec heures : YYYY-MM-DD HH:MM:SS
        log_start = f"{end_date} 07:00:00"  # Date de fin + heure début journée
        log_end = f"{end_date} 16:00:00"    # Date de fin + heure fin journée
        
        # Récupérer le département de l'utilisateur
        user_dept = Deptusers.objects.filter(user=request.user).first()
        if not user_dept:
            return JsonResponse({
                'success': False,
                'error': 'Aucun département trouvé pour cet utilisateur'
            }, status=400)
        
        # Récupérer l'objet Depts (pour ForeignKey)
        user_dept_obj = user_dept.deptid
        user_dept_id = user_dept.deptid.deptid  # Pour logs/debug
        
        saved_count = 0
        errors = []
        
        # ========== SECTION 1 : Mes Jobs (RDP/Owner) ==========
        section1_lines = data.get('section1_lines', [])
        
        for job_line in section1_lines:
            try:
                # Générer idx unique
                timestamp = datetime.now().timestamp()
                unique_str = f"{username}_{end_date}_{job_line['job_number']}_{timestamp}"
                idx = hashlib.md5(unique_str.encode()).hexdigest()
                
                # Créer l'entrée JobLogs
                Joblogs.objects.create(
                    idx=idx,
                    deptid=user_dept_obj,
                    costcat=job_line.get('costcat', ''),
                    client=job_line.get('client', ''),
                    project=job_line.get('project', ''),
                    number=job_line.get('job_number', ''),
                    description=job_line.get('title', ''),
                    user=username,
                    start=log_start,
                    end_date=log_end,
                    bt=job_line.get('time', '00:00'),
                    comment=job_line.get('comment', ''),
                    flowr_job_id=job_line.get('flowr_job_id')
                )
                saved_count += 1
                
            except Exception as e:
                errors.append(f"Erreur Section 1 job {job_line.get('job_number', '?')}: {str(e)}")
        
        # ========== SECTION 2 : Autres Jobs (Contributeur) ==========
        section2_lines = data.get('section2_lines', [])
        
        for job_line in section2_lines:
            try:
                # Générer idx unique
                timestamp = datetime.now().timestamp()
                unique_str = f"{username}_{end_date}_{job_line['job_number']}_{timestamp}"
                idx = hashlib.md5(unique_str.encode()).hexdigest()
                
                # Créer l'entrée JobLogs
                Joblogs.objects.create(
                    idx=idx,
                    deptid=user_dept_obj,
                    costcat=job_line.get('costcat', ''),
                    client=job_line.get('client', ''),
                    project=job_line.get('project', ''),
                    number=job_line.get('job_number', ''),
                    description=job_line.get('title', ''),
                    user=username,
                    start=log_start,
                    end_date=log_end,
                    bt=job_line.get('time', '00:00'),
                    comment=job_line.get('comment', ''),
                    flowr_job_id=job_line.get('flowr_job_id')
                )
                saved_count += 1
                
            except Exception as e:
                errors.append(f"Erreur Section 2 job {job_line.get('job_number', '?')}: {str(e)}")
        
        # ========== SECTION 3 : Temps Administratifs ==========
        section3_lines = data.get('section3_lines', [])
        
        # Récupérer le département NF
        try:
            nf_dept_obj = Depts.objects.get(name='NF')
        except Depts.DoesNotExist:
            # Fallback : utiliser le département de l'utilisateur
            nf_dept_obj = user_dept_obj
        
        for admin_line in section3_lines:
            try:
                # Générer idx unique
                timestamp = datetime.now().timestamp()
                unique_str = f"{username}_{end_date}_{admin_line['costcat']}_{timestamp}"
                idx = hashlib.md5(unique_str.encode()).hexdigest()
                
                # Créer l'entrée JobLogs
                Joblogs.objects.create(
                    idx=idx,
                    deptid=nf_dept_obj,
                    costcat=admin_line.get('costcat', ''),
                    client='NF_GENERIQUE',
                    project='',
                    number='JOB_NF',
                    description='',
                    user=username,
                    start=log_start,
                    end_date=log_end,
                    bt=admin_line.get('time', '00:00'),
                    comment=admin_line.get('comment', ''),
                    flowr_job_id=None
                )
                saved_count += 1
                
            except Exception as e:
                errors.append(f"Erreur Section 3 {admin_line.get('costcat', '?')}: {str(e)}")
        
        # Réponse
        if errors:
            return JsonResponse({
                'success': True,
                'count': saved_count,
                'errors': errors,
                'message': f'{saved_count} entrée(s) sauvegardée(s) avec {len(errors)} erreur(s)'
            })
        else:
            return JsonResponse({
                'success': True,
                'count': saved_count,
                'message': f'{saved_count} entrée(s) sauvegardée(s) avec succès'
            })
    
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Format JSON invalide'
        }, status=400)
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Erreur serveur: {str(e)}'
        }, status=500)
