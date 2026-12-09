from rest_framework import serializers
from .models import Company, ContactInfo, JobOpening, KeyPerson, ResearchHistory


class KeyPersonSerializer(serializers.ModelSerializer):
    class Meta:
        model = KeyPerson
        fields = [
            "id",
            "role_category",
            "name",
            "designation",
            "email",
            "phone",
            "linkedin_url",
            "source_url",
            "source_provider",
            "confidence_score",
            "is_published",
            "status_message",
        ]


class ContactInfoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactInfo
        fields = [
            "general_email",
            "hr_email",
            "recruitment_email",
            "support_email",
            "sales_email",
            "phone_numbers",
            "office_address",
        ]


class JobOpeningSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobOpening
        fields = [
            "id",
            "title",
            "category",
            "location",
            "experience",
            "apply_url",
            "source_url",
        ]


class CompanyReportSerializer(serializers.ModelSerializer):
    key_people = KeyPersonSerializer(many=True, read_only=True)
    contact_info = ContactInfoSerializer(read_only=True)
    jobs = JobOpeningSerializer(many=True, read_only=True)

    class Meta:
        model = Company
        fields = [
            "id",
            "name",
            "slug",
            "website",
            "domain",
            "logo_url",
            "description",
            "industry",
            "location",
            "founded_year",
            "domain_registration_year",
            "linkedin_url",
            "career_page_url",
            "contact_page_url",
            "server_header",
            "hosting_info",
            "ip_address",
            "dns_info",
            "ssl_info",
            "detected_technologies",
            "technology_groups",
            "competitors",
            "analytics",
            "research_status",
            "scrape_engine",
            "pages_crawled",
            "last_researched_at",
            "created_at",
            "key_people",
            "contact_info",
            "jobs",
        ]


class ResearchHistorySerializer(serializers.ModelSerializer):
    company_id = serializers.IntegerField(source="company.id", read_only=True)
    company_slug = serializers.CharField(source="company.slug", read_only=True)
    company_name = serializers.SerializerMethodField()
    logo_url = serializers.CharField(source="company.logo_url", read_only=True, default="")
    industry = serializers.CharField(source="company.industry", read_only=True, default="")
    technologies_count = serializers.SerializerMethodField()

    class Meta:
        model = ResearchHistory
        fields = [
            "id",
            "company_id",
            "company_slug",
            "company_name",
            "query_name",
            "query_website",
            "resolved_website",
            "logo_url",
            "industry",
            "technologies_count",
            "status",
            "error_message",
            "searched_at",
        ]

    def get_company_name(self, obj):
        return obj.company.name if obj.company else obj.query_name

    def get_technologies_count(self, obj):
        if obj.company and obj.company.detected_technologies:
            return len(obj.company.detected_technologies)
        return 0
