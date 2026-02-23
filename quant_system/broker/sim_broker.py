from quant_system.utils.models import Order


class SimBroker:
    """模拟券商接口（实盘时替换为QMT/miniQMT适配器）。"""

    def place_order(self, order: Order) -> str:
        print(f"[BROKER] {order.action} {order.symbol} {order.volume}@{order.price:.3f} reason={order.reason}")
        return "SIM-ORDER-ID"
