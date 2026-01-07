import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from db import SessionLocal
from db.models import *

session = SessionLocal()

# create rule_set
rule_set = RuleSet(name="Default Rules", description="Default rule set")
session.add(rule_set)
session.commit()

# create rule_version
rule_version = RuleVersion(rule_set_id=rule_set.id, version="1.0.0", is_active=True)
session.add(rule_version)
session.commit()

# create rules
# 1. Required field check for 'name'
rule1 = Rule(rule_version_id=rule_version.id, rule_id="REQ_001", name="Required Field Check", type="VALIDATION", priority=1, action="REJECT", classification="NONE", override=False)
session.add(rule1)
session.commit()
cond1 = RuleCondition(rule_id=rule1.id, field="name", operator="EXISTS", value="")
session.add(cond1)

# 2. Threshold for age > 18
rule2 = Rule(rule_version_id=rule_version.id, rule_id="THR_001", name="Age Threshold", type="THRESHOLD", priority=2, action="REJECT", classification="NONE", override=False)
session.add(rule2)
session.commit()
cond2 = RuleCondition(rule_id=rule2.id, field="age", operator=">", value="18")
session.add(cond2)

# 3. Classification LEVEL_3 if score > 80
rule3 = Rule(rule_version_id=rule_version.id, rule_id="CLS_001", name="High Score Classification", type="CLASSIFICATION", priority=3, action="NONE", classification="LEVEL_3", override=False)
session.add(rule3)
session.commit()
cond3 = RuleCondition(rule_id=rule3.id, field="score", operator=">", value="80")
session.add(cond3)

# 4. LEVEL_2 if score > 60
rule4 = Rule(rule_version_id=rule_version.id, rule_id="CLS_002", name="Medium Score Classification", type="CLASSIFICATION", priority=4, action="NONE", classification="LEVEL_2", override=False)
session.add(rule4)
session.commit()
cond4 = RuleCondition(rule_id=rule4.id, field="score", operator=">", value="60")
session.add(cond4)

# 5. LEVEL_1 if score > 40
rule5 = Rule(rule_version_id=rule_version.id, rule_id="CLS_003", name="Low Score Classification", type="CLASSIFICATION", priority=5, action="NONE", classification="LEVEL_1", override=False)
session.add(rule5)
session.commit()
cond5 = RuleCondition(rule_id=rule5.id, field="score", operator=">", value="40")
session.add(cond5)

# 6. Override rule: if risk = high, REJECT
rule6 = Rule(rule_version_id=rule_version.id, rule_id="OVR_001", name="High Risk Override", type="OVERRIDE", priority=6, action="REJECT", classification="NONE", override=True)
session.add(rule6)
session.commit()
cond6 = RuleCondition(rule_id=rule6.id, field="risk", operator="==", value="high")
session.add(cond6)

# create input_records
# 1. Missing name -> REJECT
record1 = InputRecord(data={"age": 20, "score": 50})
session.add(record1)

# 2. Age < 18 -> REJECT
record2 = InputRecord(data={"name": "John", "age": 16, "score": 50})
session.add(record2)

# 3. Score > 80 -> APPROVED LEVEL_3
record3 = InputRecord(data={"name": "Jane", "age": 25, "score": 85})
session.add(record3)

# 4. Score > 60 -> LEVEL_2
record4 = InputRecord(data={"name": "Bob", "age": 30, "score": 70})
session.add(record4)

# 5. Score > 40 -> LEVEL_1
record5 = InputRecord(data={"name": "Alice", "age": 22, "score": 45})
session.add(record5)

# 6. High risk -> REJECT even if score high
record6 = InputRecord(data={"name": "Eve", "age": 28, "score": 90, "risk": "high"})
session.add(record6)

session.commit()
session.close()
print("Database seeded")