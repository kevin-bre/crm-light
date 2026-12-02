from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Response
from sqlalchemy import func
from sqlmodel import Session, col, select

from app.database import create_tables, get_session
from app.models import (
    CLOSED_STAGES,
    STAGE_PROBABILITY,
    Activity,
    ActivityBase,
    ActivityRead,
    Contact,
    ContactBase,
    ContactRead,
    Customer,
    CustomerBase,
    CustomerListItem,
    CustomerRead,
    Opportunity,
    OpportunityCreate,
    OpportunityRead,
    PipelineSummary,
    Stage,
    StageSummary,
    StageUpdate,
)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    # Runs once when the server starts: makes sure all tables exist.
    create_tables()
    yield


app = FastAPI(title="CRM Light", lifespan=lifespan)
# All routes start with /api, which the frontend proxy forwards to this server.
api = APIRouter(prefix="/api")
# Declaring a parameter with this type makes FastAPI pass in a database session.
SessionDep = Annotated[Session, Depends(get_session)]
# Optional free-text search, sent by the frontend as ?q=...
SearchQuery = Annotated[str, Query(alias="q")]


def get_or_404(session: Session, model, item_id: int):
    """Loads one row by id or answers the request with 404 Not Found."""
    item = session.get(model, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail=f"{model.__name__} not found")
    return item


def save(session: Session, item):
    """Stores a new or changed row and reloads it, e.g. to get the generated id."""
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


def to_opportunity_read(opportunity: Opportunity) -> OpportunityRead:
    """Adds the customer name, so lists and the board need no extra request."""
    return OpportunityRead(
        **opportunity.model_dump(), customer_name=opportunity.customer.name
    )


# Customers


@api.get("/customers", response_model=list[CustomerListItem])
def list_customers(session: SessionDep, search: SearchQuery = ""):
    query = select(Customer).order_by(Customer.name)
    if search:
        # icontains: matches anywhere in the text and ignores upper/lower case.
        query = query.where(
            col(Customer.name).icontains(search)
            | col(Customer.industry).icontains(search)
            | col(Customer.city).icontains(search)
        )
    customers = session.exec(query).all()

    # Number and value of open opportunities per customer, in one query.
    open_rows = session.exec(
        select(Opportunity.customer_id, func.count(), func.sum(Opportunity.value_cents))
        .where(col(Opportunity.stage).not_in(CLOSED_STAGES))
        .group_by(Opportunity.customer_id)
    ).all()
    open_by_customer = {
        customer_id: (count, total) for customer_id, count, total in open_rows
    }

    customer_items = []
    for customer in customers:
        # Customers without open opportunities do not appear in the query result.
        count, total = open_by_customer.get(customer.id, (0, 0))
        customer_items.append(
            CustomerListItem(**customer.model_dump(), open_count=count, open_total_cents=total)
        )
    return customer_items


@api.post("/customers", response_model=CustomerRead, status_code=201)
def create_customer(data: CustomerBase, session: SessionDep):
    return save(session, Customer.model_validate(data))


@api.get("/customers/{customer_id}", response_model=CustomerRead)
def get_customer(customer_id: int, session: SessionDep):
    return get_or_404(session, Customer, customer_id)


@api.put("/customers/{customer_id}", response_model=CustomerRead)
def update_customer(customer_id: int, data: CustomerBase, session: SessionDep):
    customer = get_or_404(session, Customer, customer_id)
    # Copies every field from the request onto the stored customer.
    customer.sqlmodel_update(data.model_dump())
    return save(session, customer)


@api.delete("/customers/{customer_id}", status_code=204)
def delete_customer(customer_id: int, session: SessionDep):
    session.delete(get_or_404(session, Customer, customer_id))
    session.commit()
    return Response(status_code=204)


# Contacts


@api.get("/customers/{customer_id}/contacts", response_model=list[ContactRead])
def list_contacts(customer_id: int, session: SessionDep):
    return get_or_404(session, Customer, customer_id).contacts


@api.post(
    "/customers/{customer_id}/contacts", response_model=ContactRead, status_code=201
)
def create_contact(customer_id: int, data: ContactBase, session: SessionDep):
    get_or_404(session, Customer, customer_id)
    # The customer comes from the address, not from the request body.
    contact = Contact.model_validate(data, update={"customer_id": customer_id})
    return save(session, contact)


@api.put("/contacts/{contact_id}", response_model=ContactRead)
def update_contact(contact_id: int, data: ContactBase, session: SessionDep):
    contact = get_or_404(session, Contact, contact_id)
    contact.sqlmodel_update(data.model_dump())
    return save(session, contact)


