from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from db import SessionLocal
from rules.engine import RuleEngine
from db.models import InputRecord, RuleVersion, Evaluation, Rule, RuleCondition

app = FastAPI(title="Decision Rules Evaluation Service", version="1.0.0")

class EvaluateRequest(BaseModel):
    record_id: int | None = None
    data: dict | None = None

class EvaluateResponse(BaseModel):
    evaluation_id: int
    decision_status: str
    classification: str
    rule_version: str
    debug_notes: list

@app.post("/evaluate", response_model=EvaluateResponse)
def evaluate(req: EvaluateRequest):
    if not req.record_id and not req.data:
        raise HTTPException(status_code=400, detail="Must provide record_id or data")
    
    session = SessionLocal()
    try:
        if req.record_id:
            record = session.query(InputRecord).filter(InputRecord.id == req.record_id).first()
            if not record:
                raise HTTPException(status_code=404, detail="Record not found")
            data = record.data
        else:
            data = req.data
            record = InputRecord(data=data)
            session.add(record)
            session.commit()
            session.refresh(record)
        
        rule_version = session.query(RuleVersion).filter(RuleVersion.is_active == True).first()
        if not rule_version:
            raise HTTPException(status_code=500, detail="No active rule version")
        
        engine = RuleEngine(session)
        decision, classification, debug_notes = engine.evaluate(data, rule_version.id)
        
        evaluation = Evaluation(
            record_id=record.id,
            rule_version_id=rule_version.id,
            decision_status=decision,
            classification=classification
        )
        session.add(evaluation)
        session.commit()
        session.refresh(evaluation)
        
        return EvaluateResponse(
            evaluation_id=evaluation.id,
            decision_status=decision,
            classification=classification,
            rule_version=rule_version.version,
            debug_notes=debug_notes
        )
    finally:
        session.close()

@app.get("/records/{record_id}")
def get_record(record_id: int):
    session = SessionLocal()
    try:
        record = session.query(InputRecord).filter(InputRecord.id == record_id).first()
        if not record:
            raise HTTPException(status_code=404, detail="Record not found")
        return record.data
    finally:
        session.close()

@app.get("/rules")
def get_rules():
    session = SessionLocal()
    try:
        rule_version = session.query(RuleVersion).filter(RuleVersion.is_active == True).first()
        if not rule_version:
            return []
        
        rules = session.query(Rule).filter(Rule.rule_version_id == rule_version.id).order_by(Rule.priority).all()
        result = []
        for rule in rules:
            conditions = session.query(RuleCondition).filter(RuleCondition.rule_id == rule.id).all()
            result.append({
                "rule_id": rule.rule_id,
                "name": rule.name,
                "type": rule.type,
                "priority": rule.priority,
                "action": rule.action,
                "classification": rule.classification,
                "override": rule.override,
                "conditions": [{"field": c.field, "operator": c.operator, "value": c.value} for c in conditions]
            })
        return result
    finally:
        session.close()

@app.get("/health")
def health():
    return {"status": "ok"}