def ats_score(text: str) -> float:
    t = text.lower()

    score = 0.0

    # Panjang teks (ideal 1000–3000 karakter)
    length = len(t)
    if length > 2800:
        score += 0.25
    elif length > 1800:
        score += 0.20
    elif length > 900:
        score += 0.15
    elif length > 500:
        score += 0.10
    else:
        score += 0.05   # CV pendek masih dapat skor kecil

    # Section penting (Experience, Education, Skills, Projects)
    sections = ["experience", "education", "skills", "projects", "certifications"]
    hits = sum(1 for s in sections if s in t)
    score += min(0.20, hits * 0.05)  # maksimal 0.20

    # Action verbs (ATS suka ini)
    action_verbs = [
        "built", "developed", "improved", "designed", "implemented",
        "analyzed", "created", "automated", "managed", "led",
        "optimized", "trained", "achieved"
    ]
    verb_hits = sum(1 for v in action_verbs if v in t)
    if verb_hits > 10:
        score += 0.20
    elif verb_hits > 5:
        score += 0.15
    elif verb_hits > 2:
        score += 0.10

    # Hard skill density detection
    technical_keywords = [
        "python", "sql", "machine learning", "deep learning",
        "docker", "aws", "gcp", "azure", "tensorflow",
        "pytorch", "data analysis", "ai", "mlops",
        "api", "model", "deployment", "pipeline"
    ]
    tech_hits = sum(t.count(k) for k in technical_keywords)
    if tech_hits > 25:
        score += 0.20
    elif tech_hits > 10:
        score += 0.15
    elif tech_hits > 5:
        score += 0.10

    # Bullet points detection (ATS suka)
    bullets = t.count("•") + t.count("- ") + t.count("* ")
    if bullets > 20:
        score += 0.10
    elif bullets > 5:
        score += 0.05

    # Penalti noise (terlalu banyak simbol)
    noise = t.count("====") + t.count("*****") + t.count("|||")
    if noise > 10:
        score -= 0.20
    elif noise > 3:
        score -= 0.10

    # Normalize ke range 0–1
    return max(0.0, min(1.0, score))