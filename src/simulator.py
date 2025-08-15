import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Tuple

class TradingSimulator:
    """トレードシミュレーションを実行するクラス"""
    
    def __init__(self, initial_capital: float, trade_amount: Optional[float] = None,
                 trade_percentage: Optional[float] = None, stop_loss_pct: float = 0.05,
                 take_profit_pct: float = 0.10, fee_rate: float = 0.00075):
        """
        Args:
            initial_capital: 初期資金
            trade_amount: 固定取引額
            trade_percentage: 資金に対する取引割合
            stop_loss_pct: ロスカット率
            take_profit_pct: テイクプロフィット率
            fee_rate: 取引手数料率
        """
        self.initial_capital = initial_capital
        self.trade_amount = trade_amount
        self.trade_percentage = trade_percentage
        self.stop_loss_pct = stop_loss_pct
        self.take_profit_pct = take_profit_pct
        self.fee_rate = fee_rate
        
        # シミュレーション状態
        self.reset_simulation()
    
    def reset_simulation(self):
        """シミュレーション状態をリセット"""
        self.current_capital = self.initial_capital
        self.current_position = 0  # 保有量
        self.current_position_price = 0  # 取得価格
        self.total_trades = 0
        self.winning_trades = 0
        self.losing_trades = 0
        self.total_profit = 0
        self.total_loss = 0
        self.equity_curve = []
        self.trades = []
        self.max_equity = self.initial_capital
        self.max_drawdown = 0
    
    def calculate_trade_amount(self) -> float:
        """取引額を計算"""
        if self.trade_amount is not None:
            return min(self.trade_amount, self.current_capital * 0.95)  # 95%まで
        elif self.trade_percentage is not None:
            return self.current_capital * (self.trade_percentage / 100)
        else:
            return self.current_capital * 0.1  # デフォルト10%
    
    def execute_buy(self, price: float, timestamp: pd.Timestamp, reason: str = "Signal") -> bool:
        """買い注文を実行"""
        if self.current_position > 0:
            return False  # 既にポジションを持っている
        
        trade_amount = self.calculate_trade_amount()
        if trade_amount < 10:  # 最小取引額
            return False
        
        # 手数料を考慮した取引額
        fee = trade_amount * self.fee_rate
        net_amount = trade_amount - fee
        
        if net_amount <= 0:
            return False
        
        # ポジションを開く
        self.current_position = net_amount / price
        self.current_position_price = price
        self.current_capital -= trade_amount
        
        # 取引記録
        trade = {
            'timestamp': timestamp,
            'type': 'BUY',
            'price': price,
            'amount': self.current_position,
            'value': trade_amount,
            'fee': fee,
            'reason': reason,
            'pnl': 0,
            'equity': self.get_current_equity(price)
        }
        self.trades.append(trade)
        self.total_trades += 1
        
        return True
    
    def execute_sell(self, price: float, timestamp: pd.Timestamp, reason: str = "Signal") -> bool:
        """売り注文を実行"""
        if self.current_position <= 0:
            return False  # ポジションを持っていない
        
        # ポジションを閉じる
        sell_value = self.current_position * price
        fee = sell_value * self.fee_rate
        net_value = sell_value - fee
        
        # 損益計算
        buy_value = self.current_position * self.current_position_price
        pnl = net_value - buy_value
        
        # 資金更新
        self.current_capital += net_value
        
        # 統計更新
        if pnl > 0:
            self.winning_trades += 1
            self.total_profit += pnl
        else:
            self.losing_trades += 1
            self.total_loss += abs(pnl)
        
        # 取引記録
        trade = {
            'timestamp': timestamp,
            'type': 'SELL',
            'price': price,
            'amount': self.current_position,
            'value': sell_value,
            'fee': fee,
            'reason': reason,
            'pnl': pnl,
            'equity': self.current_capital
        }
        self.trades.append(trade)
        self.total_trades += 1
        
        # ポジションクリア
        self.current_position = 0
        self.current_position_price = 0
        
        return True
    
    def check_stop_loss_take_profit(self, current_price: float, timestamp: pd.Timestamp) -> bool:
        """ストップロス・テイクプロフィットをチェック"""
        if self.current_position <= 0:
            return False
        
        current_return = (current_price - self.current_position_price) / self.current_position_price
        
        # ストップロス
        if current_return <= -self.stop_loss_pct:
            return self.execute_sell(current_price, timestamp, "Stop Loss")
        
        # テイクプロフィット
        if current_return >= self.take_profit_pct:
            return self.execute_sell(current_price, timestamp, "Take Profit")
        
        return False
    
    def get_current_equity(self, current_price: float) -> float:
        """現在の総資産額を計算"""
        position_value = self.current_position * current_price if self.current_position > 0 else 0
        return self.current_capital + position_value
    
    def update_equity_curve(self, current_price: float, timestamp: pd.Timestamp):
        """資産曲線を更新"""
        current_equity = self.get_current_equity(current_price)
        self.equity_curve.append({
            'timestamp': timestamp,
            'equity': current_equity
        })
        
        # 最大資産額とドローダウンを更新
        if current_equity > self.max_equity:
            self.max_equity = current_equity
        
        drawdown = (self.max_equity - current_equity) / self.max_equity
        if drawdown > self.max_drawdown:
            self.max_drawdown = drawdown
    
    def run_simulation(self, data: pd.DataFrame, strategy=None, **strategy_params) -> Dict:
        """シミュレーションを実行"""
        self.reset_simulation()
        
        # 戦略が指定された場合はそれを使用、そうでなければデフォルトのハイブリッド戦略
        if strategy is not None:
            data_with_signals = strategy.generate_signals(data, **strategy_params)
        else:
            # 後方互換性のためのデフォルト動作
            from indicators import TechnicalIndicators
            indicators = TechnicalIndicators()
            short_ma_period = strategy_params.get('short_ma_period', 10)
            long_ma_period = strategy_params.get('long_ma_period', 30)
            rsi_buy_threshold = strategy_params.get('rsi_buy_threshold', 30)
            rsi_sell_threshold = strategy_params.get('rsi_sell_threshold', 70)
            
            data_with_signals = indicators.generate_signals(
                data, short_ma_period, long_ma_period, 14,
                rsi_buy_threshold, rsi_sell_threshold
            )
        
        # シミュレーション実行
        for i, (timestamp, row) in enumerate(data_with_signals.iterrows()):
            current_price = row['close']
            
            # ストップロス・テイクプロフィットチェック
            self.check_stop_loss_take_profit(current_price, timestamp)
            
            # 買いシグナル
            if row['buy_signal'] == 1:
                self.execute_buy(current_price, timestamp, "Buy Signal")
            
            # 売りシグナル
            elif row['sell_signal'] == 1:
                self.execute_sell(current_price, timestamp, "Sell Signal")
            
            # 資産曲線更新
            self.update_equity_curve(current_price, timestamp)
        
        # 最終ポジションがある場合は決済
        if self.current_position > 0:
            final_price = data_with_signals['close'].iloc[-1]
            final_timestamp = data_with_signals.index[-1]
            self.execute_sell(final_price, final_timestamp, "Final Close")
        
        # 結果を返す
        return self.get_results(data_with_signals)
    
    def get_results(self, data_with_signals: pd.DataFrame) -> Dict:
        """シミュレーション結果を取得"""
        equity_df = pd.DataFrame(self.equity_curve)
        equity_df.set_index('timestamp', inplace=True)
        
        final_equity = self.current_capital
        total_return = (final_equity - self.initial_capital) / self.initial_capital * 100
        
        win_rate = (self.winning_trades / max(self.total_trades, 1)) * 100
        profit_factor = self.total_profit / max(self.total_loss, 1) if self.total_loss > 0 else float('inf')
        
        # シグナル情報を抽出
        signals = self.extract_signals(data_with_signals)
        
        return {
            'initial_capital': self.initial_capital,
            'final_capital': final_equity,
            'total_return': total_return,
            'total_trades': self.total_trades,
            'winning_trades': self.winning_trades,
            'losing_trades': self.losing_trades,
            'win_rate': win_rate,
            'total_profit': self.total_profit,
            'total_loss': self.total_loss,
            'profit_factor': profit_factor,
            'max_drawdown': self.max_drawdown * 100,
            'equity_curve': equity_df['equity'],
            'trades': self.trades,
            'signals': signals
        }
    
    def extract_signals(self, data: pd.DataFrame) -> Dict:
        """シグナル情報を抽出"""
        buy_signals = data[data['buy_signal'] == 1].copy()
        sell_signals = data[data['sell_signal'] == 1].copy()
        
        return {
            'buy_signals': {
                'timestamps': buy_signals.index.tolist(),
                'prices': buy_signals['close'].tolist()
            },
            'sell_signals': {
                'timestamps': sell_signals.index.tolist(),
                'prices': sell_signals['close'].tolist()
            }
        }
    
    def optimize_parameters(self, data: pd.DataFrame, parameter_ranges: Dict) -> Dict:
        """パラメータ最適化（将来の拡張用）"""
        best_params = None
        best_performance = -float('inf')
        results = []
        
        # パラメータグリッドを生成
        param_combinations = self._generate_parameter_combinations(parameter_ranges)
        
        for params in param_combinations:
            # シミュレーション実行
            result = self.run_simulation(
                data, 
                params['short_ma'], 
                params['long_ma'],
                params['rsi_buy'], 
                params['rsi_sell']
            )
            
            # パフォーマンス評価（総リターンで評価）
            performance = result['total_return']
            results.append({
                'params': params,
                'performance': performance,
                'result': result
            })
            
            if performance > best_performance:
                best_performance = performance
                best_params = params
        
        return {
            'best_params': best_params,
            'best_performance': best_performance,
            'all_results': results
        }
    
    def _generate_parameter_combinations(self, parameter_ranges: Dict) -> List[Dict]:
        """パラメータ組み合わせを生成"""
        from itertools import product
        
        keys = parameter_ranges.keys()
        values = parameter_ranges.values()
        
        combinations = []
        for combination in product(*values):
            param_dict = dict(zip(keys, combination))
            combinations.append(param_dict)
        
        return combinations
