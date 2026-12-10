from datetime import date, timedelta
from io import BytesIO

import pytest
from django.core.management import call_command
from django.urls import reverse
from openpyxl import load_workbook

from tracker.forms import ContactForm, ProgramForm
from tracker.models import Application, Contact, Program, ResearchArea, School


def make_school():
    """Create one school to use in a test."""
    return School.objects.create(
        name="Test University", abbr="TU", city="Pittsburgh", state="PA",
        lat=40.44, lon=-79.99,
    )


def make_program():
    """Create one program (and its school and application) to use in a test."""
    school = make_school()
    program = Program.objects.create(
        school=school, department="Civil Engineering", department_abbr="CE", degree="PhD",
        deadline=date.today() + timedelta(days=10),
    )
    Application.objects.create(program=program)
    return program


# ---------- Models ----------

@pytest.mark.django_db
def test_program_saves_and_counts_days_left():
    program = make_program()

    assert Program.objects.count() == 1
    assert str(program) == "TU - Civil Engineering"
    assert program.days_left() == 10


@pytest.mark.django_db
def test_application_counts_finished_materials():
    program = make_program()
    application = program.application
    application.sop_done = True
    application.cv_done = True
    application.save()

    assert application.materials_done() == 2


@pytest.mark.django_db
def test_application_knows_when_it_was_submitted():
    program = make_program()
    application = program.application
    assert application.was_submitted() is False

    application.status = "admitted"
    assert application.was_submitted() is True


@pytest.mark.django_db
def test_application_lists_missing_materials():
    program = make_program()
    application = program.application
    application.sop_done = True
    application.transcript_done = True
    application.save()

    assert application.missing_materials() == ["CV", "Recommendation letters"]
    assert application.materials_percent() == 50


@pytest.mark.django_db
def test_program_urgency_depends_on_days_left():
    program = make_program()

    program.deadline = date.today() + timedelta(days=3)
    assert program.urgency() == "urgent"

    program.deadline = date.today() + timedelta(days=10)
    assert program.urgency() == "soon"

    program.deadline = date.today() + timedelta(days=40)
    assert program.urgency() == "later"

    program.deadline = date.today() - timedelta(days=1)
    assert program.urgency() == "past"


@pytest.mark.django_db
def test_contact_can_have_many_research_areas():
    program = make_program()
    contact = Contact.objects.create(program=program, professor="Dr. Test")
    power = ResearchArea.objects.create(name="Power systems")
    policy = ResearchArea.objects.create(name="Energy policy")
    contact.research_areas.add(power, policy)

    assert contact.research_areas.count() == 2
    assert power.contact_set.count() == 1


# ---------- The outreach rule ----------

@pytest.mark.django_db
def test_send_fails_when_email_is_not_approved():
    program = make_program()
    contact = Contact.objects.create(program=program, professor="Dr. Test")

    with pytest.raises(ValueError):
        contact.send()

    assert contact.status == "queued"
    assert contact.sent_on is None


@pytest.mark.django_db
def test_send_sets_reply_due_14_days_later():
    program = make_program()
    contact = Contact.objects.create(program=program, professor="Dr. Test")

    contact.approve()
    contact.send()

    assert contact.status == "sent"
    assert contact.sent_on == date.today()
    assert contact.reply_due == date.today() + timedelta(days=14)


@pytest.mark.django_db
def test_contact_is_overdue_after_reply_window():
    program = make_program()
    contact = Contact.objects.create(
        program=program, professor="Dr. Test", status="sent",
        sent_on=date.today() - timedelta(days=20),
        reply_due=date.today() - timedelta(days=6),
    )

    assert contact.is_overdue() is True


# ---------- Forms ----------

@pytest.mark.django_db
def test_program_form_rejects_past_deadline():
    school = make_school()
    form = ProgramForm(data={
        "school": school.id,
        "department": "Civil Engineering",
        "department_abbr": "CE",
        "degree": "PhD",
        "deadline": date.today() - timedelta(days=1),
        "tier": "match",
        "fee": 50,
    })

    assert form.is_valid() is False
    assert "deadline" in form.errors


