"""一项检查长什么样：量出来的数、及格线、对应哪条规矩。"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class Check:
    rule: str                 # 规矩编号，例：动01
    name: str                 # 查的是什么
    value: float | None       # 量出来的数
    unit: str = ""
    limit: float | None = None  # 及格线；None 表示只看不判
    better: str = "low"       # low：越小越好；high：越大越好
    scale: float | None = None  # 画进度条时，满格是多少
    note: str = ""            # 没过线时说的话
    where: list = field(default_factory=list)  # 出在哪儿：秒数区间、词

    @property
    def judged(self) -> bool:
        return self.limit is not None and self.value is not None

    @property
    def ok(self) -> bool | None:
        if not self.judged:
            return None
        return self.value <= self.limit if self.better == "low" else self.value >= self.limit

    def dict(self) -> dict:
        return {**asdict(self), "ok": self.ok}
