from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, date, datetime

from mini_store.utils import today

from .contract import ContractKind


@dataclass(slots=True)
class DailyContract:
    kind: ContractKind
    target: int
    progress: int = 0
    last_update_date: date = field(default_factory=today)
    completed: bool = False

    @property
    def text(self) -> str:
        return self.kind.value.text.format(target=self.target)

    @property
    def reward(self) -> int:
        return self.target * self.kind.value.reward_base

    def update_progress(self, kind: ContractKind, amount: int = 1) -> bool:
        if kind is not self.kind or self.completed:
            return False

        self.progress = min(self.progress + amount, self.target)
        return True

    def to_dict(self) -> dict:
        return {
            'kind': self.kind.name,
            'target': self.target,
            'progress': self.progress,
            'last_update_date': self.last_update_date.isoformat(),
            'completed': self.completed,
        }

    @classmethod
    def from_dict(cls, data: dict) -> DailyContract:
        kind = data['kind']

        if isinstance(kind, str):
            kind = ContractKind[kind]

        last_update_date = data['last_update_date']

        if isinstance(last_update_date, str):
            last_update_date = date.fromisoformat(last_update_date)

        return cls(
            kind=kind,
            target=data['target'],
            progress=data.get('progress', 0),
            last_update_date=last_update_date,
            completed=data.get('completed', False),
        )


@dataclass(slots=True)
class DailyContext:
    contract: DailyContract | None = None
    discount_item_id: int | None = None
    discount_expires_at: datetime | None = None

    def update_contract_progress(self, kind: ContractKind, amount: int = 1) -> bool:
        """Syntax sugar for:
        ```py
        if (contract := self._ctx.daily.contract) is not None:
            contract.update_progress(kind, amount)
        ```
        """
        if self.contract is None:
            return False
        return self.contract.update_progress(kind, amount)

    def to_dict(self) -> dict:
        return {
            'contract': self.contract.to_dict() if self.contract is not None else None,
            'discount_item_id': self.discount_item_id,
            'discount_expires_at': (
                self.discount_expires_at.isoformat()
                if self.discount_expires_at is not None
                else None
            ),
        }

    @classmethod
    def from_dict(cls, data: dict) -> DailyContext:
        contract = data.get('contract')
        expires_at = data.get('discount_expires_at')

        if expires_at is not None:
            expires_at = datetime.fromisoformat(expires_at)

            if expires_at.tzinfo is None:
                expires_at = expires_at.replace(tzinfo=UTC)
            else:
                expires_at = expires_at.astimezone(UTC)

        return cls(
            contract=DailyContract.from_dict(contract) if contract is not None else None,
            discount_item_id=data.get('discount_item_id'),
            discount_expires_at=expires_at,
        )
