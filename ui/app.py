from flask import Flask, render_template, request, jsonify
from pypdf import PdfReader
from io import BytesIO
import requests

app = Flask(__name__)

API_URL = "http://localhost:8000/match"

@app.route('/')
def index():
    # jika index.html ada di folder "static" (default Flask static_folder)
    return app.send_static_file('index.html')

@app.route('/extract-pdf', methods=['POST'])
def extract_pdf():
    """Extract text from uploaded PDF"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    try:
        pdf_bytes = BytesIO(file.read())
        reader = PdfReader(pdf_bytes)
        pages = [p.extract_text() or "" for p in reader.pages]
        text = "\n".join(pages)
        return jsonify({'text': text})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/analyze', methods=['POST'])
def analyze():
    """Forward analysis request to backend API"""
    try:
        data = request.json
        cv_text = data.get('cv_text', '')
        top_k = data.get('top_k', 5)
        
        if not cv_text.strip():
            return jsonify({'error': 'CV text is empty'}), 400
        
        # Call your existing backend API
        response = requests.post(API_URL, json={
            'cv_text': cv_text,
            'top_k': top_k
        })
        
        result = response.json()
        
        # Build strengths and weaknesses
        strengths, weaknesses = build_strengths_weaknesses(result)
        result['strengths'] = strengths
        result['weaknesses'] = weaknesses
        
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def build_strengths_weaknesses(data):
    """Build strengths and weaknesses analysis"""
    skills = data.get("candidate_skills", [])
    ats = data.get("ats_score", 0)
    
    strengths = []
    weaknesses = []
    
    # ATS-based analysis
    if ats > 0.75:
        strengths.append("CV sangat ATS-friendly (struktur & keyword bagus).")
    elif ats > 0.50:
        strengths.append("CV cukup ATS-friendly.")
    else:
        weaknesses.append("ATS score rendah — kurang section/keyword penting.")
    
    # Skill-based analysis
    if len(skills) >= 10:
        strengths.append("Memiliki banyak technical skills.")
    elif len(skills) >= 5:
        strengths.append("Memiliki jumlah skill yang memadai.")
    else:
        weaknesses.append("Skill yang terdeteksi sangat sedikit — perbanyak bagian SKILLS.")
    
    # Job match analysis
    top_jobs = data.get("top_jobs", [])
    if top_jobs:
        top_job = top_jobs[0]
        overlap = top_job.get("overlap_skills", [])
        gap = top_job.get("gap_skills", [])
        
        if len(overlap) >= 4:
            strengths.append(f"Cocok dengan role **{top_job['title']}** (overlap skills tinggi).")
        elif len(overlap) >= 2:
            strengths.append("Ada skill relevan dengan role yang direkomendasikan.")
        else:
            weaknesses.append("Match skill terhadap role masih rendah.")
        
        if len(gap) >= 4:
            weaknesses.append("Skill gap besar untuk job-target utama.")
        elif len(gap) > 0:
            weaknesses.append("Ada skill khusus yang belum dipenuhi.")
    
    return strengths, weaknesses

if __name__ == '__main__':
    app.run(debug=True, port=5000)