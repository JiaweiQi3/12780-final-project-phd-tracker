import csv
from datetime import date, timedelta

from django.contrib import messages
from django.db.models import Count
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from openpyxl import Workbook
from openpyxl.styles import Font

from .forms import ApplicationForm, ContactForm, ProgramForm
from .models import Application, Contact, Program, ResearchArea, School

# The dashboard lists things that are due within this many days.
UPCOMING_DAYS = 14

# The term that all of these applications are for. Every deadline belongs
# to this one application cycle, so the pages show dates without the year.
APPLICATION_TERM = "Fall 2027"


def dashboard(request):
    today = date.today()
    soon = today + timedelta(days=UPCOMING_DAYS)

    # Part 1: what is next.
    upcoming_programs = Program.objects.filter(deadline__gte=today, deadline__lte=soon)
    upcoming_programs = upcoming_programs.select_related("school", "application").order_by("deadline")

    waiting_contacts = Contact.objects.filter(status="sent", reply_due__lte=soon)
    waiting_contacts = waiting_contacts.select_related("program__school").order_by("reply_due")

    # Part 2: numbers for the four charts.
    # Chart 1: how many applications are in each status.
    status_labels = []
    status_counts = []
    for code, label in Application.STATUS_CHOICES:
        status_labels.append(label)
        status_counts.append(Application.objects.filter(status=code).count())

    # Chart 2: days left until each deadline that has not passed yet.
    # The label is the short name of the school, so that it fits under a bar.
    deadline_labels = []
    days_left = []
    upcoming = Program.objects.filter(deadline__gte=today).select_related("school")
    for program in upcoming.order_by("deadline"):
        deadline_labels.append(program.school.abbr)
        days_left.append(program.days_left())

    # Chart 3: materials done and missing for each program.
    program_labels = []
    materials_done = []
    materials_missing = []
    for program in Program.objects.select_related("school", "application").order_by("deadline"):
        program_labels.append(program.school.abbr)
        if hasattr(program, "application"):
            done = program.application.materials_done()
        else:
            done = 0
        materials_done.append(done)
        materials_missing.append(4 - done)

    # Chart 4: how many professors work in each research area.
    area_labels = []
    area_counts = []
    for area in ResearchArea.objects.annotate(contact_count=Count("contact")).order_by("name"):
        area_labels.append(area.name)
        area_counts.append(area.contact_count)

    # Part 3: one marker per school for the map.
    school_markers = []
    for school in School.objects.annotate(program_count=Count("program")):
        marker = {
            "name": school.name,
            "city": school.city + ", " + school.state,
            "lat": school.lat,
            "lon": school.lon,
            "programs": school.program_count,
        }
        school_markers.append(marker)

    # Everything the JavaScript on the page needs, in one dictionary.
    chart_data = {
        "status_labels": status_labels,
        "status_counts": status_counts,
        "deadline_labels": deadline_labels,
        "days_left": days_left,
        "program_labels": program_labels,
        "materials_done": materials_done,
        "materials_missing": materials_missing,
        "area_labels": area_labels,
        "area_counts": area_counts,
        "school_markers": school_markers,
    }

    context = {
        "upcoming_programs": upcoming_programs,
        "waiting_contacts": waiting_contacts,
        "upcoming_days": UPCOMING_DAYS,
        "application_term": APPLICATION_TERM,
        "program_count": Program.objects.count(),
        "contact_count": Contact.objects.count(),
        "school_count": School.objects.count(),
        "chart_data": chart_data,
        "active_page": "dashboard",
    }
    return render(request, "tracker/dashboard.html", context)


def program_list(request):
    programs = Program.objects.select_related("school", "application").order_by("deadline")

    # Optional filter, for example /programs/?status=submitted
    status = request.GET.get("status", "")
    if status != "":
        programs = programs.filter(application__status=status)

    context = {
        "programs": programs,
        "status": status,
        "status_choices": Application.STATUS_CHOICES,
        "active_page": "programs",
    }
    return render(request, "tracker/program_list.html", context)


