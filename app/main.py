import re
import numpy as np
from typing import List, Dict

from .db import load_jobs_df
from .ats import ats_score

SKILL_PATH = "data/skills_dict.txt"

class JobRecommender:
    def __init__(self):
        print("Loading skills dictionary")
        self.skills_vocab = self._load_skills()

        print("Loading jobs from PostgreSQL")
        self.jobs = load_jobs_df()

        print("JobRecommender initialized")

    def _load_skills(self):
        """Load list of known skills used to extract from CV."""
        with open(SKILL_PATH, "r", encoding="utf-8") as f:
            return [s.strip().lower() for s in f if s.strip()]

    def extract_skills(self, text: str) -> List[str]:
        """Extract skills from CV text by matching dictionary terms."""
        text_low = text.lower()
        skills_found = [
            s for s in self.skills_vocab
            if re.search(r"\b" + re.escape(s) + r"\b", text_low)
        ]
        return sorted(set(skills_found))

    def compute_skill_similarity(self, candidate_skills, job_skills):
        """Compute pure skill-based similarity."""
        
        set_c = set(candidate_skills)
        set_j = set(job_skills)

        if len(set_j) == 0:
            # Job tanpa skills → kasih score 0 + overlap = [], gap = []
            return 0.0, [], []

        # overlap
        overlap = set_c & set_j
        gap = set_j - set_c

        # Overlap ratio
        overlap_ratio = len(overlap) / (len(set_j) + 1e-6)

        # Jaccard similarity
        jaccard = len(overlap) / (len(set_c | set_j) + 1e-6)

        # Weighted final score
        fit_score = 0.6 * overlap_ratio + 0.4 * jaccard

        return float(fit_score), sorted(overlap), sorted(gap)


    def compute(self, cv_text: str, top_k: int = 5) -> Dict:
        # ATS Score
        ats = ats_score(cv_text)

        # Extract skills from CV
        candidate_skills = self.extract_skills(cv_text)

        results = []

        for _, row in self.jobs.iterrows():

            # required skills
            required = []
            if isinstance(row.get("skills_required"), str):
                required = [
                    s.strip().lower()
                    for s in row["skills_required"].split(";")
                    if s.strip()
                ]

            # compute skill-based similarity
            fit_score, overlap, gap = self.compute_skill_similarity(
                candidate_skills, required
            )

            # ambil URL (handle kemungkinan nama kolom url / URL)
            job_url = None
            if "url" in row:
                job_url = row["url"]
            elif "URL" in row:
                job_url = row["URL"]

            results.append({
                "job_id": int(row["job_id"]) if "job_id" in row else None,
                "title": row["Title"],
                "company": row["Company"],
                "location": row.get("Location"),
                "url": job_url,
                "fit_score": fit_score,
                "overlap_skills": overlap,
                "gap_skills": gap
            })

        # Sort by score
        top_jobs = sorted(results, key=lambda x: x["fit_score"], reverse=True)[:top_k]

        return {
            "ats_score": ats,
            "candidate_skills": candidate_skills,
            "top_jobs": top_jobs,
        }