<div align="center">

<img src="assets/readme-hero.svg" alt="Ahmedabad IT Intelligence Platform — discover the companies, people, and technology shaping Ahmedabad." width="100%">

<br />

### A clearer view of Ahmedabad's technology ecosystem.

Research a company. Explore its people, hiring, technology, and digital footprint.
<br />
Bring the signals together in one beautifully organized workspace.

<br />

[![Django](https://img.shields.io/badge/Django-5.2%2B-092E20?style=for-the-badge&logo=django&logoColor=white)](https://www.djangoproject.com/)
[![React](https://img.shields.io/badge/React-19-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-6-646CFF?style=for-the-badge&logo=vite&logoColor=white)](https://vite.dev/)
[![Python](https://img.shields.io/badge/Python-Django%20REST-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)

<br />

[Explore the features](#-inside-the-platform) · [Get started](#-get-started) · [API reference](#-api-at-a-glance) · [Contribute](#-contributing)

<br />

[![GitHub stars](https://img.shields.io/github/stars/gajeramokshang-droid/Ahmedabad-IT-Intelligence-Platform?style=social)](https://github.com/gajeramokshang-droid/Ahmedabad-IT-Intelligence-Platform/stargazers)
[![GitHub forks](https://img.shields.io/github/forks/gajeramokshang-droid/Ahmedabad-IT-Intelligence-Platform?style=social)](https://github.com/gajeramokshang-droid/Ahmedabad-IT-Intelligence-Platform/network/members)

</div>

<br />

> **The idea:** make company research feel less like hunting across tabs and more like seeing the whole picture.

## 👀 Take a look inside

<div align="center">

<img src="assets/product-preview.svg" alt="Illustrated preview of the Ahmedabad IT Intelligence Platform research screen" width="100%">

<sub>An illustrated preview based on the platform's company research experience.</sub>

</div>

<br />

## ✨ Inside the platform

<table>
<tr>
<td width="50%" valign="top">

### 🏢 Company discovery
Search by company name, add a website for context, and explore profiles and key links.

### 👥 People & contacts
Find leadership, HR, recruiting, and talent-acquisition signals alongside categorized contact details and source links.

### 💼 Hiring signals
Explore public openings, internships, remote roles, and fresher opportunities.

</td>
<td width="50%" valign="top">

### 🧩 Technology landscape
See detected frontend, backend, database, web server, cloud, and CMS technologies.

### 🌐 Domain intelligence
Review IP, hosting, DNS, domain registration, server headers, and SSL details.

### 🔎 Competitive context
Compare companies using technology overlap and similarity signals.

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 📊 One useful dashboard
Bring company insights together with analytics charts and light or dark themes.

</td>
<td width="50%" valign="top">

### 🗂️ Research you can revisit
Browse search history, reopen reports, and export research as CSV, Excel, or PDF.

</td>
</tr>
</table>

## 🛠️ Made with

| Layer | Technologies |
| --- | --- |
| **Interface** | React 19 · Vite 6 · Lucide React |
| **API** | Python · Django 5.2+ · Django REST Framework |
| **Research** | Scrapy · Beautiful Soup · Playwright · Requests |
| **Database** | PostgreSQL by default · SQLite for local development |
| **Enrichment** | Optional Apollo.io and Gemini integrations |
| **Exports** | CSV · Excel (`openpyxl`) · PDF |

## 🚀 Get started

### You will need

- Python and pip
- Node.js and npm
- PostgreSQL, or SQLite for a lightweight local setup

### 1 · Set up the backend

From the project root, create your local environment file:

```powershell
Copy-Item .env.example .env
```

The default configuration uses PostgreSQL. Update `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, and `POSTGRES_PORT` in `.env` for your database.

To use SQLite instead, set `USE_SQLITE=true` in `.env`.

Then install the backend dependencies and start Django:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 8000
```

### 2 · Set up the frontend

Open a second terminal in the project root:

```powershell
cd frontend
npm install
npm run dev
```

### 3 · Explore

Open **[http://localhost:5173](http://localhost:5173)**. Vite forwards `/api` requests to Django at `http://127.0.0.1:8000`.

<details>
<summary><strong>Optional enrichment integrations</strong></summary>
<br />

Set these in your local `.env` file if you want to enable the optional enrichment fallbacks:

| Variable | Integration |
| --- | --- |
| `APOLLO_API_KEY` | Apollo.io enrichment |
| `GEMINI_API_KEY` | Gemini Google Search grounding |

Keep `.env` private. Never commit API keys or other secrets.

</details>

## 🔌 API at a glance

All routes are served beneath `/api/`. Endpoints accept trailing slashes.

| Endpoint | Methods | What it does |
| --- | --- | --- |
| `/health/` | `GET` | Check API health |
| `/directory/` | `GET` | Browse the company directory |
| `/company/` | `GET`, `POST` | Retrieve a saved report or research a company |
| `/technology/` | `GET` | Retrieve technology information |
| `/contacts/` | `GET` | Retrieve contact information |
| `/people/` | `GET` | Retrieve discovered people |
| `/jobs/` | `GET` | Retrieve job information |
| `/competitors/` | `GET` | Retrieve competitor information |
| `/history/` | `GET`, `DELETE` | Read or manage research history |
| `/export/csv/` | `GET` | Download a CSV report |
| `/export/excel/` | `GET` | Download an Excel report |
| `/export/pdf/` | `GET` | Download a PDF report |

## 🗺️ Project map

```text
.
|-- assets/
|   |-- readme-hero.svg
|-- backend/
|   |-- config/                  Django configuration
|   |-- intelligence/
|   |   |-- migrations/
|   |   |-- scrapers/            Research and enrichment modules
|   |   |-- views.py             API endpoints
|   |   |-- models.py            Data models
|   |-- manage.py
|   |-- requirements.txt
|-- frontend/
|   |-- src/                     React app and components
|   |-- package.json
|   |-- vite.config.js
|-- .env.example
|-- README.md
```

## 💬 Contributing

Have an idea, found a bug, or want to improve the experience? Open an issue to start a conversation, or submit a pull request with a concise description of your changes.

## 📄 License

No license is currently specified. Until one is added, reuse and redistribution permissions are not granted by default.

<div align="center">

<br />

**Built to make Ahmedabad's IT landscape easier to explore.**

[Back to top ↑](#ahmedabad-it-intelligence-platform)

</div>