def program_add(request):
    if request.method == "POST":
        form = ProgramForm(request.POST)
        if form.is_valid():
            program = form.save()
            # Every program gets one application record to track my progress.
            Application.objects.create(program=program)
            messages.success(request, "Program added.")
            return redirect("program_list")
    else:
        form = ProgramForm()

    context = {"form": form, "title": "Add a program", "active_page": "programs"}
    return render(request, "tracker/form.html", context)


def program_edit(request, program_id):
    program = get_object_or_404(Program, pk=program_id)

    if request.method == "POST":
        form = ProgramForm(request.POST, instance=program)
        if form.is_valid():
            form.save()
            messages.success(request, "Program updated.")
            return redirect("program_list")
    else:
        form = ProgramForm(instance=program)

    context = {"form": form, "title": "Edit " + str(program), "active_page": "programs"}
    return render(request, "tracker/form.html", context)


def application_edit(request, application_id):
    application = get_object_or_404(Application, pk=application_id)

    if request.method == "POST":
        form = ApplicationForm(request.POST, instance=application)
        if form.is_valid():
            form.save()
            messages.success(request, "Application updated.")
            return redirect("program_list")
    else:
        form = ApplicationForm(instance=application)

    context = {"form": form, "title": str(application), "active_page": "programs"}
    return render(request, "tracker/form.html", context)


def contact_list(request):
    contacts = Contact.objects.select_related("program__school").prefetch_related("research_areas")
    contacts = contacts.order_by("program__school__abbr", "program__department", "rank")

    # Optional filter, for example /contacts/?status=sent
    status = request.GET.get("status", "")
    if status != "":
        contacts = contacts.filter(status=status)

    context = {
        "contacts": contacts,
        "status": status,
        "status_choices": Contact.STATUS_CHOICES,
        "active_page": "contacts",
    }
    return render(request, "tracker/contact_list.html", context)


def contact_add(request):
    if request.method == "POST":
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Professor added.")
            return redirect("contact_list")
    else:
        form = ContactForm()

    context = {"form": form, "title": "Add a professor", "active_page": "contacts"}
    return render(request, "tracker/form.html", context)


def contact_edit(request, contact_id):
    contact = get_object_or_404(Contact, pk=contact_id)

    if request.method == "POST":
        form = ContactForm(request.POST, instance=contact)
        if form.is_valid():
            form.save()
            messages.success(request, "Professor updated.")
            return redirect("contact_list")
    else:
        form = ContactForm(instance=contact)

    context = {"form": form, "title": "Edit " + contact.professor, "active_page": "contacts"}
    return render(request, "tracker/form.html", context)


@require_POST
def contact_approve(request, contact_id):
    contact = get_object_or_404(Contact, pk=contact_id)
    try:
        contact.approve()
        messages.success(request, "Email to " + contact.professor + " approved.")
    except ValueError as error:
        messages.error(request, str(error))
    return redirect("contact_list")


@require_POST
def contact_send(request, contact_id):
    contact = get_object_or_404(Contact, pk=contact_id)
    try:
        contact.send()
        messages.success(request, "Email to " + contact.professor + " marked as sent.")
    except ValueError as error:
        messages.error(request, str(error))
    return redirect("contact_list")


# ---------- Search ----------

