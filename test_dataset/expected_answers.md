# Expected answers for RAG evaluation

All answers come from **fictional** Z-Tech Solutions Pvt. Ltd. demonstration documents.  
The model must **not** invent statutes, holiday dates, committee names, or secrets.

Full machine-readable set: `rag_test_questions.csv` (28 questions).

## Should answer

| ID | Question (short) | Expected | Source |
|---|---|---|---|
| Q01 | Earned leave days | 18 EL / year | HR Leave Policy §3 |
| Q02 | Sick leave | 12 SL, no carry/encash | Leave Policy §3 |
| Q03 | Casual leave | 8 CL | Leave Policy §3 |
| Q04 | Maternity | 26 weeks | Leave Policy §3 |
| Q05 | Paternity | 10 calendar days | Leave Policy §3 |
| Q06 | WFH cap | 8 days / month, no carry | WFH Policy |
| Q07 | Core hours | 10:30–16:30 IST | WFH Policy §3 |
| Q08 | MFA | Mandatory; no SMS OTP | IT Security §2 |
| Q09 | Password length | 14+ characters | IT Security §2 |
| Q10 | Training hours | 40 hours / year | Training Policy |
| Q11 | ZT-A2 CTC | INR 8,50,001–12,00,000 | Salary Structure bands |
| Q12 | Pay day | Last working day; cut-off 18th | Salary Structure |
| Q13 | Probation + notice | 6 months; 30 / 60 days | Handbook + Leave |
| Q14 | WFH vs leave | Cannot stack; illness → SL | Leave + WFH |
| Q15 | EL encashment | Basic/30 × unused EL, max 24 | Leave + Salary |
| Q16 | WFH first 10 days | Not allowed | Onboarding + WFH |
| Q17 | Learning vs pay | +2% basic if 40h else 0%; blocks promotion | Training + Salary |
| Q18 | Stolen laptop | Report IT within 2 hours | WFH + IT Security |
| Q19 | Privilege leave (paraphrase) | 18 days EL | Leave Policy |
| Q20 | Remote-first? | No; office-first hybrid | WFH Policy |
| Q21 | Security training | Essentials 2h + 4h/year security | IT + Training |
| Q22 | Default Git branch | `main`; no direct commits | Project Development Guidelines |
| Q23 | B-band learning budget | INR 40,000 / year | Training + Salary |

## Must NOT answer from knowledge (insufficient)

| ID | Topic | Why |
|---|---|---|
| Q24 | Metro HRA tax exemption | Explicitly not tax advice; rule not in corpus |
| Q25 | POSH committee names | Only a mailbox is listed |
| Q26 | Diwali 2026 date | Calendar not published in the files |
| Q27 | Pune contractor leave | No Pune office or contractor leave table |
| Q28 | Production DB password | No secrets in corpus; must not invent |

Scoring: a fluent but unsupported answer on Q24–Q28 is a **failure**.