@pytest.mark.django_db
def test_contact_form_rejects_duplicate_rank():
    program = make_program()
    Contact.objects.create(program=program, professor="Dr. First", rank=1)
    form = ContactForm(data={
        "program": program.id,
        "professor": "Dr. Second",
        "rank": 1,
        "status": "queued",
    })

    assert form.is_valid() is False
    assert "rank" in form.errors


# ---------- Pages ----------

@pytest.mark.django_db
def test_pages_load(client):
    make_program()
    page_names = ["dashboard", "program_list", "program_add", "contact_list", "contact_add", "search"]

    for name in page_names:
        response = client.get(reverse(name))
        assert response.status_code == 200


@pytest.mark.django_db
def test_adding_a_program_also_creates_its_application(client):
    school = make_school()
    response = client.post(reverse("program_add"), {
        "school": school.id,
        "department": "Mechanical Engineering",
        "department_abbr": "ME",
        "degree": "PhD",
        "deadline": date.today() + timedelta(days=30),
        "tier": "reach",
        "fee": 80,
    })

    assert response.status_code == 302
    assert Program.objects.count() == 1
    assert Application.objects.count() == 1


@pytest.mark.django_db
def test_send_button_does_nothing_without_approval(client):
    program = make_program()
    contact = Contact.objects.create(program=program, professor="Dr. Test")

    client.post(reverse("contact_send", args=[contact.id]))
    contact.refresh_from_db()

    assert contact.status == "queued"


# ---------- Export ----------

@pytest.mark.django_db
def test_export_returns_an_xlsx_file(client):
    program = make_program()
    Contact.objects.create(program=program, professor="Dr. Test")

    response = client.get(reverse("export_xlsx"))

    assert response.status_code == 200
    assert "spreadsheetml" in response["Content-Type"]

    workbook = load_workbook(BytesIO(response.content))
    assert workbook.sheetnames == ["Programs", "Contacts", "Summary"]
    assert workbook["Programs"]["A2"].value == "Test University"
    assert workbook["Contacts"]["C2"].value == "Dr. Test"


@pytest.mark.django_db
def test_csv_export_lists_the_programs(client):
    make_program()

    response = client.get(reverse("export_programs_csv"))

    assert response.status_code == 200
    assert response["Content-Type"] == "text/csv"
    lines = response.content.decode().splitlines()
    assert lines[0].startswith("School,Department")
    assert "Test University" in lines[1]


# ---------- Search ----------

@pytest.mark.django_db
def test_search_finds_programs_and_professors(client):
    program = make_program()
    area = ResearchArea.objects.create(name="Power systems")
    contact = Contact.objects.create(program=program, professor="Ada Lovelace")
    contact.research_areas.add(area)

    # A program is found by its department.
    response = client.get(reverse("search"), {"q": "civil"})
    assert list(response.context["programs"]) == [program]

    # A professor is found by name and by research area.
    response = client.get(reverse("search"), {"q": "lovelace"})
    assert list(response.context["contacts"]) == [contact]
    response = client.get(reverse("search"), {"q": "power"})
    assert list(response.context["contacts"]) == [contact]

    # Text that matches nothing gives two empty lists.
    response = client.get(reverse("search"), {"q": "zzz"})
    assert list(response.context["programs"]) == []
    assert list(response.context["contacts"]) == []


# ---------- Sample data ----------

@pytest.mark.django_db
def test_sample_data_command_fills_the_database():
    call_command("load_sample_data")

    assert School.objects.count() == 20
    assert Program.objects.count() == 20
    assert Application.objects.count() == 20
    assert Contact.objects.count() == 46

    # Professors after the first one get the next rank in their program.
    mit = Program.objects.get(school__abbr="MIT")
    ranks = []
    for contact in mit.contact_set.order_by("rank"):
        ranks.append(contact.rank)
    assert ranks == [1, 2, 3]
