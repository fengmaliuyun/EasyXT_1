from dataclasses import dataclass
from typing import Dict, Tuple

from quant_system.config.settings import RiskConfig
from quant_system.data.data_feed import MarketSnapshot
from quant_system.utils.models import Signal


@dataclass
class PortfolioState:
    """风控输入：账户状态快照。"""

    equity: float
    cash: float
    daily_pnl: float
    positions: Dict[str, int]
    position_value: Dict[str, float]


class RiskEngine:
    """统一风险闸门（Fail-Close）。

    设计原则：
    - 任一规则不通过 => 拒绝交易
    - 返回 bool + reason，确保可观测和可审计
    """

    def __init__(self, config: RiskConfig):
        self.config = config

    def validate(self, signal: Signal, snapshot: MarketSnapshot, state: PortfolioState) -> Tuple[bool, str]:
        """按顺序执行核心风控规则。"""
        # 1) 紧急停机优先级最高
        if self.config.kill_switch:
            return False, "Kill Switch 已开启"

        # 2) 日亏阈值控制：防止当日持续扩大损失
        if abs(state.daily_pnl) / max(state.equity, 1) >= self.config.max_daily_loss_ratio and state.daily_pnl < 0:
            return False, "触发日亏损限制"

        # 3) 异常价格过滤：避免脏数据/闪崩异常时误下单
        deviation = abs(snapshot.last_price - snapshot.pre_close) / max(snapshot.pre_close, 1e-9)
        if deviation > self.config.max_deviation_ratio:
            return False, "异常价格波动过滤"

        # 4) 滑点控制：通过买一卖一价差近似估计
        slip_bp = abs(snapshot.ask1 - snapshot.bid1) / max(snapshot.last_price, 1e-9) * 10_000
        if slip_bp > self.config.max_slippage_bp:
            return False, "滑点超限"

        # 5) 总仓位限制：限制组合整体风险暴露
        new_trade_value = signal.price * signal.volume
        total_pos = sum(state.position_value.values())
        if (total_pos + new_trade_value) / max(state.equity, 1) > self.config.max_total_position_ratio:
            return False, "超过最大总仓位"

        # 6) 单股仓位限制：防止个股集中度过高
        single = state.position_value.get(signal.symbol, 0.0) + new_trade_value
        if single / max(state.equity, 1) > self.config.max_single_position_ratio:
            return False, "超过单股仓位限制"

        return True, "风控通过"
