import random
from sqlalchemy.orm import Session
from sqlalchemy import func
from . import models


class LeadDistributor:
    def __init__(self, db: Session):
        self.db = db

    def get_lead(self, external_id: str, phone: str = None, email: str = None, name: str = None) -> models.Lead:
        """Найти или создать лида"""
        lead = self.db.query(models.Lead).filter(
            models.Lead.external_id == external_id
        ).first()

        if not lead:
            # Если лид не найден по external_id, проверяем по телефону или email
            if phone:
                lead = self.db.query(models.Lead).filter(
                    models.Lead.phone == phone
                ).first()

            if not lead and email:
                lead = self.db.query(models.Lead).filter(
                    models.Lead.email == email
                ).first()

        if not lead:
            # Создаем нового лида
            lead = models.Lead(
                external_id=external_id,
                phone=phone,
                email=email,
                name=name
            )
            self.db.add(lead)
            self.db.commit()
            self.db.refresh(lead)

        return lead

    def get_available_operators(self, source_id: int):
        """Получить доступных операторов для источника"""
        # Получаем операторов с весами для данного источника
        operators_with_weights = self.db.query(
            models.Operator,
            models.OperatorSourceWeight.weight
        ).join(
            models.OperatorSourceWeight,
            models.Operator.id == models.OperatorSourceWeight.operator_id
        ).filter(
            models.OperatorSourceWeight.source_id == source_id,
            models.Operator.is_active == True
        ).all()

        available_operators = []

        for operator, weight in operators_with_weights:
            # Считаем текущую нагрузку оператора (количество активных обращений)
            current_load = self.db.query(func.count(models.Contact.id)).filter(
                models.Contact.operator_id == operator.id,
                models.Contact.status.in_(["new", "in_progress"])
            ).scalar()

            # Проверяем, не превышен ли лимит
            if current_load < operator.max_load:
                available_operators.append({
                    "operator": operator,
                    "weight": weight,
                    "current_load": current_load
                })

        return available_operators

    def select_operator(self, available_operators):
        """Выбрать оператора по весам"""
        if not available_operators:
            return None

        # Взвешенный случайный выбор
        total_weight = sum(op["weight"] for op in available_operators)
        if total_weight == 0:
            return available_operators[0]["operator"]

        # Создаем список для взвешенного выбора
        weighted_list = []
        for op in available_operators:
            weighted_list.extend([op["operator"]] * op["weight"])

        # Случайный выбор с учетом весов
        return random.choice(weighted_list)

    def distribute_contact(self, contact_data: dict):
        """Распределить новое обращение"""
        # Находим источник
        source = self.db.query(models.Source).filter(
            models.Source.bot_id == contact_data["source_bot_id"]
        ).first()

        if not source:
            raise ValueError(f"Источник с bot_id={contact_data['source_bot_id']} не найден")

        # Находим или создаем лида
        lead = self.get_lead(
            external_id=contact_data["lead_external_id"],
            phone=contact_data.get("phone"),
            email=contact_data.get("email"),
            name=contact_data.get("name")
        )

        # Получаем доступных операторов
        available_operators = self.get_available_operators(source.id)

        # Выбираем оператора
        operator = self.select_operator(available_operators)

        # Создаем обращение
        contact = models.Contact(
            lead_id=lead.id,
            source_id=source.id,
            operator_id=operator.id if operator else None,
            message=contact_data.get("message"),
            status="new",
            assigned_at=func.now() if operator else None
        )

        self.db.add(contact)
        self.db.commit()
        self.db.refresh(contact)

        return contact, operator