from fastapi import FastAPI
from pydantic import BaseModel
from .main import JobRecommender

app = FastAPI(title="HR Job Matching & Skill-Gap API")
reco = JobRecommender()

class MatchRequest(BaseModel):
    cv_text: str
    top_k: int = 5

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/match")
def match(req: MatchRequest):
    return reco.compute(req.cv_text, top_k=req.top_k)