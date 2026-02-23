from dataclasses import dataclass


@dataclass
class RiskConfig:
    max_total_position_ratio: float = 0.8
    max_single_position_ratio: float = 0.2
    max_daily_loss_ratio: float = 0.03
    max_slippage_bp: int = 30
    max_deviation_ratio: float = 0.03
    kill_switch: bool = False


@dataclass
class RuntimeConfig:
    account_id: str = "SIM_ACCOUNT"
    initial_cash: float = 1_000_000
    benchmark: str = "000300.SH"
