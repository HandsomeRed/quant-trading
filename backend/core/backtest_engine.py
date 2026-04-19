"""回测引擎模块

实现交易模拟、绩效指标计算和资金曲线生成。
按照A股交易规则，每笔交易至少买入100股（1手），并扣除手续费。

满足需求: 7.1, 7.2, 7.3, 7.4, 7.5, 7.6, 7.7, 7.8
"""

from typing import List, Dict

from backend.models.schemas import (
    DailyOHLCV,
    TradeSignal,
    SignalType,
    TradeRecord,
    EquityPoint,
    BacktestResult,
)
from backend.core.exceptions import NoDataError


class BacktestEngine:
    """回测引擎

    接收策略信号和历史数据，模拟交易过程，计算绩效指标。
    """

    def run(
        self,
        data: List[DailyOHLCV],
        signals: List[TradeSignal],
        initial_capital: float,
        commission_rate: float = 0.0005,
    ) -> BacktestResult:
        """执行回测模拟交易。

        Args:
            data: 日K线数据列表（按日期升序）
            signals: 买卖信号列表（按日期升序）
            initial_capital: 初始资金
            commission_rate: 手续费率，默认万五

        Returns:
            BacktestResult 回测结果

        Raises:
            NoDataError: 当 data 为空时抛出
        """
        # 无数据场景：抛出 NoDataError（需求 7.7）
        if not data:
            raise NoDataError("本地无该股票数据，请先获取数据")

        # 无信号场景：返回带提示信息的结果（需求 7.6）
        if not signals:
            equity_curve = self._build_equity_curve(data, initial_capital, 0, {})
            return BacktestResult(
                total_return=0.0,
                annual_return=0.0,
                max_drawdown=0.0,
                win_rate=0.0,
                profit_loss_ratio=0.0,
                trade_records=[],
                equity_curve=equity_curve,
                signals=[],
                message="该时间段内策略未产生交易信号",
            )

        # 构建日期->收盘价映射
        price_map: Dict[str, float] = {d.date: d.close for d in data}

        # 模拟交易（需求 7.1, 7.2, 7.8）
        cash = initial_capital
        shares = 0
        holding = False
        buy_date = ""
        buy_price = 0.0
        trade_records: List[TradeRecord] = []

        for signal in signals:
            price = price_map.get(signal.date)
            if price is None:
                continue

            if signal.signal_type == SignalType.BUY and not holding:
                # 买入：计算可买最大手数（100股为1手）
                # 买入金额 = 股数 * 价格 * (1 + 手续费率)
                max_shares = int(cash / (price * (1 + commission_rate)) / 100) * 100
                if max_shares < 100:
                    continue  # 资金不足以买入1手
                cost = max_shares * price
                commission = cost * commission_rate
                cash -= cost + commission
                shares = max_shares
                holding = True
                buy_date = signal.date
                buy_price = price

            elif signal.signal_type == SignalType.SELL and holding:
                # 卖出：卖出全部持仓
                revenue = shares * price
                commission = revenue * commission_rate
                cash += revenue - commission
                # 计算单笔收益率
                buy_cost = shares * buy_price * (1 + commission_rate)
                sell_revenue = revenue - commission
                return_rate = (sell_revenue - buy_cost) / buy_cost

                trade_records.append(
                    TradeRecord(
                        buy_date=buy_date,
                        buy_price=buy_price,
                        sell_date=signal.date,
                        sell_price=price,
                        shares=shares,
                        return_rate=return_rate,
                    )
                )
                shares = 0
                holding = False

        # 构建每日资金曲线（需求 7.5）
        equity_curve = self._build_equity_curve(data, initial_capital, 0, {})
        # 重新计算精确的每日资金曲线
        equity_curve = self._compute_equity_curve(
            data, signals, initial_capital, commission_rate, price_map
        )

        # 计算绩效指标（需求 7.3）
        final_equity = cash + shares * price_map.get(data[-1].date, 0.0)
        total_return = (final_equity - initial_capital) / initial_capital

        # 年化收益率
        num_days = max(
            1,
            (self._date_diff(data[0].date, data[-1].date)),
        )
        if total_return > -1:
            annual_return = (1 + total_return) ** (365 / num_days) - 1
        else:
            annual_return = -1.0

        # 最大回撤
        max_drawdown = self._calc_max_drawdown(equity_curve)

        # 胜率和盈亏比
        win_rate, profit_loss_ratio = self._calc_win_rate_and_plr(trade_records)

        return BacktestResult(
            total_return=total_return,
            annual_return=annual_return,
            max_drawdown=max_drawdown,
            win_rate=win_rate,
            profit_loss_ratio=profit_loss_ratio,
            trade_records=trade_records,
            equity_curve=equity_curve,
            signals=signals,
            message=None,
        )

    def _compute_equity_curve(
        self,
        data: List[DailyOHLCV],
        signals: List[TradeSignal],
        initial_capital: float,
        commission_rate: float,
        price_map: Dict[str, float],
    ) -> List[EquityPoint]:
        """重新模拟交易过程，逐日计算资金曲线。"""
        cash = initial_capital
        shares = 0
        holding = False

        # 构建信号日期映射
        signal_map: Dict[str, SignalType] = {}
        for s in signals:
            signal_map[s.date] = s.signal_type

        equity_curve: List[EquityPoint] = []

        for day in data:
            price = day.close
            sig = signal_map.get(day.date)

            if sig == SignalType.BUY and not holding:
                max_shares = int(cash / (price * (1 + commission_rate)) / 100) * 100
                if max_shares >= 100:
                    cost = max_shares * price
                    commission = cost * commission_rate
                    cash -= cost + commission
                    shares = max_shares
                    holding = True

            elif sig == SignalType.SELL and holding:
                revenue = shares * price
                commission = revenue * commission_rate
                cash += revenue - commission
                shares = 0
                holding = False

            total_assets = cash + shares * price
            equity_curve.append(EquityPoint(date=day.date, equity=total_assets))

        return equity_curve

    def _build_equity_curve(
        self,
        data: List[DailyOHLCV],
        initial_capital: float,
        shares: int,
        price_map: Dict[str, float],
    ) -> List[EquityPoint]:
        """构建无交易时的资金曲线（全部为初始资金）。"""
        return [
            EquityPoint(date=d.date, equity=initial_capital) for d in data
        ]

    @staticmethod
    def _calc_max_drawdown(equity_curve: List[EquityPoint]) -> float:
        """计算最大回撤。

        最大回撤 = 资金曲线中从峰值到谷值的最大跌幅百分比。
        """
        if not equity_curve:
            return 0.0

        peak = equity_curve[0].equity
        max_dd = 0.0

        for point in equity_curve:
            if point.equity > peak:
                peak = point.equity
            drawdown = (peak - point.equity) / peak if peak > 0 else 0.0
            if drawdown > max_dd:
                max_dd = drawdown

        return max_dd

    @staticmethod
    def _calc_win_rate_and_plr(
        trade_records: List[TradeRecord],
    ) -> tuple:
        """计算胜率和盈亏比。

        胜率 = 盈利交易数 / 总交易数
        盈亏比 = 平均盈利 / 平均亏损（无亏损交易时为0）
        """
        if not trade_records:
            return 0.0, 0.0

        profits = []
        losses = []

        for tr in trade_records:
            if tr.return_rate > 0:
                profits.append(tr.return_rate)
            elif tr.return_rate < 0:
                losses.append(abs(tr.return_rate))

        total = len(trade_records)
        win_rate = len(profits) / total if total > 0 else 0.0

        if profits and losses:
            avg_profit = sum(profits) / len(profits)
            avg_loss = sum(losses) / len(losses)
            profit_loss_ratio = avg_profit / avg_loss if avg_loss > 0 else 0.0
        elif profits and not losses:
            profit_loss_ratio = 0.0
        else:
            profit_loss_ratio = 0.0

        return win_rate, profit_loss_ratio

    @staticmethod
    def _date_diff(start_date: str, end_date: str) -> int:
        """计算两个日期之间的天数差。"""
        from datetime import datetime

        fmt = "%Y-%m-%d"
        d1 = datetime.strptime(start_date, fmt)
        d2 = datetime.strptime(end_date, fmt)
        return max(1, (d2 - d1).days)
