from datetime import date, timedelta
from io import BytesIO

import pytest
from django.core.exceptions import ValidationError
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


@pytest.mark.django_db
def test_approve_and_send_do_not_overwrite_dates():
    program = make_program()
    sent_day = date.today() - timedelta(days=3)
    contact = Contact.objects.create(
        program=program, professor="Dr. Test", status="replied_yes",
        approved_on=sent_day, sent_on=sent_day, reply_due=sent_day + timedelta(days=14),
    )

    with pytest.raises(ValueError):
        contact.approve()
    with pytest.raises(ValueError):
        contact.send()

    contact.refresh_from_db()
    assert contact.status == "replied_yes"
    assert contact.approved_on == sent_day
    assert contact.sent_on == sent_day


@pytest.mark.django_db
def test_status_must_match_the_approval_and_send_dates():
    program = make_program()
    contact = Contact(program=program, professor="Dr. Test", status="replied_yes")
    with pytest.raises(ValidationError):
        contact.full_clean()

    contact.status = "sent"
    contact.approved_on = date.today()
    with pytest.raises(ValidationError):
        contact.full_clean()

    contact.sent_on = date.today()
    contact.full_clean()
    assert contact.reply_due == date.today() + timedelta(days=14)


@pytest.mark.django_db
def test_reply_date_cannot_be_before_send_date():
    sent_day = date.today() - timedelta(days=5)
    contact = Contact(
        program=make_program(), professor="Dr. Test", status="replied_yes",
        approved_on=sent_day, sent_on=sent_day, replied_on=sent_day - timedelta(days=1),
    )

    with pytest.raises(ValidationError):
        contact.full_clean()


@pytest.mark.django_db
def test_timed_out_only_after_the_reply_window():
    sent_day = date.today() - timedelta(days=3)
    contact = Contact(
        program=make_program(), professor="Dr. Test", status="timed_out",
        approved_on=sent_day, sent_on=sent_day,
    )
    with pytest.raises(ValidationError):
        contact.full_clean()

    contact.approved_on = date.today() - timedelta(days=15)
    contact.sent_on = date.today() - timedelta(days=15)
    contact.full_clean()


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


@pytest.mark.django_db
def test_contact_form_cannot_skip_to_a_reply():
    program = make_program()
    form = ContactForm(data={
        "program": program.id,
        "professor": "Dr. New",
        "rank": 1,
        "status": "replied_yes",
    })
    assert form.is_valid() is False

    contact = Contact.objects.create(program=program, professor="Dr. Old", rank=2)
    form = ContactForm(instance=contact, data={
        "program": program.id,
        "professor": "Dr. Old",
        "rank": 2,
        "status": "replied_yes",
    })
    assert form.is_valid() is False


@pytest.mark.django_db
def test_drafted_on_the_add_form_counts_as_approved_today():
    program = make_program()
    form = ContactForm(data={
        "program": program.id,
        "professor": "Dr. New",
        "rank": 1,
        "status": "drafted",
    })

    assert form.is_valid() is True
    contact = form.save()
    assert contact.approved_on == date.today()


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


@pytest.mark.django_db
def test_approve_button_does_not_undo_a_sent_email(client):
    program = make_program()
    contact = Contact.objects.create(program=program, professor="Dr. Test")
    contact.approve()
    contact.send()

    client.post(reverse("contact_approve", args=[contact.id]))
    contact.refresh_from_db()

    assert contact.status == "sent"


@pytest.mark.django_db
def test_pages_work_for_a_program_without_application(client):
    Program.objects.create(
        school=make_school(), department="Physics", department_abbr="PHYS", degree="PhD",
        deadline=date.today() + timedelta(days=5),
    )

    response = client.get(reverse("program_list"))
    assert response.status_code == 200
    # Opening a page does not change the database.
    assert Application.objects.count() == 0

    response = client.get(reverse("dashboard"))
    assert "No application record" in response.content.decode()


# ---------- Admin ----------

def admin_program_data(school, application_status):
    """The fields that the admin's Add program page sends."""
    return {
        "school": school.id,
        "department": "Physics",
        "department_abbr": "PHYS",
        "degree": "PhD",
        "deadline": date.today() + timedelta(days=30),
        "tier": "match",
        "fee": 50,
        "application-TOTAL_FORMS": 1,
        "application-INITIAL_FORMS": 0,
        "application-MIN_NUM_FORMS": 0,
        "application-MAX_NUM_FORMS": 1,
        "application-0-status": application_status,
        "contact_set-TOTAL_FORMS": 0,
        "contact_set-INITIAL_FORMS": 0,
        "contact_set-MIN_NUM_FORMS": 0,
        "contact_set-MAX_NUM_FORMS": 1000,
    }


@pytest.mark.django_db
def test_admin_program_always_gets_one_application(admin_client):
    school = make_school()

    # The application part of the page is left as it is.
    response = admin_client.post("/admin/tracker/program/add/", admin_program_data(school, "researching"))
    assert response.status_code == 302
    assert Application.objects.count() == 1

    # The application part is filled in: still only one application.
    response = admin_client.post("/admin/tracker/program/add/", admin_program_data(school, "applying"))
    assert response.status_code == 302
    assert Application.objects.count() == 2
    assert Application.objects.filter(status="applying").count() == 1


@pytest.mark.django_db
def test_admin_cannot_add_a_sent_email_without_dates(admin_client):
    program = make_program()

    response = admin_client.post("/admin/tracker/contact/add/", {
        "program": program.id,
        "professor": "Dr. Test",
        "rank": 1,
        "status": "sent",
    })

    # The page is shown again with an error, and nothing is saved.
    assert response.status_code == 200
    assert Contact.objects.count() == 0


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


@pytest.mark.django_db
def test_search_by_school_short_name_finds_only_that_school(client):
    # A professor at another school who works on "Unit commitment".
    other_program = make_program()
    area = ResearchArea.objects.create(name="Unit commitment")
    other = Contact.objects.create(program=other_program, professor="Dr. Other")
    other.research_areas.add(area)

    mit = School.objects.create(
        name="Massachusetts Institute of Technology", abbr="MIT",
        city="Cambridge", state="MA", lat=42.36, lon=-71.09,
    )
    mit_program = Program.objects.create(
        school=mit, department="Electrical Engineering", department_abbr="EECS",
        degree="PhD", deadline=date.today() + timedelta(days=20),
    )
    mit_professor = Contact.objects.create(program=mit_program, professor="Dr. Lee")

    response = client.get(reverse("search"), {"q": "mit"})

    assert list(response.context["programs"]) == [mit_program]
    assert list(response.context["contacts"]) == [mit_professor]


@pytest.mark.django_db
def test_search_finds_professors_by_school_and_department(client):
    program = make_program()
    contact = Contact.objects.create(program=program, professor="Dr. Test")

    response = client.get(reverse("search"), {"q": "test university"})
    assert list(response.context["contacts"]) == [contact]

    response = client.get(reverse("search"), {"q": "civil"})
    assert list(response.context["contacts"]) == [contact]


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

    # Every sample professor follows the outreach rule.
    for contact in Contact.objects.all():
        contact.full_clean()
