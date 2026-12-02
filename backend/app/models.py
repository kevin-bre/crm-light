from datetime import date
from enum import Enum

from pydantic import field_validator
from sqlmodel import Field, Relationship, SQLModel


class Stage(str, Enum):
    QUALIFICATION = "qualification"
    NEEDS_ANALYSIS = "needs_analysis"
    PROPOSAL = "proposal"
    NEGOTIATION = "negotiation"
    WON = "won"
    LOST = "lost"


CLOSED_STAGES = {Stage.WON, Stage.LOST}

# Win probability per stage in whole percent, used for the weighted forecast.
STAGE_PROBABILITY: dict[Stage, int] = {
    Stage.QUALIFICATION: 10,
    Stage.NEEDS_ANALYSIS: 30,
    Stage.PROPOSAL: 60,
    Stage.NEGOTIATION: 80,
    Stage.WON: 100,
    Stage.LOST: 0,
}


class CustomerBase(SQLModel):
    name: str = Field(min_length=1, max_length=200, index=True)
    industry: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=100)

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be blank")
        return value


class Customer(CustomerBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    # Deleting a customer also deletes everything that belongs to it.
    contacts: list["Contact"] = Relationship(
        back_populates="customer", cascade_delete=True
    )
    opportunities: list["Opportunity"] = Relationship(
        back_populates="customer", cascade_delete=True
    )
    activities: list["Activity"] = Relationship(
        back_populates="customer", cascade_delete=True
    )


class CustomerRead(CustomerBase):
    id: int


class CustomerListItem(CustomerRead):
    open_count: int
    open_total_cents: int


class ContactBase(SQLModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=50)


class Contact(ContactBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    customer_id: int = Field(foreign_key="customer.id", index=True, ondelete="CASCADE")
    customer: Customer = Relationship(back_populates="contacts")


class ContactRead(ContactBase):
    id: int
    customer_id: int


class OpportunityBase(SQLModel):
    title: str = Field(min_length=1, max_length=200)
    # Money is stored as whole cents so that sums never hit float rounding errors.
    value_cents: int = Field(ge=0)
    stage: Stage = Field(default=Stage.QUALIFICATION, index=True)
    expected_close_date: date


class Opportunity(OpportunityBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    customer_id: int = Field(foreign_key="customer.id", index=True, ondelete="CASCADE")
    customer: Customer = Relationship(back_populates="opportunities")


class OpportunityCreate(OpportunityBase):
    customer_id: int


class OpportunityRead(OpportunityBase):
    id: int
    customer_id: int
    customer_name: str


class ActivityKind(str, Enum):
    CALL = "call"
    MEETING = "meeting"
    EMAIL = "email"
    NOTE = "note"


class ActivityBase(SQLModel):
    kind: ActivityKind = ActivityKind.NOTE
    occurred_on: date
    text: str = Field(min_length=1, max_length=1000)

    @field_validator("text")
    @classmethod
    def text_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be blank")
        return value


class Activity(ActivityBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    customer_id: int = Field(foreign_key="customer.id", index=True, ondelete="CASCADE")
    customer: Customer = Relationship(back_populates="activities")


class ActivityRead(ActivityBase):
    id: int
    customer_id: int


class StageUpdate(SQLModel):
    stage: Stage


class StageSummary(SQLModel):
    stage: Stage
    probability: int
    count: int
    total_cents: int
    weighted_cents: int


class PipelineSummary(SQLModel):
    stages: list[StageSummary]
    open_total_cents: int
    forecast_cents: int
