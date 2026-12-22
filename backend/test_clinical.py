
from app.services.clinical_extractor import extract_lab_observations

text = """
COMPLETE BLOOD COUNT

Hemoglobin
13.5
g/dL

RBC
4.8
million/cumm

WBC
7500
cells/cumm

Platelets
250000
cells/cumm
"""

results = extract_lab_observations(text)

for item in results:
    print(item)

print("\nTotal observations:", len(results))
