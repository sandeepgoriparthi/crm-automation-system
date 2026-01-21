"""
Seed script to populate the database with demo data.
Run with: python seed_data.py
"""
import random
from datetime import datetime, timedelta

from app.database import SessionLocal, init_db
from app.models.lead import Lead, LeadSource, LeadStatus
from app.models.workflow import Workflow, TriggerType
from app.models.sync_log import SyncLog, SyncStatus

# Sample data
FIRST_NAMES = [
    "James", "Mary", "John", "Patricia", "Robert", "Jennifer", "Michael", "Linda",
    "William", "Elizabeth", "David", "Barbara", "Richard", "Susan", "Joseph", "Jessica",
    "Thomas", "Sarah", "Charles", "Karen", "Emma", "Oliver", "Ava", "Liam", "Sophia"
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
    "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson"
]

COMPANIES = [
    "Acme Corp", "TechVentures Inc", "Global Solutions LLC", "Innovation Labs",
    "Digital Dynamics", "Cloud Systems Inc", "DataFlow Technologies", "Smart Analytics",
    "Quantum Computing Co", "NextGen Software", "Enterprise Solutions", "Pinnacle Tech",
    "Apex Industries", "Summit Digital", "Horizon Technologies", "Vanguard Systems",
    "Sterling Enterprises", "Atlas Corporation", "Momentum Partners", "Catalyst Group"
]

EMAIL_DOMAINS = [
    "gmail.com", "yahoo.com", "outlook.com", "company.com", "enterprise.io",
    "business.net", "corp.com", "tech.co", "solutions.com", "acme.com"
]


def generate_email(first_name: str, last_name: str) -> str:
    """Generate a realistic email address."""
    domain = random.choice(EMAIL_DOMAINS)
    formats = [
        f"{first_name.lower()}.{last_name.lower()}@{domain}",
        f"{first_name.lower()}{last_name.lower()}@{domain}",
        f"{first_name[0].lower()}{last_name.lower()}@{domain}",
        f"{first_name.lower()}@{domain}",
    ]
    return random.choice(formats)


def generate_phone() -> str:
    """Generate a realistic phone number."""
    area_code = random.randint(200, 999)
    exchange = random.randint(200, 999)
    subscriber = random.randint(1000, 9999)
    return f"({area_code}) {exchange}-{subscriber}"


def seed_leads(db, count: int = 50):
    """Seed lead data."""
    print(f"Seeding {count} leads...")

    statuses = list(LeadStatus)
    sources = list(LeadSource)
    status_weights = [0.3, 0.25, 0.2, 0.15, 0.1]  # new, contacted, qualified, converted, lost

    for i in range(count):
        first_name = random.choice(FIRST_NAMES)
        last_name = random.choice(LAST_NAMES)

        # Create varied created_at dates over the past 60 days
        days_ago = random.randint(0, 60)
        created_at = datetime.utcnow() - timedelta(days=days_ago)

        # Score correlates somewhat with status
        status = random.choices(statuses, weights=status_weights)[0]
        if status == LeadStatus.CONVERTED:
            score = random.randint(70, 100)
        elif status == LeadStatus.QUALIFIED:
            score = random.randint(50, 85)
        elif status == LeadStatus.CONTACTED:
            score = random.randint(30, 70)
        elif status == LeadStatus.LOST:
            score = random.randint(10, 40)
        else:
            score = random.randint(20, 60)

        lead = Lead(
            email=generate_email(first_name, last_name),
            name=f"{first_name} {last_name}",
            phone=generate_phone() if random.random() > 0.2 else None,
            company=random.choice(COMPANIES) if random.random() > 0.3 else None,
            source=random.choice(sources),
            status=status,
            score=score,
            tags="demo" if random.random() > 0.5 else "",
            owner="Sales Team" if random.random() > 0.6 else None,
            created_at=created_at,
            updated_at=created_at + timedelta(hours=random.randint(0, 48)),
        )

        db.add(lead)

    db.commit()
    print(f"Created {count} leads")


