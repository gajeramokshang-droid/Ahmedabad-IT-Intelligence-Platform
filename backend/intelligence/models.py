from django.db import models
from django.utils.text import slugify


class Company(models.Model):
    """Stores researched company intelligence and infrastructure metadata."""

    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    website = models.URLField(max_length=500)
    domain = models.CharField(max_length=255, db_index=True)
    logo_url = models.URLField(max_length=500, blank=True, default="")
    description = models.TextField(default="Not publicly available.")
    industry = models.CharField(max_length=255, default="Information Technology & Services")
    location = models.CharField(max_length=255, default="Ahmedabad, Gujarat, India")
    founded_year = models.CharField(max_length=64, default="Not publicly available.")
    domain_registration_year = models.CharField(max_length=64, default="Not publicly available.")

    linkedin_url = models.CharField(max_length=500, default="Not publicly available.")
    career_page_url = models.CharField(max_length=500, default="Not publicly available.")
    contact_page_url = models.CharField(max_length=500, default="Not publicly available.")

    server_header = models.CharField(max_length=255, default="Not publicly available.")
    hosting_info = models.CharField(max_length=255, default="Not publicly available.")
    ip_address = models.CharField(max_length=128, default="Not publicly available.")

    dns_info = models.JSONField(default=dict)
    ssl_info = models.JSONField(default=dict)
    detected_technologies = models.JSONField(default=list)
    technology_groups = models.JSONField(default=dict)
    competitors = models.JSONField(default=list)
    analytics = models.JSONField(default=dict)

    research_status = models.CharField(max_length=64, default="Completed")
    scrape_engine = models.CharField(max_length=128, default="Scrapy + BeautifulSoup")
    pages_crawled = models.PositiveIntegerField(default=0)
    last_researched_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-last_researched_at"]
        verbose_name_plural = "Companies"

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name) or slugify(self.domain) or "company"
            slug = base
            idx = 1
            while Company.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                idx += 1
                slug = f"{base}-{idx}"
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.domain})"


class KeyPerson(models.Model):
    """Stores publicly discovered leadership and hiring contacts for a company."""

    ROLE_CHOICES = [
        ("Founder", "Founder"),
        ("Co-Founder", "Co-Founder"),
        ("CEO", "CEO"),
        ("CTO", "CTO"),
        ("Director", "Director"),
        ("HR", "HR"),
        ("Recruiter", "Recruiter"),
        ("Talent Acquisition", "Talent Acquisition"),
    ]

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="key_people")
    role_category = models.CharField(max_length=64, choices=ROLE_CHOICES)
    name = models.CharField(max_length=255)
    designation = models.CharField(max_length=255)
    email = models.CharField(max_length=255, default="Not publicly available.")
    phone = models.CharField(max_length=128, default="Not publicly available.")
    linkedin_url = models.CharField(max_length=500, default="Not publicly available.")
    source_url = models.CharField(max_length=500, default="Not publicly available.")
    source_provider = models.CharField(max_length=64, default="Company Website")
    confidence_score = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=False)
    status_message = models.CharField(max_length=255, default="")

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.company.name} - {self.role_category}: {self.name}"


class ContactInfo(models.Model):
    """Stores categorized public emails, phone numbers, and office addresses."""

    company = models.OneToOneField(Company, on_delete=models.CASCADE, related_name="contact_info")
    general_email = models.CharField(max_length=255, default="Not publicly available.")
    hr_email = models.CharField(max_length=255, default="Not publicly available.")
    recruitment_email = models.CharField(max_length=255, default="Not publicly available.")
    support_email = models.CharField(max_length=255, default="Not publicly available.")
    sales_email = models.CharField(max_length=255, default="Not publicly available.")
    phone_numbers = models.JSONField(default=list)
    office_address = models.TextField(default="Not publicly available.")

    def __str__(self):
        return f"Contacts for {self.company.name}"


class JobOpening(models.Model):
    """Stores public career openings discovered from a company's career portal."""

    CATEGORY_CHOICES = [
        ("Open Position", "Open Position"),
        ("Internship", "Internship"),
        ("Remote", "Remote"),
        ("Fresher", "Fresher"),
    ]

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="jobs")
    title = models.CharField(max_length=255)
    category = models.CharField(max_length=64, choices=CATEGORY_CHOICES, default="Open Position")
    location = models.CharField(max_length=255, default="Ahmedabad, Gujarat")
    experience = models.CharField(max_length=128, default="Not specified")
    apply_url = models.CharField(max_length=500, default="Not publicly available.")
    source_url = models.CharField(max_length=500, default="Not publicly available.")

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.company.name} - {self.title} ({self.category})"


class ResearchHistory(models.Model):
    """Maintains an audit trail of user company research queries for instant reopening."""

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="history_entries", null=True, blank=True
    )
    query_name = models.CharField(max_length=255)
    query_website = models.CharField(max_length=500, blank=True, default="")
    resolved_website = models.CharField(max_length=500, blank=True, default="")
    status = models.CharField(max_length=64, default="Completed")
    error_message = models.TextField(blank=True, default="")
    searched_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-searched_at"]
        verbose_name_plural = "Research Histories"

    def __str__(self):
        return f"{self.query_name} @ {self.searched_at:%Y-%m-%d %H:%M}"
