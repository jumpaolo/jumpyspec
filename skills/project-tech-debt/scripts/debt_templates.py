"""Skill-local templates; structural interpretation uses the document contract."""
from document_contract import TemplateCatalog, add_language_argument, select_language, detect_language, severity

_templates = TemplateCatalog(__file__)
render = _templates.render
