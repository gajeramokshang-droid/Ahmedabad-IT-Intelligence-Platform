from django.urls import path
from . import views

urlpatterns = [
    path("health", views.health_view),
    path("health/", views.health_view),
    path("directory", views.directory_view),
    path("directory/", views.directory_view),
    path("company", views.company_view),
    path("company/", views.company_view),
    path("technology", views.technology_view),
    path("technology/", views.technology_view),
    path("contacts", views.contacts_view),
    path("contacts/", views.contacts_view),
    path("people", views.people_view),
    path("people/", views.people_view),
    path("jobs", views.jobs_view),
    path("jobs/", views.jobs_view),
    path("competitors", views.competitors_view),
    path("competitors/", views.competitors_view),
    path("history", views.history_view),
    path("history/", views.history_view),
    path("export/csv", views.export_csv_view),
    path("export/csv/", views.export_csv_view),
    path("export/excel", views.export_excel_view),
    path("export/excel/", views.export_excel_view),
    path("export/pdf", views.export_pdf_view),
    path("export/pdf/", views.export_pdf_view),
]
