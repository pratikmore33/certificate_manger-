from datetime import date, datetime, timezone
from sqlalchemy.orm import Session
from .models import (
    User, Skill, UserSkill, UserCertification, JobRoleCertificationSuggestion,
    CertificationRequest, ReimbursementClaim, AIVerificationResult, AuditLog,
    TeamBudget, AppRole, JobRole, RequestStatus, CompletionStatus, ExamResult,
    ReimbursementStatus, AuditAction, AIRecommendation,
)


def _now():
    return datetime.now(timezone.utc)


def seed_users(db: Session):
    if db.query(User).first():
        return

    users_data = [
        {"name": "Admin User",    "email": "admin@demo.com",  "app_role": AppRole.ADMIN,    "job_role": None,                        "department": "HR"},
        {"name": "Rohan Verma",   "email": "rohan@demo.com",  "app_role": AppRole.MANAGER,  "job_role": None,                        "department": "Engineering"},
        {"name": "Neha Kulkarni", "email": "neha@demo.com",   "app_role": AppRole.MANAGER,  "job_role": None,                        "department": "Engineering"},
        {"name": "Priya Sharma",  "email": "priya@demo.com",  "app_role": AppRole.EMPLOYEE, "job_role": JobRole.BACKEND_DEVELOPER,   "department": "Engineering"},
        {"name": "Arjun Mehta",   "email": "arjun@demo.com",  "app_role": AppRole.EMPLOYEE, "job_role": JobRole.DEVOPS_ENGINEER,     "department": "Engineering"},
        {"name": "Sara Iqbal",    "email": "sara@demo.com",   "app_role": AppRole.EMPLOYEE, "job_role": JobRole.AI_ML_ENGINEER,      "department": "Engineering"},
        {"name": "Kunal Bose",    "email": "kunal@demo.com",  "app_role": AppRole.EMPLOYEE, "job_role": JobRole.FRONTEND_DEVELOPER,  "department": "Engineering"},
        {"name": "Divya Nair",    "email": "divya@demo.com",  "app_role": AppRole.EMPLOYEE, "job_role": JobRole.DATA_ENGINEER,       "department": "Engineering"},
    ]

    created = {}
    for u in users_data:
        user = User(
            name=u["name"],
            email=u["email"],
            app_role=u["app_role"].value,
            job_role=u["job_role"].value if u["job_role"] else None,
            department=u["department"],
        )
        db.add(user)
        db.flush()
        created[u["email"]] = user

    # Set manager relationships
    for email, mgr_email in [
        ("priya@demo.com", "rohan@demo.com"),
        ("arjun@demo.com", "rohan@demo.com"),
        ("sara@demo.com",  "rohan@demo.com"),
        ("kunal@demo.com", "neha@demo.com"),
        ("divya@demo.com", "neha@demo.com"),
    ]:
        created[email].manager_id = created[mgr_email].id

    db.commit()


def seed_skills(db: Session):
    if db.query(Skill).first():
        return

    skill_data = [
        # Backend
        ("Java", "Backend"), ("Spring Boot", "Backend"), ("SQL", "Database"), ("REST APIs", "Backend"),
        # DevOps
        ("Docker", "DevOps"), ("Kubernetes", "DevOps"), ("AWS", "Cloud"), ("Terraform", "DevOps"), ("CI/CD", "DevOps"),
        # AI/ML
        ("Python", "Programming"), ("TensorFlow", "AI/ML"), ("MLOps", "AI/ML"), ("NLP", "AI/ML"),
        # Frontend
        ("React", "Frontend"), ("JavaScript", "Frontend"), ("TypeScript", "Frontend"), ("CSS", "Frontend"),
        # Data
        ("Apache Spark", "Data"), ("Apache Airflow", "Data"), ("ETL", "Data"),
    ]

    skills = {}
    for name, category in skill_data:
        s = Skill(name=name, category=category)
        db.add(s)
        db.flush()
        skills[name] = s

    db.commit()

    # Attach skills to employees
    users = {u.email: u for u in db.query(User).all()}
    assignments = {
        "priya@demo.com":  ["Java", "Spring Boot", "SQL", "REST APIs"],
        "arjun@demo.com":  ["Docker", "Kubernetes", "AWS", "Terraform", "CI/CD"],
        "sara@demo.com":   ["Python", "TensorFlow", "MLOps", "NLP"],
        "kunal@demo.com":  ["React", "JavaScript", "TypeScript", "CSS"],
        "divya@demo.com":  ["Python", "Apache Spark", "SQL", "Apache Airflow", "ETL"],
    }
    for email, skill_names in assignments.items():
        user = users.get(email)
        if not user:
            continue
        for sname in skill_names:
            skill = skills.get(sname)
            if skill:
                db.add(UserSkill(user_id=user.id, skill_id=skill.id, proficiency="INTERMEDIATE"))

    db.commit()


