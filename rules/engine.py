from db.models import Rule, RuleCondition, RuleVersion

class RuleEngine:
    def __init__(self, session):
        self.session = session

    def get_value(self, data, field):
        keys = field.split('.')
        current = data
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return None
        return current

    def evaluate(self, data, rule_version_id):
        rules = self.session.query(Rule).filter(Rule.rule_version_id == rule_version_id).order_by(Rule.priority).all()
        rule_version_obj = self.session.query(RuleVersion).filter(RuleVersion.id == rule_version_id).first()
        version = rule_version_obj.version if rule_version_obj else "unknown"
        
        decision = 'APPROVED'
        classification = 'NONE'
        debug_notes = []
        execution_order = 1
        
        for rule in rules:
            conditions = self.session.query(RuleCondition).filter(RuleCondition.rule_id == rule.id).all()
            pass_conditions, input_values, intermediate = self.evaluate_conditions(conditions, data)
            evaluation_result = 'PASS' if pass_conditions else 'FAIL'
            outcome_effect = None
            message_code = None
            
            if pass_conditions:
                if rule.type == 'CLASSIFICATION':
                    classification = rule.classification
                    outcome_effect = f"Set classification to {rule.classification}"
                    message_code = "CLASSIFICATION_SET"
                elif rule.type == 'OVERRIDE':
                    decision = 'REJECTED' if rule.action == 'REJECT' else 'APPROVED'
                    outcome_effect = f"Override decision to {decision}"
                    message_code = "OVERRIDE_APPLIED"
                else:
                    if rule.action == 'REJECT':
                        decision = 'REJECTED'
                        outcome_effect = "Set decision to REJECTED"
                        message_code = "RULE_REJECTED"
            else:
                if rule.type in ('VALIDATION', 'THRESHOLD'):
                    decision = 'REJECTED'
                    outcome_effect = "Rejected due to rule failure"
                    message_code = "VALIDATION_FAILED" if rule.type == 'VALIDATION' else "THRESHOLD_FAILED"
            
            debug_notes.append({
                "rule_id": rule.rule_id,
                "rule_name": rule.name,
                "rule_type": rule.type,
                "rule_version": version,
                "priority": rule.priority,
                "evaluation_expression": self.build_expression(conditions),
                "input_values_used": input_values,
                "evaluation_result": evaluation_result,
                "intermediate_values": intermediate,
                "outcome_effect": outcome_effect,
                "message_code": message_code,
                "execution_order": execution_order
            })
            execution_order += 1
        
        return decision, classification, debug_notes

    def evaluate_conditions(self, conditions, data):
        all_pass = True
        input_values = set()
        intermediate = {}
        
        for cond in conditions:
            field = cond.field
            op = cond.operator
            val = cond.value
            input_values.add(field)
            
            field_value = self.get_value(data, field)
            
            if op == 'EXISTS':
                exists = field_value is not None and str(field_value).strip() != ''
                if not exists:
                    all_pass = False
                intermediate[f"{field} EXISTS"] = exists
            elif op == 'NOT_EXISTS':
                not_exists = field_value is None or str(field_value).strip() == ''
                if not not_exists:
                    all_pass = False
                intermediate[f"{field} NOT_EXISTS"] = not_exists
            else:
                if field_value is None:
                    all_pass = False
                    intermediate[f"{field} {op} {val}"] = "Field not found"
                else:
                    try:
                        if op in ('>', '<', '>=', '<='):
                            left = float(field_value)
                            right = float(val)
                            if op == '>':
                                result = left > right
                            elif op == '<':
                                result = left < right
                            elif op == '>=':
                                result = left >= right
                            elif op == '<=':
                                result = left <= right
                        elif op in ('==', '!='):
                            left = str(field_value)
                            right = val
                            if op == '==':
                                result = left == right
                            elif op == '!=':
                                result = left != right
                        else:
                            result = False
                        
                        if not result:
                            all_pass = False
                        intermediate[f"{field} {op} {val}"] = f"{field_value} {op} {val} = {result}"
                    except ValueError:
                        all_pass = False
                        intermediate[f"{field} {op} {val}"] = "Type conversion error"
        
        return all_pass, list(input_values), intermediate

    def build_expression(self, conditions):
        expr_parts = []
        for cond in conditions:
            expr_parts.append(f"{cond.field} {cond.operator} {cond.value}")
        return " AND ".join(expr_parts)