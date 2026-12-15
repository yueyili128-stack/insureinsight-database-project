# Reproducible source

Install dependencies: python -m pip install -r requirements.txt
From this directory:
1. python build.py
2. python build_report.py
3. python validate.py

The authoritative schema is data/model.json. build.py generates the native draw.io XML, PDF, PNG and dictionary in the parent directory. build_report.py regenerates the report and documentation. validate.py performs structural checks and selected business fixtures; it does not implement every temporal business rule.

adapt_model.py records the health extension transformation and is optional because model.json already includes it. Do not run it after custom edits to the three health entities, as it resets their definitions. manual_layout.py routes links around entity interiors; render_model.py shares geometry between draw.io and PDF. The draw.io file has editable entity cells, attributes and relationship connectors, rather than an embedded bitmap.
