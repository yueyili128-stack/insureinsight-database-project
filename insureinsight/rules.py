"""Canonical workflow limits shared with the browser demonstration."""
import json
from decimal import Decimal
from .config import ROOT
RULES=json.loads((ROOT/'web/assets/business_rules.json').read_text())
QUOTE_VALIDITY_DAYS=RULES['quote_validity_days']
COVERAGE_MIN=Decimal(str(RULES['coverage_min']))
COVERAGE_MAX=Decimal(str(RULES['coverage_max']))
REVIEWED_MONTHLY_MAX=Decimal(str(RULES['reviewed_monthly_max']))
REVIEW_REASON_MAX_LENGTH=RULES['review_reason_max_length']