def seed_workflows(db):
    """Seed default workflows."""
    print("Seeding workflows...")

    workflows_data = [
        {
            "name": "Lead Scoring",
            "description": "Automatically score leads based on profile completeness and source",
            "trigger_type": TriggerType.LEAD_CREATED,
            "conditions": "{}",
            "actions": '[{"type": "update_score", "params": {"operation": "set", "value": 50}}]',
            "execution_count": random.randint(10, 100),
        },
        {
            "name": "New Lead Welcome",
            "description": "Send welcome email to new leads",
            "trigger_type": TriggerType.LEAD_CREATED,
            "conditions": '{"field_equals": {"status": "new"}}',
            "actions": '[{"type": "send_email", "params": {"template_id": "tmpl_welcome"}}, {"type": "add_tag", "params": {"tag": "welcomed"}}]',
            "execution_count": random.randint(20, 80),
        },
        {
            "name": "Hot Lead Alert",
            "description": "Notify sales team when lead score exceeds 80",
            "trigger_type": TriggerType.SCORE_THRESHOLD,
            "conditions": '{"threshold": 80, "operator": ">="}',
            "actions": '[{"type": "add_tag", "params": {"tag": "hot-lead"}}, {"type": "notify", "params": {"channel": "email", "message": "Hot lead detected!", "recipients": ["sales@company.com"]}}, {"type": "assign_owner", "params": {"owner": "Senior Sales Rep"}}]',
            "execution_count": random.randint(5, 30),
        },
        {
            "name": "Qualified Lead Processing",
            "description": "Process leads when they become qualified",
            "trigger_type": TriggerType.STATUS_CHANGED,
            "conditions": '{"to_status": "qualified"}',
            "actions": '[{"type": "update_score", "params": {"operation": "add", "value": 20}}, {"type": "send_email", "params": {"template_id": "tmpl_follow_up"}}, {"type": "create_task", "params": {"task_type": "call", "description": "Schedule discovery call", "due_days": 2}}]',
            "execution_count": random.randint(10, 40),
        },
        {
            "name": "Stale Lead Reactivation",
            "description": "Re-engage leads inactive for 30+ days",
            "trigger_type": TriggerType.TIME_BASED,
            "conditions": '{"days_inactive": 30, "field_in": {"status": ["new", "contacted"]}}',
            "actions": '[{"type": "send_email", "params": {"template_id": "tmpl_reactivation"}}, {"type": "add_tag", "params": {"tag": "reactivation-attempt"}}]',
            "execution_count": random.randint(0, 15),
        },
    ]

    for wf_data in workflows_data:
        # Set last_run to a random recent time for some workflows
        last_run = None
        if wf_data["execution_count"] > 0:
            last_run = datetime.utcnow() - timedelta(hours=random.randint(1, 72))

        workflow = Workflow(
            name=wf_data["name"],
            description=wf_data["description"],
            trigger_type=wf_data["trigger_type"],
            conditions=wf_data["conditions"],
            actions=wf_data["actions"],
            is_active=True,
            execution_count=wf_data["execution_count"],
            last_run=last_run,
        )
        db.add(workflow)

    db.commit()
    print(f"Created {len(workflows_data)} workflows")


def seed_sync_logs(db, count: int = 15):
    """Seed sync log history."""
    print(f"Seeding {count} sync logs...")

    platforms = ["zoho", "gohighlevel"]
    statuses = [SyncStatus.SUCCESS, SyncStatus.SUCCESS, SyncStatus.SUCCESS, SyncStatus.FAILED]

    for i in range(count):
        source = random.choice(platforms)
        target = "local" if random.random() > 0.5 else random.choice([p for p in platforms if p != source])

        status = random.choice(statuses)
        records_processed = random.randint(5, 50)

        if status == SyncStatus.SUCCESS:
            records_created = random.randint(0, records_processed // 2)
            records_updated = records_processed - records_created
            records_failed = 0
            error_message = None
        else:
            records_created = random.randint(0, records_processed // 3)
            records_updated = random.randint(0, records_processed // 3)
            records_failed = records_processed - records_created - records_updated
            error_message = random.choice([
                "API rate limit exceeded",
                "Connection timeout",
                "Authentication failed",
                "Invalid data format"
            ])

        created_at = datetime.utcnow() - timedelta(hours=random.randint(1, 168))
        completed_at = created_at + timedelta(seconds=random.randint(1, 30))

        sync_log = SyncLog(
            source_platform=source,
            target_platform=target,
            record_type="lead",
            records_processed=records_processed,
            records_created=records_created,
            records_updated=records_updated,
            records_failed=records_failed,
            status=status,
            error_message=error_message,
            created_at=created_at,
            completed_at=completed_at,
        )
        db.add(sync_log)

    db.commit()
    print(f"Created {count} sync logs")


def main():
    """Main seed function."""
    print("=" * 50)
    print("CRM Automation System - Data Seeder")
    print("=" * 50)

    # Initialize database
    print("\nInitializing database...")
    init_db()

    # Create session
    db = SessionLocal()

    try:
        # Check if data already exists
        existing_leads = db.query(Lead).count()
        if existing_leads > 0:
            print(f"\nDatabase already has {existing_leads} leads.")
            response = input("Do you want to clear and reseed? (y/N): ")
            if response.lower() != 'y':
                print("Seeding cancelled.")
                return

            # Clear existing data
            print("\nClearing existing data...")
            db.query(SyncLog).delete()
            db.query(Workflow).delete()
            db.query(Lead).delete()
            db.commit()
            print("Data cleared.")

        # Seed data
        print("\n")
        seed_leads(db, count=50)
        seed_workflows(db)
        seed_sync_logs(db, count=15)

        print("\n" + "=" * 50)
        print("Seeding completed successfully!")
        print("=" * 50)

        # Print summary
        print(f"\nSummary:")
        print(f"  - Leads: {db.query(Lead).count()}")
        print(f"  - Workflows: {db.query(Workflow).count()}")
        print(f"  - Sync Logs: {db.query(SyncLog).count()}")

    finally:
        db.close()


if __name__ == "__main__":
    main()