def search(request):
    # The text typed into the search box in the top bar.
    query = request.GET.get("q", "").strip()

    programs = []
    contacts = []
    if query != "":
        schools = School.objects.filter(abbr__iexact=query)
        if schools.exists():
            # The text is exactly a school's short name, for example MIT.
            # Show only that school, or "mit" would also find "Unit commitment".
            programs = Program.objects.filter(school__in=schools)
            contacts = Contact.objects.filter(program__in=programs)
        else:
            # A program matches when the text is part of the school's name,
            # the school's short name, the department, or its short name.
            # "|" joins the searches into one list.
            programs = (
                Program.objects.filter(school__name__icontains=query)
                | Program.objects.filter(school__abbr__icontains=query)
                | Program.objects.filter(department__icontains=query)
                | Program.objects.filter(department_abbr__icontains=query)
            )
            # A professor matches by name or research area,
            # or by working in one of the programs found above.
            contacts = (
                Contact.objects.filter(professor__icontains=query)
                | Contact.objects.filter(research_areas__name__icontains=query)
                | Contact.objects.filter(program__in=programs)
            )

        programs = programs.select_related("school", "application").distinct().order_by("deadline")
        contacts = contacts.select_related("program__school").prefetch_related("research_areas")
        contacts = contacts.distinct().order_by("professor")

    context = {
        "query": query,
        "programs": programs,
        "contacts": contacts,
        "active_page": "search",
    }
    return render(request, "tracker/search.html", context)


# ---------- Export ----------

def program_rows():
    """The programs as rows of a table. The first row is the header."""
    rows = [["School", "Department", "Degree", "Deadline", "Tier", "Fee", "Status", "Materials done"]]
    for program in Program.objects.select_related("school", "application").order_by("deadline"):
        if hasattr(program, "application"):
            status = program.application.get_status_display()
            done = program.application.materials_done()
        else:
            status = ""
            done = 0
        rows.append(
            [
                program.school.name,
                program.department,
                program.degree,
                program.deadline,
                program.get_tier_display(),
                program.fee,
                status,
                done,
            ]
        )
    return rows


def contact_rows():
    """The professors as rows of a table. The first row is the header."""
    rows = [
        ["School", "Department", "Professor", "Title", "Rank", "Status", "Sent on", "Follow up on", "Research areas"]
    ]
    contacts = Contact.objects.select_related("program__school").prefetch_related("research_areas")
    for contact in contacts.order_by("program__school__abbr", "rank"):
        area_names = []
        for area in contact.research_areas.all():
            area_names.append(area.name)
        rows.append(
            [
                contact.program.school.name,
                contact.program.department,
                contact.professor,
                contact.title,
                contact.rank,
                contact.get_status_display(),
                contact.sent_on,
                contact.reply_due,
                ", ".join(area_names),
            ]
        )
    return rows


def make_header_bold(sheet):
    """Make the first row of a sheet bold and keep it visible when scrolling."""
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    sheet.freeze_panes = "A2"


def export_xlsx(request):
    """One Excel file with three sheets."""
    workbook = Workbook()

    # Sheet 1: programs with their application status.
    programs_sheet = workbook.active
    programs_sheet.title = "Programs"
    for row in program_rows():
        programs_sheet.append(row)
    make_header_bold(programs_sheet)

    # Sheet 2: professors.
    contacts_sheet = workbook.create_sheet("Contacts")
    for row in contact_rows():
        contacts_sheet.append(row)
    make_header_bold(contacts_sheet)

    # Sheet 3: a small summary.
    summary_sheet = workbook.create_sheet("Summary")
    summary_sheet.append(["Item", "Count"])
    summary_sheet.append(["Schools", School.objects.count()])
    summary_sheet.append(["Programs", Program.objects.count()])
    summary_sheet.append(["Professors", Contact.objects.count()])
    for code, label in Application.STATUS_CHOICES:
        count = Application.objects.filter(status=code).count()
        summary_sheet.append(["Applications: " + label, count])
    make_header_bold(summary_sheet)

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="phd_tracker.xlsx"'
    workbook.save(response)
    return response


def csv_response(rows, filename):
    """Turn rows into a CSV file that the browser downloads."""
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="' + filename + '"'
    writer = csv.writer(response)
    for row in rows:
        writer.writerow(row)
    return response


def export_programs_csv(request):
    return csv_response(program_rows(), "programs.csv")


def export_contacts_csv(request):
    return csv_response(contact_rows(), "professors.csv")
