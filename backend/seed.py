"""Fills an empty database with fictional demo data."""

from datetime import date

from sqlmodel import Session, select

from app.database import create_tables, engine
from app.models import Activity, ActivityKind, Contact, Customer, Opportunity, Stage

# One entry per customer: (customer, contacts, opportunities, activities).
# Contacts: (first name, last name, e-mail).
# Opportunities: (title, value in cents, stage, expected close date).
# Activities: (kind, date, text).
DEMO_DATA = [
    (
        Customer(name="Bäckerei Sonnenkorn", industry="Lebensmittel", city="Augsburg"),
        [("Anna", "Lechner", "anna@sonnenkorn.example")],
        [
            ("Kassensystem", 450_000, Stage.PROPOSAL, date(2027, 1, 15)),
            ("Filial-WLAN", 120_000, Stage.WON, date(2026, 11, 20)),
        ],
        [(ActivityKind.MEETING, date(2026, 11, 12), "Kassensystem vor Ort vorgestellt, Angebot folgt.")],
    ),
    (
        Customer(name="Metallbau Wertach", industry="Handwerk", city="Königsbrunn"),
        [("Jonas", "Fischer", "jonas@wertach.example")],
        [
            ("Wartungsvertrag", 980_000, Stage.NEGOTIATION, date(2026, 12, 18)),
            ("Lagerverwaltung", 1_650_000, Stage.QUALIFICATION, date(2027, 3, 31)),
        ],
        [(ActivityKind.CALL, date(2026, 11, 25), "Vertragsentwurf besprochen, Rückmeldung bis Monatsende.")],
    ),
    (
        Customer(name="Praxis am Lech", industry="Gesundheit", city="Friedberg"),
        [("Mira", "Keller", "mira@praxis-lech.example")],
        [
            ("Terminbuchung online", 320_000, Stage.NEEDS_ANALYSIS, date(2027, 2, 12)),
            ("Praxis-Website", 210_000, Stage.LOST, date(2026, 10, 30)),
        ],
        [(ActivityKind.EMAIL, date(2026, 11, 18), "Fragen zur Terminbuchung per E-Mail beantwortet.")],
    ),
]


def seed() -> None:
    create_tables()
    with Session(engine) as session:
        # Never mix demo data into a database that is already in use.
        if session.exec(select(Customer)).first():
            print("Database already has data, nothing to do.")
            return
        for customer, contacts, opportunities, activities in DEMO_DATA:
            customer.contacts = [
                Contact(first_name=first_name, last_name=last_name, email=email)
                for first_name, last_name, email in contacts
            ]
            customer.opportunities = [
                Opportunity(
                    title=title,
                    value_cents=value_cents,
                    stage=stage,
                    expected_close_date=close_date,
                )
                for title, value_cents, stage, close_date in opportunities
            ]
            customer.activities = [
                Activity(kind=kind, occurred_on=occurred_on, text=text)
                for kind, occurred_on, text in activities
            ]
            # Adding the customer also stores its contacts, opportunities and activities.
            session.add(customer)
        session.commit()
    print("Demo data created.")


if __name__ == "__main__":
    seed()
