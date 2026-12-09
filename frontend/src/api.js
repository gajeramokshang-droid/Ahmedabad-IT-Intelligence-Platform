const API_BASE = "/api";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.error || `Request failed with status ${res.status}`);
  }
  return data;
}

export async function researchCompany(companyName, website = "") {
  return request("/company/", {
    method: "POST",
    body: JSON.stringify({ company_name: companyName, website }),
  });
}

export async function fetchCompanyById(id) {
  return request(`/company/?id=${encodeURIComponent(id)}`);
}

export async function fetchDirectory() {
  return request("/directory/");
}

export async function fetchHistory() {
  return request("/history/");
}

export async function deleteHistoryItem(id) {
  return request(`/history/?id=${encodeURIComponent(id)}`, { method: "DELETE" });
}

export function getExportUrl(type, companyId) {
  return `${API_BASE}/export/${type}/?company_id=${encodeURIComponent(companyId)}`;
}
