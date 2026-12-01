"""Fills an empty database with fictional demo data."""

from datetime import date

from sqlmodel import Session, select

from app.database import create_tables, engine
from app.models import Activity, ActivityKind, Contact, Customer, Opportunity, Stage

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
        if session.exec(select(Customer)).first():
            print("Database already has data, nothing to do.")
            return
        for customer, contacts, opportunities, activities in DEMO_DATA:
            customer.contacts = [
                Contact(first_name=first, last_name=last, email=email)
                for first, last, email in contacts
            ]
            customer.opportunities = [
                Opportunity(
                    title=title,
                    value_cents=value,
                    stage=stage,
                    expected_close_date=close_date,
                )
                for title, value, stage, close_date in opportunities
            ]
            customer.activities = [
                Activity(kind=kind, occurred_on=day, text=text)
                for kind, day, text in activities
            ]
            session.add(customer)
        session.commit()
    print("Demo data created.")


if __name__ == "__main__":
    seed()