def seed_suggestions(db: Session):
    if db.query(JobRoleCertificationSuggestion).first():
        return

    suggestions = [
        (JobRole.BACKEND_DEVELOPER,  "Oracle Certified Professional: Java SE", "Oracle",      "Java",         1),
        (JobRole.BACKEND_DEVELOPER,  "Spring Professional Certification",       "VMware",      "Spring Boot",  2),
        (JobRole.DEVOPS_ENGINEER,    "AWS Certified DevOps Engineer – Professional", "AWS",    "AWS",          1),
        (JobRole.DEVOPS_ENGINEER,    "Certified Kubernetes Administrator (CKA)", "CNCF",       "Kubernetes",   2),
        (JobRole.DEVOPS_ENGINEER,    "HashiCorp Certified: Terraform Associate", "HashiCorp",  "Terraform",    3),
        (JobRole.AI_ML_ENGINEER,     "AWS Certified Machine Learning – Specialty", "AWS",      "MLOps",        1),
        (JobRole.AI_ML_ENGINEER,     "TensorFlow Developer Certificate",         "Google",     "TensorFlow",   2),
        (JobRole.FRONTEND_DEVELOPER, "Meta Front-End Developer Professional Certificate", "Meta", "React",     1),
        (JobRole.DATA_ENGINEER,      "Google Professional Data Engineer",        "Google Cloud", "Apache Spark", 1),
        (JobRole.DATA_ENGINEER,      "Databricks Certified Data Engineer Associate", "Databricks", "Apache Spark", 2),
    ]

    for job_role, cert_name, provider, skill, priority in suggestions:
        db.add(JobRoleCertificationSuggestion(
            job_role=job_role.value,
            suggested_cert_name=cert_name,
            provider=provider,
            related_skill=skill,
            priority=priority,
        ))
    db.commit()


def seed_user_certifications(db: Session):
    if db.query(UserCertification).first():
        return

    users = {u.email: u for u in db.query(User).all()}
    certs = [
        ("priya@demo.com",  "AWS Certified Cloud Practitioner",      "AWS",                  date(2023, 6, 15), date(2026, 6, 15)),
        ("priya@demo.com",  "Oracle Database SQL Certified Associate","Oracle",               date(2022, 3, 10), None),
        ("arjun@demo.com",  "Docker Certified Associate",             "Docker",               date(2023, 1, 20), date(2025, 1, 20)),
        ("arjun@demo.com",  "AWS Solutions Architect – Associate",    "AWS",                  date(2022, 8, 5),  date(2025, 8, 5)),
        ("sara@demo.com",   "Google Cloud Professional Data Engineer","Google Cloud",         date(2023, 9, 12), date(2026, 9, 12)),
        ("kunal@demo.com",  "freeCodeCamp Responsive Web Design",     "freeCodeCamp",         date(2021, 4, 22), None),
        ("divya@demo.com",  "Microsoft Azure Data Fundamentals",      "Microsoft",            date(2023, 11, 3), date(2026, 11, 3)),
    ]

    for email, cert_name, provider, obtained, expiry in certs:
        user = users.get(email)
        if user:
            db.add(UserCertification(
                user_id=user.id,
                cert_name=cert_name,
                provider=provider,
                obtained_date=obtained,
                expiry_date=expiry,
            ))
    db.commit()


