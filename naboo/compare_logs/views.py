import csv
import datetime
import os
import sqlite3
import time
from django.shortcuts import render
from .forms import TtxForm
from .models import Profiles
from django.http import HttpResponse
from reporting.models import Joblogs
from reporting.views import get_time
from django.contrib.auth.decorators import login_required


def process_csv(file):
    with open(file, 'r') as csv_file:
        reader = csv.reader(csv_file)

        users = []
        dates = []
        bulk = []
        csv_data = []

        # use :memory: as db name for prod !
        conn = sqlite3.connect(':memory:')
        cur = conn.cursor()

        create_table = """CREATE TABLE IF NOT EXISTS compa (
timestamp varchar(255),
name varchar(255),
username varchar(255),
date_time varchar(255),
status varchar(255)
)"""

        cur.execute(create_table)

        for i, row in enumerate(reader):
            # Try to not overload cpu/ ram.
            time.sleep(0.004)

            # Start processing from first entry/ exit line.
            if row[0] != '' and i > 6:
                # get firstname and lastname
                fname = row[3].split()[0]
                lname = row[3].split()[-1]

                #  Should have used this code in models.py. Its already here
                #  and working, so leaving it here.
                prof_pack = Profiles.objects.using('flowrpack').filter(
                    firstname__icontains=fname, lastname__icontains=lname)
                
                prof_pack2 = Profiles.objects.using('flowrpack').filter(
                    firstname__icontains=lname, lastname__icontains=fname)
                
                prof_edi = Profiles.objects.using('flowredi').filter(
                    firstname__icontains=fname, lastname__icontains=lname)
               
                prof_edi2 = Profiles.objects.using('flowredi').filter(
                    firstname__icontains=lname, lastname__icontains=fname)

                username_pack = [i.user.username for i in prof_pack]
                username_pack2 = [i.user.username for i in prof_pack2]

                username_edi = [i.user.username for i in prof_edi]
                username_edi2 = [i.user.username for i in prof_edi2]

                if username_pack:
                    user = username_pack[0]

                elif username_edi:
                    user = username_edi[0]

                elif username_pack2:
                    user = username_pack2[0]

                elif username_edi2:
                    user = username_edi2[0]

                else:
                    user = ''

                # Get correct date format.
                date = row[0].split('/')
                day = int(date[0])
                month = int(date[1])
                year = int(date[2])

                # Get correct time format.
                time_s = row[1].split(':')
                hour = int(time_s[0])
                minute = int(time_s[1])
                sec = int(time_s[2])

                # Get correct datetime format.
                day_frmt = "{0:02d}/{1:02d}/{2:02d}".format(day, month, year)
                time_frmt = "{0:02d}:{1:02d}:{2:02d}".format(hour, minute, sec)
                dtime = day_frmt + ' ' + time_frmt

                # Used to get correct datetime object from date string.
                try:
                    # Year is only two digits.
                    dtime_obj = datetime.datetime.strptime(dtime,
                                                           '%d/%m/%y %H:%M:%S')
                except ValueError:
                    # Year is four digits.
                    dtime_obj = datetime.datetime.strptime(dtime,
                                                           '%d/%m/%Y %H:%M:%S')

                timestamp = dtime_obj.timestamp()

                # Used for date_time field in sqlite3 db.
                c_date = dtime_obj.strftime('%d/%m/%Y %H:%M:%S')
                # Date part appended to dates list for sql query.
                date_for_sql = c_date.split()[0]

                if row[3] not in users:
                    users.append(row[3])

                if date_for_sql not in dates:
                    dates.append(date_for_sql)

                bulk.append((timestamp, row[3], user, c_date, row[6]))

        insert_data = """INSERT INTO Compa (
timestamp,
name,
username,
date_time,
status)
VALUES (?, ?, ?, ?, ?)"""

        cur.executemany(insert_data, bulk)
        conn.commit()

        tme = datetime.datetime.now()
        file_name = tme.strftime('%d-%m-%Y_%H-%M-%S')

        disposition = 'attachment;filename={0}.csv'.format(file_name)
        response = HttpResponse(content_type='text/csv', charset='utf-8')
        response['Content-Disposition'] = disposition

        title = ('date', 'name', 'username', 'in', 'out', 'presence',
                 'clocked_in', 'clocked_out')

        writer = csv.writer(response)
        writer.writerow(title)

        io_sql = """select date_time from compa
where
name=?
and
date_time between '{0}' and '{1}'
and
status like '%{2}%'
ORDER BY date_time {3} limit 1;"""

        quad_sql = """select distinct username from compa
where name=?;"""

        presence_sql = """SELECT sum(timestamp) from compa
WHERE
name=?
and
date_time between '{0}' and '{1}'
and
status like '%{2}%'
and
status not like '%A.P.B%';"""

        clocked_io = """select count(status) from Compa
where
name=?
and
date_time between '{0}' and '{1}'
and
status like '%{2}%'
and
status not like '%A.P.B%';"""

        for name in users:
            for date in dates:
                start = date + ' 04:00:00'

                # convert date to int, add 1 and back to str.
                if date != dates[-1]:
                    d_obj = datetime.datetime.strptime(date, '%d/%m/%Y')
                    end_obj = d_obj + datetime.timedelta(days=1)
                    end = end_obj.strftime('%d/%m/%Y') + ' 03:00:00'

                else:
                    end = date + ' 23:59:59'

                in_query = io_sql.format(start, end, 'entry', 'ASC')
                out_query = io_sql.format(start, end, 'exit', 'DESC')

                presence = presence_sql.format(start, end, 'entry')
                absence = presence_sql.format(start, end, 'exit')

                clocked_in = clocked_io.format(start, end, 'entry')
                clocked_out = clocked_io.format(start, end, 'exit')

                cur.execute(in_query, (name,))
                data = cur.fetchall()
                in_time = [i for i in data]

                if in_time:
                    in_time = in_time[0][0]

                else:
                    in_time = 0

                cur.execute(out_query, (name,))
                data = cur.fetchall()
                out_time = [i for i in data]

                if out_time:
                    out_time = out_time[0][0]

                else:
                    out_time = 0

                cur.execute(quad_sql, (name,))
                data = cur.fetchall()
                quad = [i for i in data]

                if quad:
                    quad = quad[0][0]

                    if not quad:
                        quad = 'quad not found'

                else:
                    quad = 'quad not found'

                cur.execute(clocked_in, (name,))
                data = cur.fetchall()
                clocked_in_count = [i for i in data][0][0]

                cur.execute(clocked_out, (name,))
                data = cur.fetchall()
                clocked_out_count = [i for i in data][0][0]

                cur.execute(presence, (name,))
                data = cur.fetchall()
                time_in = [i for i in data]

                if time_in:
                    time_in = time_in[0][0]
                else:
                    time_in = 0

                cur.execute(absence, (name,))
                data = cur.fetchall()
                time_out = [i for i in data]

                if time_out:
                    time_out = time_out[0][0]
                else:
                    time_out = 0

                try:
                    total_presence = get_time((time_out - time_in) / 3600)

                    writer.writerow((date, name, quad, in_time, out_time,
                                     total_presence, clocked_in_count,
                                     clocked_out_count))
                except TypeError:
                    continue

        conn.close()

        return response

