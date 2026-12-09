# Ahmedabad IT Intelligence Platform

Enterprise SaaS business intelligence platform for researching Ahmedabad IT companies using **Python, Django, Django REST Framework, PostgreSQL, Scrapy, BeautifulSoup, Playwright**, and **React + Vite**.

## Features

- **Landing Page**: Search by company name + optional website URL with quick-pick Ahmedabad IT firms.
- **Light & Dark Themes**: Sun/Moon toggle in the top-right navigation bar, persisted in `localStorage` with smooth transitions.
- **Multi-Tab SaaS Dashboard**:
  - **Overview**: Company profile, key links, infrastructure summary, and real-time Analytics charts (`Technology Adoption`, `Hiring Activity`, `People Discovery Score`, `Research Confidence Score`).
  - **People ("Key People")**: Dedicated cards for `Founder`, `Co-Founder`, `CEO`, `CTO`, `Director`, `HR`, `Recruiter`, and `Talent Acquisition` with confidence scores and source URLs.
  - **Contacts**: Categorized `General`, `HR`, `Recruitment`, `Support`, and `Sales` emails, phone numbers, and office address.
  - **Jobs**: Public job openings categorized into `Open Positions`, `Internships`, `Remote Jobs`, and `Fresher Jobs`.
  - **Technology**: Grouped badges with logos (`Frontend`, `Backend`, `Database`, `Web Server`, `Cloud`, `CMS`).
  - **Domain Intelligence**: IP address, Server Header, Hosting provider, Domain Registration Year, DNS records (`A`, `AAAA`, `MX`, `NS`, `TXT`, `CNAME`), and SSL certificate details.
  - **Competitors**: Similarity & Tech Match scores + Technology Comparison matrix.
  - **History**: Searchable audit history with one-click report reopening.
- **Exports**: Always-visible `Download CSV`, `Download Excel (.xlsx)`, and `Export PDF`.

## API Endpoints

- `GET/POST /api/company`
- `GET /api/technology`
- `GET /api/contacts`
- `GET /api/people`
- `GET /api/jobs`
- `GET /api/competitors`
- `GET/DELETE /api/history`
- `GET /api/export/csv`
- `GET /api/export/excel`
- `GET /api/export/pdf`

## Quick Start

### 1. Backend (Django + PostgreSQL)

```powershell
cd backend
python manage.py makemigrations
python manage.py migrate
python manage.py runserver 8000
```

### 2. Frontend (React + Vite)

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.
