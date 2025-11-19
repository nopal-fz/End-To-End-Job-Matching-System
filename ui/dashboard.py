import streamlit as st
import pandas as pd
import requests
from pypdf import PdfReader
from io import BytesIO

st.set_page_config(page_title="HR Matching & Skill-Gap", page_icon="📄", layout="wide")
st.title("📄 AI-Based Job Matching and Skill Gap Analysis System")

api_url = "http://localhost:8000/match"

st.markdown("### Upload CV PDF **atau** isi teks manual")

uploaded = st.file_uploader("Upload CV (PDF)", type=["pdf"])

top_k = st.slider("Top-N Jobs", 1, 10, 5)

def extract_pdf(file):
    reader = PdfReader(file)
    pages = [p.extract_text() or "" for p in reader.pages]
    return "\n".join(pages)

def build_strengths_weaknesses(data):
    skills = data["candidate_skills"]
    ats = data["ats_score"]

    strengths = []
    weaknesses = []

    # ATS-based strengths/weakness
    if ats > 0.75:
        strengths.append("CV sangat ATS-friendly (struktur & keyword bagus).")
    elif ats > 0.50:
        strengths.append("CV cukup ATS-friendly.")
    else:
        weaknesses.append("ATS score rendah — kurang section/keyword penting.")

    # Skill-based strengths
    if len(skills) >= 10:
        strengths.append("Memiliki banyak technical skills.")
    elif len(skills) >= 5:
        strengths.append("Memiliki jumlah skill yang memadai.")
    else:
        weaknesses.append("Skill yang terdeteksi sangat sedikit — perbanyak bagian SKILLS.")

    # Overlap-based insight per rekomendasi job
    top_job = data["top_jobs"][0] if data["top_jobs"] else None
    if top_job:
        if len(top_job["overlap_skills"]) >= 4:
            strengths.append(f"Cocok dengan role **{top_job['title']}** (overlap skills tinggi).")
        elif len(top_job["overlap_skills"]) >= 2:
            strengths.append("Ada skill relevan dengan role yang direkomendasikan.")
        else:
            weaknesses.append("Match skill terhadap role masih rendah.")

        if len(top_job["gap_skills"]) >= 4:
            weaknesses.append("Skill gap besar untuk job-target utama.")
        elif len(top_job["gap_skills"]) > 0:
            weaknesses.append("Ada skill khusus yang belum dipenuhi.")

    return strengths, weaknesses


if st.button("Analisa"):
    cv_text = ""

    if uploaded:
        cv_text = extract_pdf(BytesIO(uploaded.read()))

    if not cv_text.strip():
        st.warning("Upload CV berupa PDF dulu!")
    else:
        res = requests.post(api_url, json={"cv_text": cv_text, "top_k": top_k})
        data = res.json()

        st.subheader(f"🔍 ATS Score: **{data['ats_score']:.2f}**")

        # Strength & Weakness
        strengths, weaknesses = build_strengths_weaknesses(data)

        st.markdown("### Strengths")
        if strengths:
            for s in strengths:
                st.success("• " + s)
        else:
            st.write("Tidak ada strengths yang terdeteksi.")

        st.markdown("### Weaknesses")
        if weaknesses:
            for w in weaknesses:
                st.warning("• " + w)
        else:
            st.write("Tidak ada weaknesses yang terdeteksi.")

        st.markdown("---")
        st.subheader("🧠 Detected Skills")
        st.write(", ".join(data["candidate_skills"]) or "-")

        st.markdown("---")
        st.subheader("💼 Job Recommendations")

        for job in data["top_jobs"]:
            with st.expander(f"{job['title']} @ {job['company']} — Score {job['fit_score']:.3f}"):
                st.write("Location:", job["location"])
                st.write("### ✓ Skills match")
                st.success(", ".join(job["overlap_skills"]) or "-")
                st.write("### ⚠ Skill gap")
                st.error(", ".join(job["gap_skills"]) or "-")
                
            if job.get("url"):
                st.markdown(f"[🔗 Open Job Posting]({job['url']})")