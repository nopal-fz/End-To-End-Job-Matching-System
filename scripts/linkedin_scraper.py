import requests
import pandas as pd
import time
import random
from bs4 import BeautifulSoup
import re
from pathlib import Path

# root folder
ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

SKILL_DICT_PATH = DATA_DIR / "skills_dict.txt"
OUTPUT_CSV = DATA_DIR / "linkedin_jobs_indonesia.csv"

SEARCH_QUERY = "data scientist"
LOCATION = "Indonesia"
MAX_PAGES = 4 # 1 page = 25 jobs → 4 pages ~100 jobs

BASE_URL = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9"
}

def load_skill_vocab():
    if not SKILL_DICT_PATH.exists():
        print(f"[WARN] skills_dict.txt tidak ditemukan di: {SKILL_DICT_PATH}")
        return []

    with SKILL_DICT_PATH.open("r", encoding="utf-8") as f:
        return [s.strip().lower() for s in f.readlines() if s.strip()]


skills_vocab = load_skill_vocab()
print(f"Loaded {len(skills_vocab)} skills dari {SKILL_DICT_PATH}")

# skill extraction
def extract_skills_from_text(text: str) -> str:
    """Cari skill dari description pakai kamus skills_vocab"""
    if not isinstance(text, str) or not text.strip():
        return ""

    text_low = text.lower()
    found = []

    for skill in skills_vocab:
        # pakai word boundary biar ga nyangkut di kata lain
        if re.search(r"\b" + re.escape(skill) + r"\b", text_low):
            found.append(skill)

    return ";".join(sorted(set(found)))

# fetch search page
def fetch_page(start: int) -> str | None:
    params = {
        "keywords": SEARCH_QUERY,
        "location": LOCATION,
        "start": start
    }

    try:
        res = requests.get(BASE_URL, params=params, headers=HEADERS, timeout=10)
        res.raise_for_status()
        return res.text
    except Exception as e:
        print(f"[ERROR] Fetching page start={start}: {e}")
        return None

# parse job list
def parse_job_list(html: str):
    soup = BeautifulSoup(html, "html.parser")
    cards = soup.find_all("li")

    jobs = []
    for card in cards:
        title = card.find("h3", {"class": "base-search-card__title"})
        company = card.find("h4", {"class": "base-search-card__subtitle"})
        location = card.find("span", {"class": "job-search-card__location"})
        link_tag = card.find("a", {"class": "base-card__full-link"})

        link = link_tag["href"] if link_tag else None

        jobs.append({
            "Title": title.get_text(strip=True) if title else None,
            "Company": company.get_text(strip=True) if company else None,
            "Location": location.get_text(strip=True) if location else None,
            "URL": link
        })

    return jobs

# fetch job description
def fetch_job_description(url: str) -> str:
    if not url:
        return ""
    try:
        res = requests.get(url, headers=HEADERS, timeout=10)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, "html.parser")

        desc = soup.find("div", class_="show-more-less-html__markup")
        if desc:
            return desc.get_text(separator=" ", strip=True)
    except Exception as e:
        print(f"[WARN] Gagal ambil description: {e}")

    return ""

# main scraper function
def scrape_indonesia_jobs():
    print("Starting LinkedIn Indonesia Scraper...")
    print(f"Query: '{SEARCH_QUERY}' | Location: '{LOCATION}'")

    all_rows = []

    for page in range(MAX_PAGES):
        start = page * 25
        print(f"\nScraping job list page {page + 1}/{MAX_PAGES} (start={start})")

        html = fetch_page(start)
        if not html:
            print("⚠ Tidak ada HTML yang diterima, lanjut page berikutnya...")
            continue

        jobs = parse_job_list(html)
        print(f"   → Dapat {len(jobs)} job di halaman ini")

        for job in jobs:
            title = job["Title"]
            print(f"      - Fetching description: {title}")

            desc = fetch_job_description(job["URL"])
            job["Description"] = desc
            job["skills_required"] = extract_skills_from_text(desc)

            time.sleep(random.uniform(1.0, 2.0))  # anti-block

        all_rows.extend(jobs)

        # jeda antar page
        time.sleep(random.uniform(1.0, 2.5))

    df = pd.DataFrame(all_rows)
    df.drop_duplicates(subset=["URL"], inplace=True)

    df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")
    print(f"\nSaved: {OUTPUT_CSV} ({len(df)} jobs)")

if __name__ == "__main__":
    scrape_indonesia_jobs()