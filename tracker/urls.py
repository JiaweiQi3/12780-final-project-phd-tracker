from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("programs/", views.program_list, name="program_list"),
    path("programs/add/", views.program_add, name="program_add"),
    path("programs/<int:program_id>/edit/", views.program_edit, name="program_edit"),
    path("applications/<int:application_id>/edit/", views.application_edit, name="application_edit"),
    path("contacts/", views.contact_list, name="contact_list"),
    path("contacts/add/", views.contact_add, name="contact_add"),
    path("contacts/<int:contact_id>/edit/", views.contact_edit, name="contact_edit"),
    path("contacts/<int:contact_id>/approve/", views.contact_approve, name="contact_approve"),
    path("contacts/<int:contact_id>/send/", views.contact_send, name="contact_send"),
    path("search/", views.search, name="search"),
    path("export/", views.export_xlsx, name="export_xlsx"),
    path("export/programs.csv", views.export_programs_csv, name="export_programs_csv"),
    path("export/professors.csv", views.export_contacts_csv, name="export_contacts_csv"),
]
