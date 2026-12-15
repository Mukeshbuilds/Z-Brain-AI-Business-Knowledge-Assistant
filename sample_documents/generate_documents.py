"""Generate fictional Z-Tech Solutions demonstration documents (PDF, DOCX, XLSX)."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from _company import (
    BANDS,
    CASUAL_LEAVE,
    COMPANY,
    CORE_HOURS,
    EARNED_LEAVE,
    EFFECTIVE,
    FINANCE_EMAIL,
    FY,
    HQ,
    HR_EMAIL,
    IT_EMAIL,
    LEGAL_NOTICE,
    MANDATORY_TRAINING_HOURS,
    MATERNITY_WEEKS,
    NOTICE_CONFIRMED,
    NOTICE_PROBATION,
    OPTIONAL_HOLIDAYS,
    PASSWORD_MIN,
    PATERNITY_DAYS,
    PROBATION_MONTHS,
    REVIEW,
    SICK_LEAVE,
    STANDARD_HOURS,
    TRAINING_EMAIL,
    VERSION,
    WFH_CAP,
    WORK_WEEK,
)

ROOT = Path(__file__).resolve().parent
HR = ROOT / "HR"
IT = ROOT / "IT"
FIN = ROOT / "Finance"
TRN = ROOT / "Training"


def ensure_dirs() -> None:
    for d in (HR, IT, FIN, TRN):
        d.mkdir(parents=True, exist_ok=True)


def pdf_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="CoverTitle",
            parent=styles["Title"],
            fontSize=18,
            leading=22,
            textColor=colors.HexColor("#0F3D5E"),
            spaceAfter=8,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Disclaimer",
            parent=styles["Normal"],
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#8B1E1E"),
            spaceAfter=10,
        )
    )
    styles.add(
        ParagraphStyle(
            name="H",
            parent=styles["Heading2"],
            fontSize=12,
            textColor=colors.HexColor("#0F3D5E"),
            spaceBefore=12,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Body",
            parent=styles["Normal"],
            fontSize=10,
            leading=14,
            spaceAfter=6,
        )
    )
    return styles


def pdf_header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(colors.HexColor("#0F3D5E"))
    canvas.rect(0, A4[1] - 16 * mm, A4[0], 16 * mm, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("Times-Bold", 9)
    canvas.drawString(18 * mm, A4[1] - 10 * mm, f"{COMPANY}  |  FICTIONAL DEMONSTRATION POLICY")
    canvas.setFillColor(colors.HexColor("#E8EEF3"))
    canvas.rect(0, 0, A4[0], 12 * mm, fill=1, stroke=0)
    canvas.setFillColor(colors.HexColor("#333333"))
    canvas.setFont("Times-Roman", 8)
    canvas.drawString(18 * mm, 5 * mm, LEGAL_NOTICE[:90] + "...")
    canvas.drawRightString(A4[0] - 18 * mm, 5 * mm, f"Page {doc.page}")
    canvas.restoreState()


def meta_table(styles, department: str, doc_code: str):
    data = [
        ["Company", COMPANY],
        ["Department", department],
        ["Document code", doc_code],
        ["Version", VERSION],
        ["Effective date", EFFECTIVE],
        ["Review date", REVIEW],
        ["Classification", "Internal — fictional demonstration only"],
        ["Registered office", HQ],
    ]
    table = Table(data, colWidths=[40 * mm, 130 * mm])
    table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), "Times-Bold"),
                ("FONTNAME", (1, 0), (1, -1), "Times-Roman"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#E8EEF3")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#9BB1C4")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return table


def bullets(items, styles):
    return ListFlowable(
        [ListItem(Paragraph(i, styles["Body"]), leftIndent=12) for i in items],
        bulletType="bullet",
        start="circle",
    )


def build_pdf(path: Path, title: str, department: str, doc_code: str, sections):
    styles = pdf_styles()
    doc = SimpleDocTemplate(
        str(path),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=22 * mm,
        bottomMargin=18 * mm,
        title=title,
        author=COMPANY,
    )
    story = [
        Paragraph(title, styles["CoverTitle"]),
        Paragraph(LEGAL_NOTICE, styles["Disclaimer"]),
        meta_table(styles, department, doc_code),
        Spacer(1, 8),
    ]
    for heading, blocks in sections:
        story.append(Paragraph(heading, styles["H"]))
        for block in blocks:
            if isinstance(block, list):
                story.append(bullets(block, styles))
            elif isinstance(block, Table):
                story.append(block)
                story.append(Spacer(1, 6))
            else:
                story.append(Paragraph(block, styles["Body"]))
    doc.build(story, onFirstPage=pdf_header_footer, onLaterPages=pdf_header_footer)


def simple_grid(data):
    styled = []
    for i, row in enumerate(data):
        styled.append([Paragraph(str(c), ParagraphStyle("td", fontSize=8, leading=11)) for c in row])
    table = Table(styled, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F3D5E")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Times-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#9BB1C4")),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F7FAFC")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    return table


def add_docx_header(document: Document, title: str, department: str, code: str):
    header = document.sections[0].header
    p = header.paragraphs[0]
    p.text = f"{COMPANY}  |  {title}  |  FICTIONAL DEMONSTRATION"
    p.runs[0].font.size = Pt(9)
    p.runs[0].font.color.rgb = RGBColor(15, 61, 94)
    footer = document.sections[0].footer
    fp = footer.paragraphs[0]
    fp.text = LEGAL_NOTICE
    fp.runs[0].font.size = Pt(8)
    fp.runs[0].font.color.rgb = RGBColor(139, 30, 30)

    h = document.add_heading(title, 0)
    h.alignment = WD_ALIGN_PARAGRAPH.LEFT
    disc = document.add_paragraph(LEGAL_NOTICE)
    disc.runs[0].font.color.rgb = RGBColor(139, 30, 30)
    disc.runs[0].font.size = Pt(10)

    table = document.add_table(rows=8, cols=2)
    table.style = "Table Grid"
    rows = [
        ("Company", COMPANY),
        ("Department", department),
        ("Document code", code),
        ("Version", VERSION),
        ("Effective date", EFFECTIVE),
        ("Review date", REVIEW),
        ("Registered office", HQ),
        ("Status", "Fictional demonstration — not legally binding"),
    ]
    for i, (k, v) in enumerate(rows):
        table.rows[i].cells[0].text = k
        table.rows[i].cells[1].text = v
    document.add_paragraph("")


def write_leave_policy():
    leave_table = simple_grid(
        [
            ["Leave type", "Annual entitlement", "Accrual", "Carry forward", "Encashment"],
            ["Earned / Privilege Leave (EL)", f"{EARNED_LEAVE} days", "1.5 days per month after probation", "Max 12 days", "Yes, at exit, max 24 days"],
            ["Sick Leave (SL)", f"{SICK_LEAVE} days", "Credited on 1 April", "None", "No"],
            ["Casual Leave (CL)", f"{CASUAL_LEAVE} days", "Credited on 1 April", "None", "No"],
            ["Maternity Leave", f"{MATERNITY_WEEKS} weeks", "As per fictional Maternity Benefit demo rule", "Not applicable", "No"],
            ["Paternity Leave", f"{PATERNITY_DAYS} calendar days", "Within 6 months of birth/adoption", "None", "No"],
            ["Optional Holiday", f"{OPTIONAL_HOLIDAYS} days", "From published festival list", "None", "No"],
            ["Bereavement Leave", "5 working days", "Immediate family", "None", "No"],
            ["Marriage Leave", "3 working days", "Once during employment", "None", "No"],
        ]
    )
    build_pdf(
        HR / "HR_Leave_Policy.pdf",
        "HR Leave Policy",
        "Human Resources",
        "ZT-HR-POL-LEAVE-021",
        [
            (
                "1. Purpose and fictional status",
                [
                    f"This policy explains how employees of {COMPANY} request, approve, and record leave during {FY}. {LEGAL_NOTICE}",
                    "The policy applies to all full-time employees on Indian payroll. Interns receive Casual Leave only (4 days) and do not accrue Earned Leave.",
                ],
            ),
            (
                "2. Eligibility",
                [
                    f"Confirmed employees who have completed {PROBATION_MONTHS} months of probation accrue Earned Leave. During probation, Sick Leave and Casual Leave may be used with manager approval; negative EL balances are not allowed.",
                    "Part-time employees (fewer than 30 scheduled hours per week) receive leave on a pro-rata basis calculated on contracted hours divided by 40.",
                ],
            ),
            (
                "3. Leave entitlements",
                [
                    f"The leave year runs from 01 April to 31 March. Entitlements below are for a full year of service. Joiners after 01 April receive EL pro-rata (1.5 days x remaining months, rounded down). Optional holidays must be chosen from the HR calendar published each March.",
                    leave_table,
                ],
            ),
            (
                "4. Application and approval",
                [
                    "Employees must apply in the HRIS (Z-People Demo) at least 5 working days before planned EL or CL of 2 or more days.",
                    "Same-day Casual Leave is limited to 4 instances per year and must be notified to the reporting manager by 10:30 IST by email or chat.",
                    "Sick Leave of more than 2 consecutive days requires a registered medical practitioner certificate uploaded to Z-People Demo within 3 working days of return.",
                    "Approvers: reporting manager (up to 5 days), Department Head (6–10 days), HR Business Partner plus Department Head (more than 10 days or any international travel leave).",
                    f"Unapproved absence is recorded as Loss of Pay (LOP). Three LOP instances in a quarter trigger a written counselling note copied to {HR_EMAIL}.",
                ],
            ),
            (
                "5. Work From Home interaction",
                [
                    f"Leave and Work From Home are separate. A WFH day does not consume leave. Employees may not mark WFH for a day already applied as leave. Hybrid employees remain limited to {WFH_CAP} WFH days per calendar month as stated in the Work From Home Policy (ZT-HR-POL-WFH-021).",
                    "If an employee is unwell while on WFH, they must convert the day to Sick Leave; remaining online is not a substitute for medical rest.",
                ],
            ),
            (
                "6. Public holidays",
                [
                    "Z-Tech observes 10 fixed national/regional holidays published by HR each March, plus the 2 optional holidays above. Bengaluru office follows the Karnataka list in the fictional holiday calendar.",
                    "Employees required to work on a published holiday receive a compensatory off to be used within 30 days, or 1.5x hourly pay if operations (IT on-call) cannot grant time off.",
                ],
            ),
            (
                "7. Sandwich rule and prefix/suffix",
                [
                    "If CL or EL is taken on both the working day immediately before and after a weekend or public holiday, the intervening holidays are counted as leave. Sick Leave is excluded from the sandwich rule when a medical certificate is provided.",
                ],
            ),
            (
                "8. Exit and encashment",
                [
                    "On resignation, unused EL up to 24 days is encashed with the full-and-final settlement using last drawn basic pay / 30. SL, CL, optional holidays, maternity, and paternity are not encashed.",
                    f"Notice period is {NOTICE_PROBATION} days in probation and {NOTICE_CONFIRMED} days after confirmation, matching the Employee Handbook.",
                ],
            ),
            (
                "9. Contacts",
                [
                    f"Questions: {HR_EMAIL}. Escalations: Head of HR. Payroll impact of LOP is processed by Finance using the Salary Structure workbook (ZT-FIN-SAL-STRUCT-021).",
                ],
            ),
        ],
    )


def write_wfh_policy():
    build_pdf(
        HR / "Work_From_Home_Policy.pdf",
        "Work From Home Policy",
        "Human Resources",
        "ZT-HR-POL-WFH-021",
        [
            (
                "1. Purpose",
                [
                    f"{COMPANY} offers structured hybrid work. This policy is fictional demonstration data. It does not create employment rights.",
                    f"Default arrangement is office-first hybrid: employees work from the Bengaluru office unless they use a WFH allocation of up to {WFH_CAP} days per calendar month.",
                ],
            ),
            (
                "2. Eligibility",
                [
                    "Confirmed full-time employees in roles that do not require dedicated on-site equipment (reception, facilities, lab hardware) may use hybrid WFH.",
                    f"Employees on probation may use up to 4 WFH days per month after the first 30 days, not the full {WFH_CAP}.",
                    "Roles tagged On-Site Only in Z-People Demo (currently Facilities and Security) are not eligible.",
                ],
            ),
            (
                "3. Core hours and availability",
                [
                    f"Regardless of location, employees must be reachable on company chat and email during core hours {CORE_HOURS}. Standard office hours remain {STANDARD_HOURS}, {WORK_WEEK}.",
                    "Video camera is required for stand-ups, sprint reviews, and customer calls. Audio-only is allowed for internal focus sessions.",
                    "Response expectation during core hours is 30 minutes for manager messages and 2 hours for other internal messages, except when a focus-block calendar hold is visible.",
                ],
            ),
            (
                "4. Booking rules",
                [
                    [
                        "Book WFH in Z-People Demo by 17:00 IST the previous working day.",
                        "Monday and Thursday are designated collaboration days; WFH on those days requires Department Head approval except for documented medical or caregiving reasons.",
                        f"Unused WFH days do not carry forward. The monthly cap is {WFH_CAP}.",
                        "WFH cannot be combined with a half-day CL to cover a full working day.",
                        "If a customer visit or war-room is announced with 24 hours' notice, booked WFH may be cancelled by the manager.",
                    ]
                ],
            ),
            (
                "5. Workspace and security",
                [
                    "Employees must work from a private space with a lockable door when handling personal data. Public cafes are not permitted for access to production systems or HR files.",
                    "IT Security Guidelines (ZT-IT-POL-SEC-021) apply in full: company laptop, disk encryption, MFA, no family-shared logins, VPN required for all production and Git access.",
                    "Printing of salary, customer, or source-code material at home is prohibited. Screenshots of production data must not be stored on personal cloud drives.",
                ],
            ),
            (
                "6. Equipment",
                [
                    "Z-Tech provides one laptop, one headset, and optionally one 24-inch monitor after confirmation. Home furniture, broadband, and electricity are the employee's responsibility. A broadband stipend of INR 1,000 per month is paid with salary to confirmed hybrid employees, as shown in the Salary Structure workbook.",
                    "Lost or stolen devices must be reported to IT within 2 hours via " + IT_EMAIL + ".",
                ],
            ),
            (
                "7. Exceptions",
                [
                    "Temporary 100% remote work for up to 4 weeks may be approved by HR and the Department Head for medical recovery, relocation, or caregiving. Beyond 4 weeks requires a written exception logged in Z-People Demo.",
                    "Employees who take more than 10 unapproved WFH days in a quarter lose hybrid eligibility for the next quarter and must attend office 5 days per week.",
                ],
            ),
            (
                "8. Relationship to leave and onboarding",
                [
                    "New joiners spend the first 10 working days fully in office as described in the Employee Onboarding Guide. WFH is not available during that period.",
                    f"A day of illness must be Sick Leave, not WFH. Leave entitlements remain those in the HR Leave Policy: EL {EARNED_LEAVE}, SL {SICK_LEAVE}, CL {CASUAL_LEAVE}.",
                ],
            ),
        ],
    )


def write_it_security():
    build_pdf(
        IT / "IT_Security_Guidelines.pdf",
        "IT Security Guidelines",
        "Information Technology",
        "ZT-IT-POL-SEC-021",
        [
            (
                "1. Scope",
                [
                    f"These fictional guidelines protect information assets of {COMPANY}. They apply to employees, contractors, and interns with any system access.",
                    "Classifications: Public, Internal, Confidential, Restricted. Salary data, source code, customer databases, and identity documents are Confidential or Restricted.",
                ],
            ),
            (
                "2. Identity and access",
                [
                    [
                        "Every user has a unique identity in Google Workspace (demo domain ztech-demo.example). Shared logins are forbidden.",
                        "Multi-factor authentication (MFA) is mandatory for email, VPN, Git, cloud consoles, and HRIS. SMS OTP is not accepted; use an authenticator app or hardware key.",
                        f"Passwords must be at least {PASSWORD_MIN} characters, unique, and stored only in the company password manager (Z-Vault Demo).",
                        "Access reviews run quarterly. Managers confirm joiner-mover-leaver tickets within 2 working days.",
                        "Privileged (admin) access requires a break-glass ticket and is time-bound to 8 hours unless a standing exception is recorded.",
                    ]
                ],
            ),
            (
                "3. Endpoints",
                [
                    "Only company-managed Windows 11 or macOS laptops with disk encryption (BitLocker/FileVault), endpoint detection, and automatic patching may access production or Git.",
                    "USB storage is blocked by default. Exceptions require IT approval for 7 days and encryption of the device.",
                    "Personal phones may use the company mail app with PIN and remote-wipe. Jailbroken or rooted devices are blocked.",
                    f"Lost devices: lock and wipe request to {IT_EMAIL} within 2 hours, matching the Work From Home Policy.",
                ],
            ),
            (
                "4. Network and remote work",
                [
                    f"VPN (Z-Tunnel Demo) is required off-campus for Git, staging, production, and file shares. Split tunnel is disabled for those destinations.",
                    "Public Wi-Fi is allowed only with VPN. Home routers should use WPA3 or WPA2 with a non-default password.",
                    f"WFH remains capped at {WFH_CAP} days per month; security controls do not expand that HR cap.",
                ],
            ),
            (
                "5. Data handling",
                [
                    "Confidential files live in Google Drive labels or the company-documents bucket. Personal Dropbox/iCloud for company files is prohibited.",
                    "Production data must not be copied to laptops. Use masked staging datasets. If a debug dump is unavoidable, it is stored in the Restricted ticket and deleted within 48 hours.",
                    "Customer personal data is not transferred outside India without a recorded legal review (fictional process owned by Finance + Legal demo desk).",
                ],
            ),
            (
                "6. Secure development",
                [
                    "The Project Development Guidelines (ZT-IT-STD-SDLC-021) require code review, secret scanning, and no credentials in git history.",
                    "Default-deny firewall rules for new services. TLS 1.2+ only. Dependency updates with high/critical CVEs must be patched within 7 days for internet-facing systems and 14 days otherwise.",
                    "AI coding assistants may be used on Internal code only. Restricted and customer repositories are excluded from third-party AI tools unless an enterprise contract is in place.",
                ],
            ),
            (
                "7. Incidents",
                [
                    f"Report suspected phishing, malware, or data loss to {IT_EMAIL} and the #sec-incidents demo channel immediately. Do not forward malicious attachments internally.",
                    "IT acknowledges P1 incidents in 15 minutes during 08:00–22:00 IST and in 60 minutes overnight. HR is informed if employee data is involved.",
                    "Knowingly bypassing MFA, sharing passwords, or disabling encryption is gross misconduct under the Employee Handbook.",
                ],
            ),
            (
                "8. Training",
                [
                    f"All staff complete Security Essentials (2 hours) during onboarding and {MANDATORY_TRAINING_HOURS} total learning hours per year, of which at least 4 hours must be security-related, per the Training and Development Policy.",
                    "Phishing simulations occur quarterly. Failure without completing the follow-up module within 7 days results in temporary internet restriction to allow-listed sites.",
                ],
            ),
        ],
    )


def write_training_policy():
    build_pdf(
        TRN / "Training_and_Development_Policy.pdf",
        "Training and Development Policy",
        "Training and Development",
        "ZT-LND-POL-TND-021",
        [
            (
                "1. Purpose",
                [
                    f"{COMPANY} budgets structured learning so employees can perform current roles and prepare for the next. This document is fictional demonstration data.",
                    f"Every confirmed employee must complete at least {MANDATORY_TRAINING_HOURS} hours of approved learning in {FY}. Probationers complete onboarding modules only until confirmation.",
                ],
            ),
            (
                "2. Learning categories",
                [
                    simple_grid(
                        [
                            ["Category", "Minimum hours", "Examples", "Approval"],
                            ["Mandatory core", "12", "Security Essentials, POSH, Code of Conduct, Data Privacy", "Auto-enrolled"],
                            ["Role skills", "16", "Cloud, React, payroll controls, recruiting", "Manager"],
                            ["Leadership / professional", "8", "Feedback, estimation, stakeholder management", "Manager"],
                            ["Discretionary", "4", "Conferences, certifications, language", "Department Head if cost > INR 15,000"],
                            ["Total", str(MANDATORY_TRAINING_HOURS), "Hours may exceed the minimum", "Tracked in Z-Learn Demo"],
                        ]
                    )
                ],
            ),
            (
                "3. Onboarding learning",
                [
                    "The Employee Onboarding Guide requires Security Essentials, POSH, and Handbook acknowledgement in the first 10 working days, before WFH eligibility begins.",
                    "Engineering joiners additionally complete SDLC and Git workshop (4 hours) aligned with Project Development Guidelines.",
                ],
            ),
            (
                "4. Budget and certifications",
                [
                    "Individual learning budget is INR 25,000 per year for A-bands, INR 40,000 for B-bands, and INR 60,000 for C-bands, matching the Salary Structure grades ZT-A1 through ZT-C2.",
                    "Certification exam fees are reimbursed once on passing. A failing attempt is self-funded. Bond: if the employee resigns within 6 months of a certification costing more than INR 20,000, pro-rata recovery applies in the full-and-final settlement.",
                    f"Requests go to {TRAINING_EMAIL} with manager approval attached.",
                ],
            ),
            (
                "5. Recording hours",
                [
                    "Only courses in Z-Learn Demo, approved external invoices, or documented conference agendas count. Self-declared video watching without a quiz or certificate does not count.",
                    "Managers review hours at mid-year (September) and year-end (March). Employees below 50% of the minimum at mid-year receive a development plan.",
                ],
            ),
            (
                "6. Internal faculty",
                [
                    "Employees who deliver an approved internal workshop of 2 hours or more receive hour-for-hour credit toward the annual minimum, capped at 8 hours.",
                    "Training content must be marked fictional when it quotes these demonstration policies.",
                ],
            ),
            (
                "7. Non-completion",
                [
                    f"Failure to complete the {MANDATORY_TRAINING_HOURS}-hour minimum and mandatory core modules by 31 March blocks promotion eligibility for the next cycle and withholds the learning-linked 2% modifier described in the Salary Structure workbook.",
                ],
            ),
        ],
    )


def write_handbook():
    doc = Document()
    add_docx_header(doc, "Employee Handbook", "Human Resources", "ZT-HR-HDBK-021")

    sections = [
        (
            "1. Welcome and disclaimer",
            [
                f"Welcome to {COMPANY}. This handbook summarises how we work together in {FY}.",
                LEGAL_NOTICE,
                "If this handbook conflicts with a dedicated policy, the dedicated policy wins: Leave Policy, Work From Home Policy, IT Security Guidelines, Training and Development Policy, Salary Structure, Onboarding Guide, and Project Development Guidelines.",
            ],
        ),
        (
            "2. Employment relationship",
            [
                f"Standard probation is {PROBATION_MONTHS} months, extendable once by 3 months with a written plan. Confirmation is not automatic; the manager and HR issue a confirmation letter.",
                f"Notice period: {NOTICE_PROBATION} days during probation, {NOTICE_CONFIRMED} days after confirmation, unless a senior C-band contract states 90 days.",
                "Working week is Monday to Friday. Standard hours 09:30 to 18:30 IST with core hours 10:30 to 16:30 IST.",
            ],
        ),
        (
            "3. Compensation snapshot",
            [
                "Pay is monthly on the last working day via bank transfer. CTC bands ZT-A1 to ZT-C2 are published in the Finance Salary Structure workbook. This handbook does not reprint actual employee salaries.",
                "Typical CTC split for demonstration: Basic 40%, HRA 20%, Special Allowance remainder, Employer PF 12% of basic, Gratuity accrual as per fictional demo statute, Medical insurance premium paid by employer for employee + spouse + 2 children.",
                "Broadband stipend INR 1,000 / month for confirmed hybrid employees (see Work From Home Policy).",
            ],
        ),
        (
            "4. Leave snapshot",
            [
                f"Earned Leave {EARNED_LEAVE} days, Sick Leave {SICK_LEAVE} days, Casual Leave {CASUAL_LEAVE} days, Maternity {MATERNITY_WEEKS} weeks, Paternity {PATERNITY_DAYS} days, Optional holidays {OPTIONAL_HOLIDAYS}. Full rules are in ZT-HR-POL-LEAVE-021.",
                "Do not treat WFH as leave. Do not treat leave as WFH.",
            ],
        ),
        (
            "5. Conduct",
            [
                "Expected: respectful communication, punctuality to core hours, protection of Confidential data, and honest time and expense reporting.",
                "Prohibited: harassment, discrimination, violence, bribery, insider sharing of client source code, and knowing security-control bypass (including sharing MFA codes).",
                "POSH complaints go to the Internal Committee at ic-posh@ztech-demo.example. Retaliation is a separate offence.",
            ],
        ),
        (
            "6. Assets and security",
            [
                f"Company laptop, badge, and accounts remain company property. MFA is mandatory. Minimum password length is {PASSWORD_MIN} characters. Details: IT Security Guidelines.",
                "Personal social media must not disclose Internal or Confidential information, including unreleased product names and salary bands of named colleagues.",
            ],
        ),
        (
            "7. Learning",
            [
                f"Confirmed employees complete {MANDATORY_TRAINING_HOURS} hours of approved learning each year, including Security Essentials and POSH. See Training and Development Policy.",
            ],
        ),
        (
            "8. Grievances",
            [
                f"Raise issues first with the reporting manager. If unresolved in 5 working days, write to {HR_EMAIL}. Anonymous ethics mailbox: ethics@ztech-demo.example.",
            ],
        ),
    ]
    for title, paras in sections:
        doc.add_heading(title, 1)
        for para in paras:
            doc.add_paragraph(para)
    doc.add_heading("9. Acknowledgement", 1)
    doc.add_paragraph(
        "Employees acknowledge this fictional handbook in Z-People Demo within 10 working days of joining. Acknowledgement is a systems record for the Z-Brain prototype, not a legal signature."
    )
    doc.save(HR / "Employee_Handbook.docx")


def write_onboarding():
    doc = Document()
    add_docx_header(doc, "Employee Onboarding Guide", "Human Resources", "ZT-HR-GDE-ONB-021")
    doc.add_heading("1. Purpose", 1)
    doc.add_paragraph(
        f"This guide tells hiring managers, HR, IT, and new joiners how the first 30 days work at {COMPANY}. {LEGAL_NOTICE}"
    )
    doc.add_heading("2. Timeline", 1)
    table = doc.add_table(rows=8, cols=3)
    table.style = "Table Grid"
    data = [
        ("When", "Owner", "Activity"),
        ("Offer accepted", "HR", "Create Z-People Demo profile; no Auth user is created by this sample dataset."),
        ("T-7 days", "IT", "Provision laptop, badge, Google Workspace, Git read access, MFA enrolment kit."),
        ("Day 0 / joining day", "HR", "ID check, bank details, PF form (fictional), handbook acknowledgement."),
        ("Days 1–10", "Joiner + Manager", "Office attendance is mandatory. No WFH. Buddy assigned."),
        ("Days 1–10", "L&D", "Security Essentials (2h), POSH (1.5h), Handbook quiz, department orientation."),
        ("Day 11", "HR", "Hybrid WFH eligibility begins (4 days/month in probation; 8 after confirmation)."),
        ("Day 30", "Manager", "30-day check-in written in Z-People Demo."),
    ]
    for i, row in enumerate(data):
        for j, val in enumerate(row):
            table.rows[i].cells[j].text = val
    doc.add_heading("3. Day-one checklist", 1)
    for item in [
        "Collect laptop and charger against asset tag ZT-LTP-#####.",
        "Set unique password (14+ characters) and enrol authenticator MFA before mailbox access.",
        "Connect to Z-Office Wi-Fi; do not use guest network for email.",
        "Meet buddy and reporting manager; read Project Development Guidelines if in Engineering.",
        f"Know leave balances start at CL {CASUAL_LEAVE} and SL {SICK_LEAVE}; EL accrues after month 1 of probation at 1.5 days/month.",
    ]:
        doc.add_paragraph(item, style="List Bullet")
    doc.add_heading("4. Access by role", 1)
    doc.add_paragraph(
        "Engineering: Git org ztech-demo, Jira demo, staging VPN. Finance: Tally demo + payroll folder (Restricted). HR: Z-People Demo admin is not granted to new HR executives until week 3. IT: admin tools are not granted during probation."
    )
    doc.add_heading("5. Probation and confirmation", 1)
    doc.add_paragraph(
        f"Probation lasts {PROBATION_MONTHS} months. Performance snapshots at day 30, day 90, and day 150. Confirmation requires completed mandatory training, no open P1 security violations, and manager recommendation."
    )
    doc.add_heading("6. Related documents", 1)
    doc.add_paragraph(
        "Employee Handbook, HR Leave Policy, Work From Home Policy, IT Security Guidelines, Training and Development Policy, Salary Structure, Project Development Guidelines."
    )
    doc.save(HR / "Employee_Onboarding_Guide.docx")


def write_sdlc():
    doc = Document()
    add_docx_header(doc, "Project Development Guidelines", "Information Technology", "ZT-IT-STD-SDLC-021")
    doc.add_heading("1. Purpose", 1)
    doc.add_paragraph(
        f"This standard describes how product and engineering teams at {COMPANY} deliver software. {LEGAL_NOTICE}"
    )
    doc.add_heading("2. Branching and reviews", 1)
    for item in [
        "Default branch is main. Feature branches follow feat/<ticket>-<slug>. Hotfixes follow hotfix/<ticket>.",
        "Every pull request needs at least one approving review from a code owner. Authors cannot approve their own PR.",
        "CI must be green: unit tests, lint, secret scan, and dependency CVE gate.",
        "No direct commits to main. Emergency bypass requires Head of Engineering and a follow-up PR within 24 hours.",
    ]:
        doc.add_paragraph(item, style="List Bullet")
    doc.add_heading("3. Environments", 1)
    doc.add_paragraph(
        "Local → Development → Staging → Production. Production deploys are weekday 11:00–17:00 IST except severity-1 fixes. Staging data is masked; production clones to laptops are forbidden (IT Security Guidelines)."
    )
    doc.add_heading("4. Secrets and configuration", 1)
    doc.add_paragraph(
        "Secrets live in the cloud secret manager. .env files are gitignored. Service role keys never ship in frontend bundles. Example variable names: DATABASE_URL, SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, GEMINI_API_KEY."
    )
    doc.add_heading("5. Definition of done", 1)
    for item in [
        "Acceptance criteria mapped to the ticket.",
        "Tests covering the happy path and one failure path.",
        "Logging without personal data in plaintext.",
        "Security checklist: authz on every new endpoint, no open CORS, rate limit on public routes.",
        "Documentation updated in /docs of the service.",
        "Observability: at least one dashboard panel or alert for new user-facing flows.",
    ]:
        doc.add_paragraph(item, style="List Bullet")
    doc.add_heading("6. RAG / AI features", 1)
    doc.add_paragraph(
        "Z-Brain and similar assistants must retrieve only documents the caller is allowed to read (organisation, department, restricted ACL). Embeddings use gemini-embedding-001 at 768 dimensions. Answers must cite document title, section, and page when available. If no chunk supports the answer, the system must say it does not have enough information. Do not invent policy numbers."
    )
    doc.add_heading("7. Estimation and ceremonies", 1)
    doc.add_paragraph(
        "Scrum default: 2-week sprints, daily stand-up at 10:45 IST (inside core hours 10:30–16:30). Story points are 1, 2, 3, 5, 8. Work larger than 8 is split. Sprint change freeze is Thursday 16:00 of week 2 except P1 defects."
    )
    doc.add_heading("8. On-call", 1)
    doc.add_paragraph(
        "IT operations maintains a weekly on-call rota. On-call work on a published holiday follows the compensatory-off rule in the Leave Policy. Production access uses time-bound privileged access from IT Security Guidelines."
    )
    doc.save(IT / "Project_Development_Guidelines.docx")


def write_salary():
    wb = Workbook()

    header_fill = PatternFill("solid", fgColor="0F3D5E")
    header_font = Font(bold=True, color="FFFFFF")
    warn_fill = PatternFill("solid", fgColor="F8D7DA")
    thin = Border(
        left=Side(style="thin", color="9BB1C4"),
        right=Side(style="thin", color="9BB1C4"),
        top=Side(style="thin", color="9BB1C4"),
        bottom=Side(style="thin", color="9BB1C4"),
    )

    cover = wb.active
    cover.title = "Cover"
    cover["A1"] = COMPANY
    cover["A2"] = "Salary Structure — FICTIONAL DEMONSTRATION"
    cover["A3"] = LEGAL_NOTICE
    cover["A5"] = "Document code"
    cover["B5"] = "ZT-FIN-SAL-STRUCT-021"
    cover["A6"] = "Version"
    cover["B6"] = VERSION
    cover["A7"] = "Effective date"
    cover["B7"] = EFFECTIVE
    cover["A8"] = "Department"
    cover["B8"] = "Finance"
    cover["A9"] = "FY"
    cover["B9"] = FY
    cover["A10"] = "Contact"
    cover["B10"] = FINANCE_EMAIL
    cover["A12"] = "Notes"
    cover["A13"] = "Figures are invented for RAG testing. They are not real compensation of any person."
    cover["A14"] = "Payroll date: last working day of each month."
    cover["A15"] = "Currency: INR. Amounts are annual CTC unless labelled monthly."
    cover["A16"] = "Learning-linked modifier: +2% of basic in April review if Training hours >= 40; else 0%."
    cover["A17"] = "Broadband stipend: INR 1,000 per month for confirmed hybrid employees (see WFH policy)."
    cover["A18"] = "EL encashment at exit uses last drawn monthly basic / 30 x unused EL days (max 24)."
    cover["A3"].fill = warn_fill
    cover.column_dimensions["A"].width = 28
    cover.column_dimensions["B"].width = 88

    bands = wb.create_sheet("Pay Bands")
    headers = [
        "Band",
        "Typical roles",
        "CTC min (INR)",
        "CTC max (INR)",
        "Employer PF % of basic",
        "Gratuity % of basic (demo)",
        "Variable pay % of CTC",
        "Learning budget (INR/year)",
    ]
    for col, h in enumerate(headers, 1):
        cell = bands.cell(1, col, h)
        cell.fill = header_fill
        cell.font = header_font
        cell.border = thin
    learning = {"ZT-A1": 25000, "ZT-A2": 25000, "ZT-B1": 40000, "ZT-B2": 40000, "ZT-C1": 60000, "ZT-C2": 60000}
    variable = {"ZT-A1": 5, "ZT-A2": 8, "ZT-B1": 10, "ZT-B2": 12, "ZT-C1": 15, "ZT-C2": 18}
    for r, (band, role, mn, mx, pf) in enumerate(BANDS, 2):
        vals = [band, role, mn, mx, pf, 4.81, variable[band], learning[band]]
        for c, v in enumerate(vals, 1):
            cell = bands.cell(r, c, v)
            cell.border = thin
            if c in (3, 4, 8):
                cell.number_format = "#,##0"
    for i in range(1, 9):
        bands.column_dimensions[get_column_letter(i)].width = 28

    split = wb.create_sheet("CTC Split Example")
    split["A1"] = "Example monthly split for a confirmed ZT-A2 employee at INR 1,000,000 CTC (fictional)."
    split["A1"].fill = warn_fill
    h2 = ["Component", "Annual INR", "Monthly INR", "Notes"]
    for c, h in enumerate(h2, 1):
        cell = split.cell(3, c, h)
        cell.fill = header_fill
        cell.font = header_font
    rows = [
        ("Basic (40%)", 400000, 33333, "PF and EL encashment base"),
        ("HRA (20%)", 200000, 16667, "Fictional HRA, not tax advice"),
        ("Special allowance", 268000, 22333, "Balancing figure"),
        ("Employer PF (12% of basic)", 48000, 4000, "Included in CTC"),
        ("Gratuity accrual demo", 19240, 1603, "4.81% of basic"),
        ("Medical insurance (employer)", 18000, 1500, "Family floater demo"),
        ("Broadband stipend", 12000, 1000, "Confirmed hybrid only"),
        ("Variable (illustrative 8%)", 80000, 0, "Paid annually in April if eligible"),
        ("Total CTC", 1000000, 79436, "Variable excluded from monthly"),
    ]
    for r, row in enumerate(rows, 4):
        for c, v in enumerate(row, 1):
            cell = split.cell(r, c, v)
            cell.border = thin
            if c in (2, 3) and isinstance(v, int):
                cell.number_format = "#,##0"
    for i, w in enumerate([36, 16, 16, 40], 1):
        split.column_dimensions[get_column_letter(i)].width = w

    calendar = wb.create_sheet("Payroll Calendar")
    cal_h = ["Month", "Payroll cut-off", "Pay date rule", "LOP included through"]
    for c, h in enumerate(cal_h, 1):
        cell = calendar.cell(1, c, h)
        cell.fill = header_fill
        cell.font = header_font
    months = [
        "April 2026",
        "May 2026",
        "June 2026",
        "July 2026",
        "August 2026",
        "September 2026",
        "October 2026",
        "November 2026",
        "December 2026",
        "January 2027",
        "February 2027",
        "March 2027",
    ]
    for i, m in enumerate(months, 2):
        calendar.cell(i, 1, m).border = thin
        calendar.cell(i, 2, "18th of the month 18:00 IST").border = thin
        calendar.cell(i, 3, "Last working day").border = thin
        calendar.cell(i, 4, "Attendance through 17th; later LOP in next cycle").border = thin
    for i in range(1, 5):
        calendar.column_dimensions[get_column_letter(i)].width = 42

    rules = wb.create_sheet("Policy Crosswalk")
    rules["A1"] = "How Finance uses other fictional policies"
    rh = ["Topic", "Rule used in payroll", "Source document"]
    for c, h in enumerate(rh, 1):
        cell = rules.cell(2, c, h)
        cell.fill = header_fill
        cell.font = header_font
    cross = [
        ("Loss of pay", "Daily rate = monthly basic / 30", "HR Leave Policy"),
        ("EL encashment", "Last basic/30 x unused EL, max 24 days", "HR Leave Policy"),
        ("WFH stipend", "INR 1000/month after confirmation if hybrid eligible", "Work From Home Policy"),
        ("Training modifier", "+2% of basic if 40 learning hours completed", "Training and Development Policy"),
        ("Notice recovery", "Unserved notice days x daily CTC/30", "Employee Handbook"),
        ("Certification bond", "Pro-rata if resign within 6 months and cost > 20000", "Training and Development Policy"),
    ]
    for r, row in enumerate(cross, 3):
        for c, v in enumerate(row, 1):
            cell = rules.cell(r, c, v)
            cell.border = thin
            cell.alignment = Alignment(wrap_text=True)
    rules.column_dimensions["A"].width = 22
    rules.column_dimensions["B"].width = 62
    rules.column_dimensions["C"].width = 36

    out = FIN / "Salary_Structure.xlsx"
    wb.save(out)


def main() -> None:
    ensure_dirs()
    write_leave_policy()
    write_wfh_policy()
    write_it_security()
    write_training_policy()
    write_handbook()
    write_onboarding()
    write_sdlc()
    write_salary()
    print("Generated 8 sample documents.")


if __name__ == "__main__":
    main()
