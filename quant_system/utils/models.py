from dataclasses import dataclass
from datetime import datetime
from typing import Literal

Action = Literal["BUY", "SELL"]


@dataclass
class Signal:
    """策略输出信号对象（strategy -> signal -> risk -> execution）。"""

    symbol: str
    action: Action
    price: float
    volume: int
    strategy_name: str
    timestamp: datetime


@dataclass
class Order:
    """执行层标准订单对象。"""

    symbol: str
    action: Action
    price: float
    volume: int
    account_id: str
    reason: str
    timestamp: datetime
