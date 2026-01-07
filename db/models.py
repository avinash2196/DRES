from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class InputRecord(Base):
    __tablename__ = 'input_records'

    id = Column(Integer, primary_key=True)
    data = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)

class RuleSet(Base):
    __tablename__ = 'rule_sets'

    id = Column(Integer, primary_key=True)
    name = Column(String(255))
    description = Column(Text)

class RuleVersion(Base):
    __tablename__ = 'rule_versions'

    id = Column(Integer, primary_key=True)
    rule_set_id = Column(Integer, ForeignKey('rule_sets.id'))
    version = Column(String(50))
    is_active = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class Rule(Base):
    __tablename__ = 'rules'

    id = Column(Integer, primary_key=True)
    rule_version_id = Column(Integer, ForeignKey('rule_versions.id'))
    rule_id = Column(String(50), unique=True)
    name = Column(String(255))
    type = Column(String(50))  # VALIDATION, THRESHOLD, CLASSIFICATION, OVERRIDE
    priority = Column(Integer)
    action = Column(String(50))  # APPROVE, REJECT, NONE
    classification = Column(String(50))  # NONE, LEVEL_1, LEVEL_2, LEVEL_3
    override = Column(Boolean, default=False)

class RuleCondition(Base):
    __tablename__ = 'rule_conditions'

    id = Column(Integer, primary_key=True)
    rule_id = Column(Integer, ForeignKey('rules.id'))
    field = Column(String(255))
    operator = Column(String(50))  # EXISTS, NOT_EXISTS, >, <, >=, <=, ==, !=
    value = Column(String(255))

class Evaluation(Base):
    __tablename__ = 'evaluations'

    id = Column(Integer, primary_key=True)
    record_id = Column(Integer, ForeignKey('input_records.id'))
    rule_version_id = Column(Integer, ForeignKey('rule_versions.id'))
    decision_status = Column(String(50))  # APPROVED, REJECTED
    classification = Column(String(50))  # NONE, LEVEL_1, LEVEL_2, LEVEL_3
    created_at = Column(DateTime, default=datetime.utcnow)