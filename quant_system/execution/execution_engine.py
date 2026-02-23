from datetime import datetime

from quant_system.broker.sim_broker import SimBroker
from quant_system.config.settings import RuntimeConfig
from quant_system.utils.models import Order, Signal


class ExecutionEngine:
    """执行引擎：负责把 Signal 映射为标准 Order。

    注意：
    - 执行引擎不做策略判定；
    - 仅处理订单构造与路由；
    - 默认认为调用前已通过风控。
    """

    def __init__(self, broker: SimBroker, runtime: RuntimeConfig):
        self.broker = broker
        self.runtime = runtime

    def execute(self, signal: Signal, reason: str = "risk_pass") -> str:
        """将信号转成订单并投递到券商适配层。"""
        order = Order(
            symbol=signal.symbol,
            action=signal.action,
            price=signal.price,
            volume=signal.volume,
            account_id=self.runtime.account_id,
            reason=reason,
            timestamp=datetime.now(),
        )
        return self.broker.place_order(order)
