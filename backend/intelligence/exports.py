"""Export generators for CSV, Excel (.xlsx), and PDF company intelligence reports."""
import csv
import io
import pymupdf
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from django.http import HttpResponse
from .models import Company


def _get_person_by_role(company: Company, role: str):
    person = company.key_people.filter(role_category=role).first()
    if not person:
        return {
            "name": f"This company has not publicly published {role} information.",
            "designation": "Company has not publicly published this information.",
            "email": "Not publicly available.",
            "phone": "Not publicly available.",
            "linkedin_url": "Not publicly available.",
            "source_url": "Not publicly available.",
            "source_provider": "Not Available",
            "confidence_score": 0,
        }
    return {
        "name": person.name,
        "designation": person.designation,
        "email": person.email,
        "phone": person.phone,
        "linkedin_url": person.linkedin_url,
        "source_url": person.source_url,
        "source_provider": person.source_provider,
        "confidence_score": person.confidence_score,
    }


def generate_csv_response(company: Company) -> HttpResponse:
    """Export full company intelligence into a structured CSV download."""
    output = io.StringIO()
    writer = csv.writer(output)

    contact = getattr(company, "contact_info", None)
    founder = _get_person_by_role(company, "Founder")
    ceo = _get_person_by_role(company, "CEO")
    hr = _get_person_by_role(company, "HR")
    jobs = list(company.jobs.all())

    writer.writerow(["Section", "Field", "Value"])

    # Company Information
    company_rows = [
        ("Company Information", "Company Name", company.name),
        ("Company Information", "Website", company.website),
        ("Company Information", "Description", company.description),
        ("Company Information", "Industry", company.industry),
        ("Company Information", "Location", company.location),
        ("Company Information", "Founded Year", company.founded_year),
        ("Company Information", "LinkedIn URL", company.linkedin_url),
        ("Company Information", "Career Page URL", company.career_page_url),
        ("Company Information", "Contact Page URL", company.contact_page_url),
    ]
    writer.writerows(company_rows)

    # Founder Details
    writer.writerows([
        ("Founder Details", "Name", founder["name"]),
        ("Founder Details", "Designation", founder["designation"]),
        ("Founder Details", "Email", founder["email"]),
        ("Founder Details", "Phone", founder["phone"]),
        ("Founder Details", "LinkedIn URL", founder["linkedin_url"]),
        ("Founder Details", "Source URL", founder["source_url"]),
        ("Founder Details", "Source Provider", founder["source_provider"]),
        ("Founder Details", "Confidence Score", f"{founder['confidence_score']}%"),
    ])

    # CEO Details
    writer.writerows([
        ("CEO Details", "Name", ceo["name"]),
        ("CEO Details", "Designation", ceo["designation"]),
        ("CEO Details", "Email", ceo["email"]),
        ("CEO Details", "Phone", ceo["phone"]),
        ("CEO Details", "LinkedIn URL", ceo["linkedin_url"]),
        ("CEO Details", "Source URL", ceo["source_url"]),
        ("CEO Details", "Source Provider", ceo["source_provider"]),
        ("CEO Details", "Confidence Score", f"{ceo['confidence_score']}%"),
    ])

    # HR Details
    writer.writerows([
        ("HR Details", "Name", hr["name"]),
        ("HR Details", "Designation", hr["designation"]),
        ("HR Details", "Email", hr["email"]),
        ("HR Details", "Phone", hr["phone"]),
        ("HR Details", "LinkedIn URL", hr["linkedin_url"]),
        ("HR Details", "Source URL", hr["source_url"]),
        ("HR Details", "Source Provider", hr["source_provider"]),
        ("HR Details", "Confidence Score", f"{hr['confidence_score']}%"),
    ])

    # Remaining Key People
    for p in company.key_people.exclude(role_category__in=["Founder", "CEO", "HR"]):
        writer.writerow(["Key People", f"{p.role_category} Name", p.name])
        writer.writerow(["Key People", f"{p.role_category} Email", p.email])
        writer.writerow(["Key People", f"{p.role_category} LinkedIn", p.linkedin_url])

    # Technology Stack
    writer.writerow(["Technology Stack", "Detected Technologies", ", ".join(company.detected_technologies or []) or "Not publicly available."])
    for group_name, techs in (company.technology_groups or {}).items():
        writer.writerow(["Technology Stack", group_name, ", ".join(techs) if techs else "None detected"])

    # Domain Data
    writer.writerows([
        ("Domain Data", "Domain", company.domain),
        ("Domain Data", "Domain Registration Year", company.domain_registration_year),
        ("Domain Data", "IP Address", company.ip_address),
        ("Domain Data", "Server Header", company.server_header),
        ("Domain Data", "Hosting Information", company.hosting_info),
        ("Domain Data", "DNS A Records", ", ".join((company.dns_info or {}).get("A", [])) or "Not publicly available."),
        ("Domain Data", "DNS MX Records", ", ".join((company.dns_info or {}).get("MX", [])) or "Not publicly available."),
        ("Domain Data", "DNS NS Records", ", ".join((company.dns_info or {}).get("NS", [])) or "Not publicly available."),
        ("Domain Data", "SSL Issuer", (company.ssl_info or {}).get("issuer", "Not publicly available.")),
        ("Domain Data", "SSL Valid Until", (company.ssl_info or {}).get("valid_until", "Not publicly available.")),
    ])

    # Contact Information
    if contact:
        writer.writerows([
            ("Contact Information", "General Email", contact.general_email),
            ("Contact Information", "HR Email", contact.hr_email),
            ("Contact Information", "Recruitment Email", contact.recruitment_email),
            ("Contact Information", "Support Email", contact.support_email),
            ("Contact Information", "Sales Email", contact.sales_email),
            ("Contact Information", "Phone Numbers", ", ".join(contact.phone_numbers or [])),
            ("Contact Information", "Office Address", contact.office_address),
        ])

    # Job Data
    if jobs:
        for idx, job in enumerate(jobs, start=1):
            writer.writerow(["Job Data", f"Job {idx} ({job.category})", f"{job.title} | {job.location} | {job.apply_url}"])
    else:
        writer.writerow(["Job Data", "Openings", "No public job openings found."])

    response = HttpResponse(output.getvalue(), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{company.slug}-intelligence-report.csv"'
    return response


def generate_excel_response(company: Company) -> HttpResponse:
    """Generate a styled multi-sheet Excel (.xlsx) report using openpyxl."""
    wb = openpyxl.Workbook()
    header_fill = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    bold_font = Font(bold=True, size=10)

    def style_sheet(ws, headers, rows):
        ws.append(headers)
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="left", vertical="center")
        for row in rows:
            ws.append(row)
        for col in ws.columns:
            max_len = max((len(str(c.value or "")) for c in col), default=12)
            ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 4, 16), 55)

    # Sheet 1: Company Overview & Domain
    ws_overview = wb.active
    ws_overview.title = "Company & Domain"
    contact = getattr(company, "contact_info", None)
    overview_rows = [
        ["Company Name", company.name],
        ["Website", company.website],
        ["Description", company.description],
        ["Industry", company.industry],
        ["Location", company.location],
        ["Founded Year", company.founded_year],
        ["Domain Registration Year", company.domain_registration_year],
        ["LinkedIn URL", company.linkedin_url],
        ["Career Page URL", company.career_page_url],
        ["Contact Page URL", company.contact_page_url],
        ["IP Address", company.ip_address],
        ["Server Header", company.server_header],
        ["Hosting Information", company.hosting_info],
        ["SSL Issuer", (company.ssl_info or {}).get("issuer", "Not publicly available.")],
        ["SSL Valid Until", (company.ssl_info or {}).get("valid_until", "Not publicly available.")],
        ["DNS A Records", ", ".join((company.dns_info or {}).get("A", []))],
        ["DNS MX Records", ", ".join((company.dns_info or {}).get("MX", []))],
        ["DNS NS Records", ", ".join((company.dns_info or {}).get("NS", []))],
    ]
    style_sheet(ws_overview, ["Field", "Value"], overview_rows)
    for r in range(2, ws_overview.max_row + 1):
        ws_overview.cell(row=r, column=1).font = bold_font

    # Sheet 2: Key People (Founder, Co-Founder, CEO, CTO, Director, HR, Recruiter, Talent Acquisition)
    ws_people = wb.create_sheet("Key People")
    people_rows = [
        [
            p.role_category,
            p.name,
            p.designation,
            p.email,
            p.phone,
            p.linkedin_url,
            p.source_url,
            p.source_provider,
            f"{p.confidence_score}%",
        ]
        for p in company.key_people.all()
    ]
    style_sheet(
        ws_people,
        ["Role", "Name", "Designation", "Email", "Phone", "LinkedIn URL", "Source URL", "Source Provider", "Confidence"],
        people_rows,
    )

    # Sheet 3: Contact Intelligence
    ws_contacts = wb.create_sheet("Contacts")
    contact_rows = [
        ["General Email", contact.general_email if contact else "Not publicly available."],
        ["HR Email", contact.hr_email if contact else "Not publicly available."],
        ["Recruitment Email", contact.recruitment_email if contact else "Not publicly available."],
        ["Support Email", contact.support_email if contact else "Not publicly available."],
        ["Sales Email", contact.sales_email if contact else "Not publicly available."],
        ["Phone Numbers", ", ".join(contact.phone_numbers) if contact and contact.phone_numbers else "Not publicly available."],
        ["Office Address", contact.office_address if contact else "Not publicly available."],
    ]
    style_sheet(ws_contacts, ["Contact Channel", "Value"], contact_rows)

    # Sheet 4: Technology Stack
    ws_tech = wb.create_sheet("Technology Stack")
    tech_rows = []
    for category, items in (company.technology_groups or {}).items():
        if items:
            for item in items:
                tech_rows.append([category, item])
    if not tech_rows:
        tech_rows.append(["General", "Not publicly available."])
    style_sheet(ws_tech, ["Category", "Technology"], tech_rows)

    # Sheet 5: Job Openings
    ws_jobs = wb.create_sheet("Jobs")
    job_rows = [
        [j.title, j.category, j.location, j.experience, j.apply_url, j.source_url]
        for j in company.jobs.all()
    ] or [["No public job openings found.", "-", "-", "-", "-", "-"]]
    style_sheet(ws_jobs, ["Job Title", "Category", "Location", "Experience", "Apply Link", "Source URL"], job_rows)

    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)

    response = HttpResponse(
        stream.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{company.slug}-intelligence-report.xlsx"'
    return response


def generate_pdf_response(company: Company) -> HttpResponse:
    """Generate a clean enterprise PDF intelligence dossier using PyMuPDF."""
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)  # A4
    y = 48
    margin_x = 42
    max_width = 511

    def check_page(extra=24):
        nonlocal page, y
        if y + extra > 790:
            page = doc.new_page(width=595, height=842)
            y = 48

    def draw_heading(text, size=14, color=(0.145, 0.388, 0.922)):
        nonlocal y
        check_page(32)
        page.insert_text((margin_x, y), text, fontsize=size, fontname="helv", color=color)
        y += size + 8

    def draw_kv(label, value):
        nonlocal y
        text = f"{label}: {value}"
        lines = []
        words = text.split()
        cur = ""
        for w in words:
            test = f"{cur} {w}".strip()
            if len(test) > 85:
                lines.append(cur)
                cur = w
            else:
                cur = test
        if cur:
            lines.append(cur)
        for line in lines:
            check_page(15)
            page.insert_text((margin_x, y), line, fontsize=9.5, fontname="helv", color=(0.06, 0.09, 0.16))
            y += 14

    draw_heading("AHMEDABAD IT INTELLIGENCE PLATFORM", size=10, color=(0.39, 0.45, 0.55))
    draw_heading(f"{company.name} — Business Intelligence Dossier", size=18, color=(0.06, 0.09, 0.16))
    y += 4

    draw_heading("Company Overview")
    for k, v in [
        ("Website", company.website),
        ("Industry", company.industry),
        ("Location", company.location),
        ("Founded Year", company.founded_year),
        ("Domain Registration Year", company.domain_registration_year),
        ("Description", company.description),
        ("LinkedIn", company.linkedin_url),
        ("Careers", company.career_page_url),
        ("Contact Page", company.contact_page_url),
    ]:
        draw_kv(k, v)
    y += 8

    draw_heading("Infrastructure & Domain Intelligence")
    for k, v in [
        ("IP Address", company.ip_address),
        ("Server Header", company.server_header),
        ("Hosting", company.hosting_info),
        ("SSL Issuer", (company.ssl_info or {}).get("issuer", "Not publicly available.")),
        ("SSL Valid Until", (company.ssl_info or {}).get("valid_until", "Not publicly available.")),
        ("Detected Technologies", ", ".join(company.detected_technologies or []) or "Not publicly available."),
    ]:
        draw_kv(k, v)
    y += 8

    draw_heading("Key People")
    for p in company.key_people.all():
        draw_kv(f"{p.role_category}", f"{p.name} | {p.designation} | Email: {p.email} | Source: {p.source_provider} | Confidence: {p.confidence_score}%")
    y += 8

    contact = getattr(company, "contact_info", None)
    if contact:
        draw_heading("Contact Intelligence")
        for k, v in [
            ("General Email", contact.general_email),
            ("HR Email", contact.hr_email),
            ("Recruitment Email", contact.recruitment_email),
            ("Support Email", contact.support_email),
            ("Sales Email", contact.sales_email),
            ("Phones", ", ".join(contact.phone_numbers or [])),
            ("Office Address", contact.office_address),
        ]:
            draw_kv(k, v)
        y += 8

    draw_heading("Public Job Openings")
    jobs = list(company.jobs.all())
    if jobs:
        for j in jobs[:15]:
            draw_kv(j.category, f"{j.title} ({j.location}) - {j.apply_url}")
    else:
        draw_kv("Status", "No public job openings found.")

    pdf_bytes = doc.tobytes()
    doc.close()

    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{company.slug}-intelligence-report.pdf"'
    return response
