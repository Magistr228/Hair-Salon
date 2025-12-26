from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from . import models, schemas
from datetime import date

async def get_appointments(db: AsyncSession, skip: int = 0, limit: int = 100):
    result = await db.execute(
        select(models.Appointment)
        .order_by(models.Appointment.appointment_date, models.Appointment.appointment_time)
        .offset(skip)
        .limit(limit)
    )
    return result.scalars().all()

async def get_appointment(db: AsyncSession, appointment_id: int):
    result = await db.execute(
        select(models.Appointment).where(models.Appointment.id == appointment_id)
    )
    return result.scalar_one_or_none()

async def create_appointment(db: AsyncSession, appointment: schemas.AppointmentCreate):
    db_appointment = models.Appointment(**appointment.model_dump())
    db.add(db_appointment)
    await db.commit()
    await db.refresh(db_appointment)
    return db_appointment

async def delete_appointment(db: AsyncSession, appointment_id: int):
    result = await db.execute(
        delete(models.Appointment).where(models.Appointment.id == appointment_id)
    )
    await db.commit()
    return result.rowcount > 0

async def reschedule_appointment(
    db: AsyncSession,
    appointment_id: int,
    new_date: date
):
    appointment = await get_appointment(db, appointment_id)
    if appointment:
        appointment.appointment_date = new_date
        await db.commit()
        await db.refresh(appointment)
    return appointment