def edition_csv(file):
    with open(file, 'r') as csv_file:
        reader = csv.reader(csv_file, delimiter=';')

        tme = datetime.datetime.now()
        file_name = tme.strftime('%d-%m-%Y_%H-%M-%S')

        disposition = 'attachment;filename={0}.csv'.format(file_name)
        response = HttpResponse(content_type='text/csv', charset='utf-8')
        response['Content-Disposition'] = disposition

        export = csv.writer(response)

        export.writerow(('Quad', 'Nom', 'Prenom', 'Presence minutes',
                         'Production minutes', 'Ratio%'))

        for row in reader:
            try:
                to_time_start = time.strptime(row[6], '%d/%m/%Y')
                to_time_end = time.strptime(row[7], '%d/%m/%Y')
                time_frmt = '%Y-%m-%d'

                start = time.strftime(time_frmt, to_time_start)
                end = time.strftime(time_frmt, to_time_end)

            except Exception:
                continue

            if row[1] != 'Nom':
                if not row[1]:
                    name = row[0]
                elif row[0] == 'CARD' and row[1] == 'CARD':
                    continue
                else:
                    name = row[1]

                if name:
                    fname, lname = name.split()

                    prof_pack = Profiles.objects.using('flowrpack').filter(
                        firstname__icontains=fname, lastname__icontains=lname)

                    prof_pack2 = Profiles.objects.using('flowrpack').filter(
                        firstname__icontains=lname, lastname__icontains=fname)

                    uname1 = [i.user.username for i in prof_pack]
                    uname2 = [i.user.username for i in prof_pack2]
                    times = []

                    if uname1:
                        data = Joblogs.get_logs(uname1.pop(), start, end)
                    else:
                        data = Joblogs.get_logs(uname2.pop(), start, end)

                    if data:

                        for log in data:
                            hr, mn = log.bt.split(':')
                            seconds = (int(hr) * 3600) + (int(mn) * 60)
                            times.append(seconds)

                    prod_min = sum(times) / 60

                    if row[3] != '0':
                        ratio = prod_min / float(row[3].replace(',', '.'))
                        ratio = round(ratio * 100, 3)

                        export.writerow((row[0], row[1], row[2], row[3],
                                         prod_min, ratio))
    return response
    
@login_required(login_url='reporting:login_main')
def generate(request):
    context = {'form': TtxForm}
    file_folder = os.path.dirname(__file__) + '/csv/'

    if request.method == 'POST':
        form = TtxForm(request.POST, request.FILES)

        if form.is_valid():
            f = request.FILES['csv']
            csv_f = file_folder + f.name

            with open(csv_f, 'wb') as uf:
                uf.write(f.read())

            return process_csv(csv_f)

        else:
            context['error'] = form.errors

    return render(request, template_name='compare_logs/index.html',
                  context=context)

@login_required(login_url='reporting:login_main')
def edition_file(request):
    context = {'form': TtxForm}
    file_folder = os.path.dirname(__file__) + '/csv/'

    if request.method == 'POST':
        form = TtxForm(request.POST, request.FILES)

        if form.is_valid():
            f = request.FILES['csv']
            csv_f = file_folder + f.name

            with open(csv_f, 'wb') as uf:
                uf.write(f.read())

            return edition_csv(csv_f)

        else:
            context['error'] = form.errors

    return render(request, template_name='compare_logs/index.html',
                  context=context)