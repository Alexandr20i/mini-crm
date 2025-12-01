from sqlalchemy.orm import Session
from sqlalchemy import func
from . import models, schemas


def get_operator(db: Session, operator_id: int):
    return db.query(models.Operator).filter(models.Operator.id == operator_id).first()


def get_operators(db: Session, skip: int = 0, limit: int = 100):
    operators = db.query(models.Operator).offset(skip).limit(limit).all()

    # Добавляем информацию о текущей нагрузке
    result = []
    for operator in operators:
        operator_dict = {**operator.__dict__}
        current_load = db.query(func.count(models.Contact.id)).filter(
            models.Contact.operator_id == operator.id,
            models.Contact.status.in_(["new", "in_progress"])
        ).scalar()
        operator_dict["current_load"] = current_load
        result.append(operator_dict)

    return result


def create_operator(db: Session, operator: schemas.OperatorCreate):
    db_operator = models.Operator(**operator.dict())
    db.add(db_operator)
    db.commit()
    db.refresh(db_operator)
    return db_operator


def update_operator(db: Session, operator_id: int, operator_update: schemas.OperatorUpdate):
    db_operator = get_operator(db, operator_id)
    if not db_operator:
        return None

    update_data = operator_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_operator, field, value)

    db.commit()
    db.refresh(db_operator)
    return db_operator


def delete_operator(db: Session, operator_id: int):
    db_operator = get_operator(db, operator_id)
    if db_operator:
        db.delete(db_operator)
        db.commit()
    return db_operator


def get_source(db: Session, source_id: int):
    return db.query(models.Source).filter(models.Source.id == source_id).first()


def get_source_by_bot_id(db: Session, bot_id: str):
    return db.query(models.Source).filter(models.Source.bot_id == bot_id).first()


def get_sources(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Source).offset(skip).limit(limit).all()


def create_source(db: Session, source: schemas.SourceCreate):
    db_source = models.Source(**source.dict())
    db.add(db_source)
    db.commit()
    db.refresh(db_source)
    return db_source


def set_operator_weights(db: Session, source_id: int, weights: list):
    # Удаляем старые веса
    db.query(models.OperatorSourceWeight).filter(
        models.OperatorSourceWeight.source_id == source_id
    ).delete()

    # Добавляем новые веса
    for weight_data in weights:
        db_weight = models.OperatorSourceWeight(**weight_data.dict())
        db.add(db_weight)

    db.commit()
    return True


def get_operator_weights(db: Session, source_id: int):
    return db.query(models.OperatorSourceWeight).filter(
        models.OperatorSourceWeight.source_id == source_id
    ).all()


def get_contacts(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Contact).offset(skip).limit(limit).all()


def get_contact_with_details(db: Session, contact_id: int):
    return db.query(models.Contact).filter(models.Contact.id == contact_id).first()


def get_leads(db: Session, skip: int = 0, limit: int = 100):
    leads = db.query(models.Lead).offset(skip).limit(limit).all()

    # Добавляем информацию о количестве обращений
    result = []
    for lead in leads:
        lead_dict = {**lead.__dict__}
        contact_count = db.query(func.count(models.Contact.id)).filter(
            models.Contact.lead_id == lead.id
        ).scalar()
        lead_dict["contact_count"] = contact_count
        result.append(lead_dict)

    return result


def get_lead_contacts(db: Session, lead_id: int):
    return db.query(models.Contact).filter(models.Contact.lead_id == lead_id).all()


def get_distribution_stats(db: Session):
    """Статистика распределения обращений"""
    stats = db.query(
        models.Source.id.label("source_id"),
        models.Source.name.label("source_name"),
        models.Operator.id.label("operator_id"),
        models.Operator.name.label("operator_name"),
        func.count(models.Contact.id).label("contact_count"),
        models.OperatorSourceWeight.weight
    ).join(
        models.Contact, models.Contact.source_id == models.Source.id
    ).join(
        models.Operator, models.Contact.operator_id == models.Operator.id, isouter=True
    ).join(
        models.OperatorSourceWeight,
        (models.OperatorSourceWeight.operator_id == models.Operator.id) &
        (models.OperatorSourceWeight.source_id == models.Source.id),
        isouter=True
    ).group_by(
        models.Source.id,
        models.Operator.id,
        models.OperatorSourceWeight.weight
    ).all()

    return stats