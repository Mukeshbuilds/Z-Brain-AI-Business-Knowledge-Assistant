# Document catalog (fictional demonstration)

Organisation: **Z-Tech Solutions Pvt. Ltd.**  
Organisation id: `3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c4d`  
Every file is **FICTIONAL DEMONSTRATION DATA**, not a real policy.

Storage path pattern: `{organization_id}/{department_code}/{file_name}`  
Bucket: `company-documents` (private).

| Title | Dept | Code | Local path | Storage path | Type | SHA-256 | Size (bytes) |
|---|---|---|---|---|---|---|---|
| HR Leave Policy | HR | ZT-HR-POL-LEAVE-021 | `sample_documents/HR/HR_Leave_Policy.pdf` | `3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c4d/HR/HR_Leave_Policy.pdf` | pdf | `b1a6b214bac1409e0052131d1d8de27ffdd14d5595181019ad7edc0413b48b7c` | 7295 |
| Employee Handbook | HR | ZT-HR-HDBK-021 | `sample_documents/HR/Employee_Handbook.docx` | `3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c4d/HR/Employee_Handbook.docx` | docx | `148835a154c9e7ca967527ccfc579fa7459de62332daf72c480d5831b9b9190b` | 39927 |
| Work From Home Policy | HR | ZT-HR-POL-WFH-021 | `sample_documents/HR/Work_From_Home_Policy.pdf` | `3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c4d/HR/Work_From_Home_Policy.pdf` | pdf | `d312132a25834392a7fba380b7061634efb02b106be53a8955e0a058184d8a9e` | 6423 |
| Salary Structure | Finance | ZT-FIN-SAL-STRUCT-021 | `sample_documents/Finance/Salary_Structure.xlsx` | `3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c4d/FINANCE/Salary_Structure.xlsx` | xlsx | `7b4a6c4b46b7ec9b55dbc450bbe9c9738b0a0bc8fe6a8be97ca7070daa3555f3` | 9798 |
| IT Security Guidelines | IT | ZT-IT-POL-SEC-021 | `sample_documents/IT/IT_Security_Guidelines.pdf` | `3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c4d/IT/IT_Security_Guidelines.pdf` | pdf | `9ceb465626c884d2bb58c3a451fa53d73fdaab5ddb7cb06d364e269e85fc7480` | 6791 |
| Employee Onboarding Guide | HR | ZT-HR-GDE-ONB-021 | `sample_documents/HR/Employee_Onboarding_Guide.docx` | `3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c4d/HR/Employee_Onboarding_Guide.docx` | docx | `339ab8b0391e4fe014a9acfd5c7e05bc6804ef925fb3e131a2f105ec397b893f` | 39619 |
| Training and Development Policy | Training | ZT-LND-POL-TND-021 | `sample_documents/Training/Training_and_Development_Policy.pdf` | `3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c4d/TRAINING/Training_and_Development_Policy.pdf` | pdf | `a632239e047fa6b119035b28345460af23d703e013ad28dd873db6b4f9e04118` | 5998 |
| Project Development Guidelines | IT | ZT-IT-STD-SDLC-021 | `sample_documents/IT/Project_Development_Guidelines.docx` | `3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c4d/IT/Project_Development_Guidelines.docx` | docx | `05f021b81e39764838639cdbf2a6ea51e0acbfdb6adc93f8dab5486aa1a9b828` | 39798 |

Regenerate files with:

```text
python sample_documents/generate_documents.py
```

Run this from the `sample_documents` directory (or install the folder on `PYTHONPATH`) so `_company.py` imports.

Access scope used in metadata registration: `organization` for all eight demo files so later RAG tests can retrieve them once a real admin profile exists. Tighten per department in production.
