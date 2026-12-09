from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .exports import generate_csv_response, generate_excel_response, generate_pdf_response
from .models import Company, ResearchHistory
from .scrapers.ahmedabad_directory import AHMEDABAD_COMPANIES
from .scrapers.orchestrator import research_company
from .serializers import (
    CompanyReportSerializer,
    ContactInfoSerializer,
    JobOpeningSerializer,
    KeyPersonSerializer,
    ResearchHistorySerializer,
)


def _resolve_company_from_request(request) -> Company | None:
    cid = request.query_params.get("company_id") or request.query_params.get("id")
    slug = request.query_params.get("slug")
    domain = request.query_params.get("domain")
    name = request.query_params.get("name")

    qs = Company.objects.prefetch_related("key_people", "jobs").select_related("contact_info")
    if cid:
        return qs.filter(pk=cid).first()
    if slug:
        return qs.filter(slug=slug).first()
    if domain:
        return qs.filter(domain__icontains=domain.strip().lower()).first()
    if name:
        return qs.filter(Q(name__icontains=name.strip()) | Q(domain__icontains=name.strip())).first()
    return qs.first()


@api_view(["GET"])
def health_view(request):
    return Response({"status": "ok", "service": "Ahmedabad IT Intelligence Platform"})


@api_view(["GET"])
def directory_view(request):
    """Return quick-pick Ahmedabad IT companies for the landing page."""
    return Response({"companies": AHMEDABAD_COMPANIES})


@api_view(["GET", "POST"])
def company_view(request):
    """
    GET /api/company: Fetch a researched company report (by id, slug, domain, or name) or list recent companies.
    POST /api/company: Run live scraping & intelligence collection for {company_name, website}.
    """
    if request.method == "POST":
        company_name = (request.data.get("company_name") or "").strip()
        website = (request.data.get("website") or "").strip()
        if not company_name and not website:
            return Response(
                {"error": "Please enter a company name or website URL."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            company = research_company(company_name or website, website)
            serializer = CompanyReportSerializer(company)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            ResearchHistory.objects.create(
                query_name=company_name or website,
                query_website=website,
                resolved_website=website,
                status="Failed",
                error_message=str(exc)[:400],
            )
            return Response(
                {"error": f"Failed to research company: {exc}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    # GET
    if any(k in request.query_params for k in ("id", "company_id", "slug", "domain", "name")):
        company = _resolve_company_from_request(request)
        if not company:
            return Response({"error": "Company report not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(CompanyReportSerializer(company).data)

    companies = Company.objects.prefetch_related("key_people", "jobs").select_related("contact_info")[:25]
    return Response(CompanyReportSerializer(companies, many=True).data)


@api_view(["GET"])
def technology_view(request):
    company = _resolve_company_from_request(request)
    if not company:
        return Response({"error": "Company not found."}, status=status.HTTP_404_NOT_FOUND)
    return Response({
        "company_id": company.id,
        "company_name": company.name,
        "website": company.website,
        "detected_technologies": company.detected_technologies,
        "technology_groups": company.technology_groups,
        "server_header": company.server_header,
        "hosting_info": company.hosting_info,
        "ip_address": company.ip_address,
        "dns_info": company.dns_info,
        "ssl_info": company.ssl_info,
    })


@api_view(["GET"])
def contacts_view(request):
    company = _resolve_company_from_request(request)
    if not company:
        return Response({"error": "Company not found."}, status=status.HTTP_404_NOT_FOUND)
    contact = getattr(company, "contact_info", None)
    data = ContactInfoSerializer(contact).data if contact else {
        "general_email": "Not publicly available.",
        "hr_email": "Not publicly available.",
        "recruitment_email": "Not publicly available.",
        "support_email": "Not publicly available.",
        "sales_email": "Not publicly available.",
        "phone_numbers": ["Not publicly available."],
        "office_address": "Not publicly available.",
    }
    return Response({"company_id": company.id, "company_name": company.name, **data})


@api_view(["GET"])
def people_view(request):
    company = _resolve_company_from_request(request)
    if not company:
        return Response({"error": "Company not found."}, status=status.HTTP_404_NOT_FOUND)
    return Response({
        "company_id": company.id,
        "company_name": company.name,
        "key_people": KeyPersonSerializer(company.key_people.all(), many=True).data,
    })


@api_view(["GET"])
def jobs_view(request):
    company = _resolve_company_from_request(request)
    if not company:
        return Response({"error": "Company not found."}, status=status.HTTP_404_NOT_FOUND)
    jobs = JobOpeningSerializer(company.jobs.all(), many=True).data
    return Response({
        "company_id": company.id,
        "company_name": company.name,
        "career_page_url": company.career_page_url,
        "jobs": jobs,
        "message": "" if jobs else "No public job openings found.",
    })


@api_view(["GET"])
def competitors_view(request):
    company = _resolve_company_from_request(request)
    if not company:
        return Response({"error": "Company not found."}, status=status.HTTP_404_NOT_FOUND)
    return Response({
        "company_id": company.id,
        "company_name": company.name,
        "competitors": company.competitors,
    })


@api_view(["GET", "DELETE"])
def history_view(request):
    if request.method == "DELETE":
        entry_id = request.query_params.get("id")
        if entry_id:
            ResearchHistory.objects.filter(pk=entry_id).delete()
            return Response({"deleted": True})
        return Response({"error": "Provide ?id= to delete."}, status=status.HTTP_400_BAD_REQUEST)

    entries = ResearchHistory.objects.select_related("company").all()[:50]
    return Response(ResearchHistorySerializer(entries, many=True).data)


@api_view(["GET"])
def export_csv_view(request):
    company = _resolve_company_from_request(request)
    if not company:
        return Response({"error": "Company not found."}, status=status.HTTP_404_NOT_FOUND)
    return generate_csv_response(company)


@api_view(["GET"])
def export_excel_view(request):
    company = _resolve_company_from_request(request)
    if not company:
        return Response({"error": "Company not found."}, status=status.HTTP_404_NOT_FOUND)
    return generate_excel_response(company)


@api_view(["GET"])
def export_pdf_view(request):
    company = _resolve_company_from_request(request)
    if not company:
        return Response({"error": "Company not found."}, status=status.HTTP_404_NOT_FOUND)
    return generate_pdf_response(company)