def seed_requests_and_audit(db: Session):
    if db.query(CertificationRequest).first():
        return

    users = {u.email: u for u in db.query(User).all()}
    rohan = users["rohan@demo.com"]
    neha  = users["neha@demo.com"]

    def add_audit(db, request_id, actor_id, action, old_status=None, new_status=None, comment=None, ts=None):
        db.add(AuditLog(
            request_id=request_id,
            actor_id=actor_id,
            action=action.value,
            old_status=old_status,
            new_status=new_status,
            comment=comment,
            created_at=ts or _now(),
        ))

    # 1. PENDING — Priya → Oracle Java
    r1 = CertificationRequest(
        employee_id=users["priya@demo.com"].id,
        cert_name="Oracle Certified Professional: Java SE",
        provider="Oracle",
        justification="Required for upcoming enterprise Java migration project. Will significantly improve code quality.",
        exam_cost_estimate=25000,
        target_date=date(2025, 9, 30),
        skill_tag="Java",
        status=RequestStatus.PENDING.value,
        submitted_at=datetime(2025, 6, 1, 10, 0, tzinfo=timezone.utc),
    )
    db.add(r1); db.flush()
    add_audit(db, r1.id, users["priya@demo.com"].id, AuditAction.SUBMITTED,
              new_status=RequestStatus.PENDING.value, ts=datetime(2025, 6, 1, 10, 0, tzinfo=timezone.utc))

    # 2. APPROVED + NOT_STARTED — Arjun → CKA
    r2 = CertificationRequest(
        employee_id=users["arjun@demo.com"].id,
        cert_name="Certified Kubernetes Administrator (CKA)",
        provider="CNCF",
        justification="Our team is migrating to Kubernetes. CKA certification will help me lead the infrastructure work.",
        exam_cost_estimate=35000,
        target_date=date(2025, 10, 15),
        skill_tag="Kubernetes",
        status=RequestStatus.APPROVED.value,
        submitted_at=datetime(2025, 5, 20, 9, 0, tzinfo=timezone.utc),
        decided_at=datetime(2025, 5, 22, 14, 0, tzinfo=timezone.utc),
        decided_by=rohan.id,
        decision_comment="Strongly aligned with our Q3 infrastructure goals. Approved.",
    )
    db.add(r2); db.flush()
    add_audit(db, r2.id, users["arjun@demo.com"].id, AuditAction.SUBMITTED,
              new_status=RequestStatus.PENDING.value, ts=datetime(2025, 5, 20, 9, 0, tzinfo=timezone.utc))
    add_audit(db, r2.id, rohan.id, AuditAction.APPROVED,
              old_status=RequestStatus.PENDING.value, new_status=RequestStatus.APPROVED.value,
              comment="Strongly aligned with our Q3 infrastructure goals. Approved.",
              ts=datetime(2025, 5, 22, 14, 0, tzinfo=timezone.utc))

    # 3. APPROVED + IN_PROGRESS — Sara → AWS ML
    r3 = CertificationRequest(
        employee_id=users["sara@demo.com"].id,
        cert_name="AWS Certified Machine Learning – Specialty",
        provider="AWS",
        justification="Working on MLOps pipeline migration to AWS SageMaker. This cert covers exactly what we need.",
        exam_cost_estimate=40000,
        target_date=date(2025, 8, 31),
        skill_tag="MLOps",
        status=RequestStatus.APPROVED.value,
        submitted_at=datetime(2025, 5, 10, 11, 0, tzinfo=timezone.utc),
        decided_at=datetime(2025, 5, 12, 10, 0, tzinfo=timezone.utc),
        decided_by=rohan.id,
        decision_comment="Critical for our AWS migration. Approved.",
        completion_status=CompletionStatus.IN_PROGRESS.value,
    )
    db.add(r3); db.flush()
    add_audit(db, r3.id, users["sara@demo.com"].id, AuditAction.SUBMITTED,
              new_status=RequestStatus.PENDING.value, ts=datetime(2025, 5, 10, 11, 0, tzinfo=timezone.utc))
    add_audit(db, r3.id, rohan.id, AuditAction.APPROVED,
              old_status=RequestStatus.PENDING.value, new_status=RequestStatus.APPROVED.value,
              comment="Critical for our AWS migration. Approved.",
              ts=datetime(2025, 5, 12, 10, 0, tzinfo=timezone.utc))
    add_audit(db, r3.id, users["sara@demo.com"].id, AuditAction.PROGRESS_UPDATED,
              old_status=CompletionStatus.NOT_STARTED.value, new_status=CompletionStatus.IN_PROGRESS.value,
              ts=datetime(2025, 6, 1, 9, 0, tzinfo=timezone.utc))

    # 4. APPROVED + COMPLETED + PENDING_REVIEW — Kunal → Meta Frontend
    r4 = CertificationRequest(
        employee_id=users["kunal@demo.com"].id,
        cert_name="Meta Front-End Developer Professional Certificate",
        provider="Meta",
        justification="Will help standardise our React component architecture and improve UI delivery speed.",
        exam_cost_estimate=15000,
        target_date=date(2025, 7, 31),
        skill_tag="React",
        status=RequestStatus.APPROVED.value,
        submitted_at=datetime(2025, 4, 15, 8, 0, tzinfo=timezone.utc),
        decided_at=datetime(2025, 4, 17, 12, 0, tzinfo=timezone.utc),
        decided_by=neha.id,
        decision_comment="Good alignment with our frontend standardisation initiative.",
        completion_status=CompletionStatus.COMPLETED.value,
        result=ExamResult.PASS.value,
        score=88.5,
        actual_completion_date=date(2025, 6, 20),
    )
    db.add(r4); db.flush()
    add_audit(db, r4.id, users["kunal@demo.com"].id, AuditAction.SUBMITTED,
              new_status=RequestStatus.PENDING.value, ts=datetime(2025, 4, 15, 8, 0, tzinfo=timezone.utc))
    add_audit(db, r4.id, neha.id, AuditAction.APPROVED,
              old_status=RequestStatus.PENDING.value, new_status=RequestStatus.APPROVED.value,
              ts=datetime(2025, 4, 17, 12, 0, tzinfo=timezone.utc))
    add_audit(db, r4.id, users["kunal@demo.com"].id, AuditAction.COMPLETED,
              old_status=CompletionStatus.IN_PROGRESS.value, new_status=CompletionStatus.COMPLETED.value,
              ts=datetime(2025, 6, 20, 16, 0, tzinfo=timezone.utc))
    add_audit(db, r4.id, users["kunal@demo.com"].id, AuditAction.REIMBURSEMENT_SUBMITTED,
              ts=datetime(2025, 6, 21, 10, 0, tzinfo=timezone.utc))

    # Reimbursement for Kunal — PENDING_REVIEW
    rc4 = ReimbursementClaim(
        request_id=r4.id,
        certificate_file_url="/uploads/kunal_meta_cert.pdf",
        certificate_file_hash="abc123def456abc123def456abc123def456abc123def456abc123def456abcd",
        claimed_amount=14800,
        reimbursement_status=ReimbursementStatus.PENDING_REVIEW.value,
    )
    db.add(rc4)

    # 5. APPROVED + COMPLETED + REIMBURSED — Divya → Google Data Engineer
    r5 = CertificationRequest(
        employee_id=users["divya@demo.com"].id,
        cert_name="Google Professional Data Engineer",
        provider="Google Cloud",
        justification="Required for our new GCP-based data pipeline. Will lead the BigQuery migration.",
        exam_cost_estimate=30000,
        target_date=date(2025, 5, 31),
        skill_tag="Apache Spark",
        status=RequestStatus.APPROVED.value,
        submitted_at=datetime(2025, 3, 1, 9, 0, tzinfo=timezone.utc),
        decided_at=datetime(2025, 3, 3, 11, 0, tzinfo=timezone.utc),
        decided_by=neha.id,
        decision_comment="Directly supports our GCP migration strategy.",
        completion_status=CompletionStatus.COMPLETED.value,
        result=ExamResult.PASS.value,
        score=92.0,
        actual_completion_date=date(2025, 5, 10),
        expiry_date=date(2027, 5, 10),
    )
    db.add(r5); db.flush()
    add_audit(db, r5.id, users["divya@demo.com"].id, AuditAction.SUBMITTED,
              new_status=RequestStatus.PENDING.value, ts=datetime(2025, 3, 1, 9, 0, tzinfo=timezone.utc))
    add_audit(db, r5.id, neha.id, AuditAction.APPROVED,
              old_status=RequestStatus.PENDING.value, new_status=RequestStatus.APPROVED.value,
              ts=datetime(2025, 3, 3, 11, 0, tzinfo=timezone.utc))
    add_audit(db, r5.id, users["divya@demo.com"].id, AuditAction.COMPLETED,
              old_status=CompletionStatus.IN_PROGRESS.value, new_status=CompletionStatus.COMPLETED.value,
              ts=datetime(2025, 5, 10, 15, 0, tzinfo=timezone.utc))
    add_audit(db, r5.id, users["divya@demo.com"].id, AuditAction.REIMBURSEMENT_SUBMITTED,
              ts=datetime(2025, 5, 12, 9, 0, tzinfo=timezone.utc))
    add_audit(db, r5.id, neha.id, AuditAction.REIMBURSEMENT_APPROVED,
              ts=datetime(2025, 5, 15, 14, 0, tzinfo=timezone.utc))

    # Reimbursement for Divya — REIMBURSED
    rc5 = ReimbursementClaim(
        request_id=r5.id,
        certificate_file_url="/uploads/divya_google_cert.pdf",
        certificate_file_hash="def456abc123def456abc123def456abc123def456abc123def456abc123defa",
        claimed_amount=29500,
        reimbursement_status=ReimbursementStatus.REIMBURSED.value,
        reviewed_by=neha.id,
        reviewed_at=datetime(2025, 5, 15, 14, 0, tzinfo=timezone.utc),
        review_comment="Certificate verified and matches request. Approved for reimbursement.",
    )
    db.add(rc5)

    # 6. REJECTED — Priya → Spring Cert
    r6 = CertificationRequest(
        employee_id=users["priya@demo.com"].id,
        cert_name="Spring Professional Certification",
        provider="VMware",
        justification="Would like to get certified in Spring Framework.",
        exam_cost_estimate=20000,
        target_date=date(2025, 6, 30),
        skill_tag="Spring Boot",
        status=RequestStatus.REJECTED.value,
        submitted_at=datetime(2025, 4, 1, 10, 0, tzinfo=timezone.utc),
        decided_at=datetime(2025, 4, 5, 15, 0, tzinfo=timezone.utc),
        decided_by=rohan.id,
        decision_comment="Budget already committed for Q2. Please resubmit in Q3 with a stronger business case.",
    )
    db.add(r6); db.flush()
    add_audit(db, r6.id, users["priya@demo.com"].id, AuditAction.SUBMITTED,
              new_status=RequestStatus.PENDING.value, ts=datetime(2025, 4, 1, 10, 0, tzinfo=timezone.utc))
    add_audit(db, r6.id, rohan.id, AuditAction.REJECTED,
              old_status=RequestStatus.PENDING.value, new_status=RequestStatus.REJECTED.value,
              comment="Budget already committed for Q2. Please resubmit in Q3 with a stronger business case.",
              ts=datetime(2025, 4, 5, 15, 0, tzinfo=timezone.utc))

    db.commit()


def seed_budgets(db: Session):
    if db.query(TeamBudget).first():
        return

    users = {u.email: u for u in db.query(User).all()}
    budgets = [
        (users["rohan@demo.com"].id, "2025-H1", 150000, date(2025, 1, 1), date(2025, 6, 30)),
        (users["neha@demo.com"].id,  "2025-H1", 120000, date(2025, 1, 1), date(2025, 6, 30)),
    ]
    for manager_id, period, amount, start, end in budgets:
        db.add(TeamBudget(
            manager_id=manager_id,
            period=period,
            allocated_amount=amount,
            period_start=start,
            period_end=end,
        ))
    db.commit()


def seed_all(db: Session):
    seed_users(db)
    seed_skills(db)
    seed_suggestions(db)
    seed_user_certifications(db)
    seed_requests_and_audit(db)
    seed_budgets(db)
