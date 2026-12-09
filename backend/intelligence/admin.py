from django.contrib import admin
from .models import Company, ContactInfo, JobOpening, KeyPerson, ResearchHistory


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "domain", "industry", "location", "research_status", "last_researched_at")
    search_fields = ("name", "domain", "website")


@admin.register(KeyPerson)
class KeyPersonAdmin(admin.ModelAdmin):
    list_display = ("company", "role_category", "name", "confidence_score", "is_published")
    list_filter = ("role_category", "is_published")


@admin.register(ContactInfo)
class ContactInfoAdmin(admin.ModelAdmin):
    list_display = ("company", "general_email", "hr_email", "sales_email")


@admin.register(JobOpening)
class JobOpeningAdmin(admin.ModelAdmin):
    list_display = ("company", "title", "category", "location")
    list_filter = ("category",)


@admin.register(ResearchHistory)
class ResearchHistoryAdmin(admin.ModelAdmin):
    list_display = ("query_name", "resolved_website", "status", "searched_at")
    list_filter = ("status",)