@api.delete("/contacts/{contact_id}", status_code=204)
def delete_contact(contact_id: int, session: SessionDep):
    session.delete(get_or_404(session, Contact, contact_id))
    session.commit()
    return Response(status_code=204)


# Activities


@api.get("/customers/{customer_id}/activities", response_model=list[ActivityRead])
def list_activities(customer_id: int, session: SessionDep):
    get_or_404(session, Customer, customer_id)
    query = (
        select(Activity)
        .where(Activity.customer_id == customer_id)
        # Newest first; on the same day the most recently added entry wins.
        .order_by(col(Activity.occurred_on).desc(), col(Activity.id).desc())
    )
    return session.exec(query).all()


@api.post(
    "/customers/{customer_id}/activities",
    response_model=ActivityRead,
    status_code=201,
)
def create_activity(customer_id: int, data: ActivityBase, session: SessionDep):
    get_or_404(session, Customer, customer_id)
    activity = Activity.model_validate(data, update={"customer_id": customer_id})
    return save(session, activity)


@api.delete("/activities/{activity_id}", status_code=204)
def delete_activity(activity_id: int, session: SessionDep):
    session.delete(get_or_404(session, Activity, activity_id))
    session.commit()
    return Response(status_code=204)


# Opportunities


@api.get("/opportunities", response_model=list[OpportunityRead])
def list_opportunities(
    session: SessionDep,
    search: SearchQuery = "",
    stage: Stage | None = None,
    customer_id: int | None = None,
):
    # The join makes the customer name searchable as well.
    query = (
        select(Opportunity).join(Customer).order_by(Opportunity.expected_close_date)
    )
    if search:
        query = query.where(
            col(Opportunity.title).icontains(search)
            | col(Customer.name).icontains(search)
        )
    if stage:
        query = query.where(Opportunity.stage == stage)
    if customer_id:
        query = query.where(Opportunity.customer_id == customer_id)
    return [to_opportunity_read(opportunity) for opportunity in session.exec(query).all()]


@api.post("/opportunities", response_model=OpportunityRead, status_code=201)
def create_opportunity(data: OpportunityCreate, session: SessionDep):
    get_or_404(session, Customer, data.customer_id)
    return to_opportunity_read(save(session, Opportunity.model_validate(data)))


@api.put("/opportunities/{opportunity_id}", response_model=OpportunityRead)
def update_opportunity(
    opportunity_id: int, data: OpportunityCreate, session: SessionDep
):
    opportunity = get_or_404(session, Opportunity, opportunity_id)
    get_or_404(session, Customer, data.customer_id)
    opportunity.sqlmodel_update(data.model_dump())
    return to_opportunity_read(save(session, opportunity))


@api.patch("/opportunities/{opportunity_id}/stage", response_model=OpportunityRead)
def change_stage(opportunity_id: int, data: StageUpdate, session: SessionDep):
    opportunity = get_or_404(session, Opportunity, opportunity_id)
    opportunity.stage = data.stage
    return to_opportunity_read(save(session, opportunity))


@api.delete("/opportunities/{opportunity_id}", status_code=204)
def delete_opportunity(opportunity_id: int, session: SessionDep):
    session.delete(get_or_404(session, Opportunity, opportunity_id))
    session.commit()
    return Response(status_code=204)


# Pipeline


@api.get("/pipeline", response_model=PipelineSummary)
def get_pipeline(session: SessionDep, customer_id: int | None = None):
    # One query: number and total value of opportunities per stage.
    query = select(
        Opportunity.stage,
        func.count(),
        func.sum(Opportunity.value_cents),
    ).group_by(Opportunity.stage)
    # Optional: only one customer's opportunities, so the figures match a filtered board.
    if customer_id:
        query = query.where(Opportunity.customer_id == customer_id)
    stage_rows = session.exec(query).all()
    totals_by_stage = {stage: (count, total) for stage, count, total in stage_rows}

    stages = []
    # Loop over all six stages, so empty stages still appear (with zero).
    for stage in Stage:
        count, total = totals_by_stage.get(stage, (0, 0))
        probability = STAGE_PROBABILITY[stage]
        stages.append(
            StageSummary(
                stage=stage,
                probability=probability,
                count=count,
                total_cents=total,
                # Integer division keeps the result in whole cents.
                weighted_cents=total * probability // 100,
            )
        )

    return PipelineSummary(
        stages=stages,
        # Open pipeline: unweighted value of all stages except won and lost.
        open_total_cents=sum(
            summary.total_cents
            for summary in stages
            if summary.stage not in CLOSED_STAGES
        ),
        # Forecast: weighted value of all stages, won deals count fully.
        forecast_cents=sum(summary.weighted_cents for summary in stages),
    )


app.include_router(api)
