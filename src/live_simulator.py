"""
ライブトレーディングシミュレーター（共通）
デモモードとリアルモード両方で使用可能
"""

import pandas as pd
import numpy as np
import time
import threading
import queue
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging

class LiveTradingSimulator:
    """ライブトレーディングシミュレーター"""
    
    def __init__(self, initial_capital: float = 10000, trade_amount: float = 1000):
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        self.trade_amount = trade_amount
        self.positions = {}  # アクティブポジション
        self.trade_history = []
        self.equity_history = []
        self.is_running = False
        self.strategy = None
        self.data_fetcher = None
        
        # リスク管理
        self.max_position_size = 0.1  # 最大ポジションサイズ（資金の10%）
        self.stop_loss_pct = 0.05  # 5%ストップロス
        self.take_profit_pct = 0.10  # 10%テイクプロフィット
        
        # シグナル履歴（重複取引を防ぐため）
        self.signal_history = []
        self.last_signal_time = {}
    
    def set_data_fetcher(self, fetcher):
        """データ取得クラスを設定"""
        self.data_fetcher = fetcher
    
    def set_strategy(self, strategy):
        """取引戦略を設定"""
        self.strategy = strategy
    
    def calculate_position_size(self, price: float) -> float:
        """ポジションサイズを計算"""
        max_amount = self.current_capital * self.max_position_size
        return min(self.trade_amount, max_amount) / price
    
    def execute_buy_order(self, symbol: str, price: float, quantity: float = None) -> Dict:
        """買い注文を実行"""
        if quantity is None:
            quantity = self.calculate_position_size(price)
        
        cost = price * quantity
        fee = cost * 0.001  # 0.1%手数料
        total_cost = cost + fee
        
        if total_cost <= self.current_capital:
            self.current_capital -= total_cost
            
            # ポジションを記録
            position_key = f"{symbol}_LONG"
            position = {
                'symbol': symbol,
                'type': 'LONG',
                'quantity': quantity,
                'entry_price': price,
                'entry_time': datetime.now(),
                'stop_loss': price * (1 - self.stop_loss_pct),
                'take_profit': price * (1 + self.take_profit_pct),
                'fee': fee
            }
            
            # 既存ポジションがある場合は平均化
            if position_key in self.positions:
                existing = self.positions[position_key]
                total_quantity = existing['quantity'] + quantity
                total_cost_existing = existing['entry_price'] * existing['quantity'] + existing['fee']
                avg_price = (total_cost_existing + cost + fee) / total_quantity
                
                self.positions[position_key].update({
                    'quantity': total_quantity,
                    'entry_price': avg_price,
                    'stop_loss': avg_price * (1 - self.stop_loss_pct),
                    'take_profit': avg_price * (1 + self.take_profit_pct),
                    'fee': existing['fee'] + fee
                })
            else:
                self.positions[position_key] = position
            
            trade_record = {
                'timestamp': datetime.now(),
                'symbol': symbol,
                'type': 'BUY',
                'quantity': quantity,
                'price': price,
                'cost': total_cost,
                'fee': fee,
                'balance': self.current_capital
            }
            
            self.trade_history.append(trade_record)
            return trade_record
        
        return None
    
    def execute_sell_order(self, symbol: str, price: float, quantity: float = None) -> Dict:
        """売り注文を実行"""
        position_key = f"{symbol}_LONG"
        
        if position_key in self.positions:
            position = self.positions[position_key]
            sell_quantity = quantity or position['quantity']
            
            # 売却量が保有量を超えないように調整
            sell_quantity = min(sell_quantity, position['quantity'])
            
            revenue = price * sell_quantity
            fee = revenue * 0.001  # 0.1%手数料
            net_revenue = revenue - fee
            
            # 損益計算
            entry_cost = position['entry_price'] * sell_quantity
            profit_loss = net_revenue - entry_cost
            
            self.current_capital += net_revenue
            
            # ポジションを削除またはサイズ減少
            if sell_quantity >= position['quantity']:
                del self.positions[position_key]
            else:
                self.positions[position_key]['quantity'] -= sell_quantity
                # 手数料も比例分配
                fee_ratio = sell_quantity / (position['quantity'] + sell_quantity)
                position['fee'] *= (1 - fee_ratio)
            
            trade_record = {
                'timestamp': datetime.now(),
                'symbol': symbol,
                'type': 'SELL',
                'quantity': sell_quantity,
                'price': price,
                'revenue': net_revenue,
                'fee': fee,
                'profit_loss': profit_loss,
                'balance': self.current_capital
            }
            
            self.trade_history.append(trade_record)
            return trade_record
        
        return None
    
    def check_stop_loss_take_profit(self, symbol: str, current_price: float):
        """ストップロス・テイクプロフィットをチェック"""
        position_key = f"{symbol}_LONG"
        
        if position_key in self.positions:
            position = self.positions[position_key]
            
            # ストップロス
            if current_price <= position['stop_loss']:
                trade = self.execute_sell_order(symbol, current_price)
                if trade:
                    logging.info(f"ストップロス実行: {symbol} @ {current_price}")
                return 'STOP_LOSS'
            
            # テイクプロフィット
            elif current_price >= position['take_profit']:
                trade = self.execute_sell_order(symbol, current_price)
                if trade:
                    logging.info(f"テイクプロフィット実行: {symbol} @ {current_price}")
                return 'TAKE_PROFIT'
        
        return None
    
    def update_equity(self, current_prices: Dict[str, float]):
        """現在の資産価値を更新"""
        total_equity = self.current_capital
        unrealized_pnl = 0
        
        # アクティブポジションの含み損益を計算
        for position_key, position in self.positions.items():
            symbol = position['symbol']
            if symbol in current_prices:
                current_value = current_prices[symbol] * position['quantity']
                entry_value = position['entry_price'] * position['quantity']
                position_pnl = current_value - entry_value
                unrealized_pnl += position_pnl
                total_equity += position_pnl
        
        equity_record = {
            'timestamp': datetime.now(),
            'equity': total_equity,
            'cash': self.current_capital,
            'unrealized_pnl': unrealized_pnl
        }
        
        self.equity_history.append(equity_record)
        
        # 履歴が長くなりすぎないように制限
        if len(self.equity_history) > 1000:
            self.equity_history = self.equity_history[-500:]
        
        return total_equity
    
    def is_recent_signal(self, symbol: str, signal_type: str, max_age_minutes: int = 5) -> bool:
        """最近同じシグナルが出たかチェック"""
        key = f"{symbol}_{signal_type}"
        if key in self.last_signal_time:
            time_diff = datetime.now() - self.last_signal_time[key]
            return time_diff.total_seconds() < (max_age_minutes * 60)
        return False
    
    def record_signal(self, symbol: str, signal_type: str):
        """シグナル時刻を記録"""
        key = f"{symbol}_{signal_type}"
        self.last_signal_time[key] = datetime.now()
    
    def process_market_data(self, data_point: Dict):
        """マーケットデータを処理してトレード判断"""
        if not self.strategy or not self.is_running:
            return
        
        try:
            current_price_info = data_point['current_price']
            ohlcv_data = data_point['ohlcv_data']
            symbol = current_price_info['symbol']
            current_price = current_price_info['price']
            
            # ストップロス・テイクプロフィットチェック
            sl_tp_result = self.check_stop_loss_take_profit(symbol, current_price)
            
            # 戦略シグナル生成（テクニカル指標を追加）
            from indicators import TechnicalIndicators
            indicators = TechnicalIndicators()
            
            # 指標を計算
            ohlcv_with_indicators = indicators.add_all_indicators(ohlcv_data.copy())
            
            # 戦略シグナル生成
            signals = self.strategy.generate_signals(ohlcv_with_indicators)
            
            # 買いシグナル処理
            if (signals and 
                hasattr(signals, 'get') and 
                signals.get('buy_signals') and 
                len(signals['buy_signals'].get('timestamps', [])) > 0):
                
                latest_buy_signal = signals['buy_signals']['timestamps'][-1]
                signal_age = (datetime.now() - latest_buy_signal).total_seconds()
                
                # 5分以内の新しいシグナルで、最近同じシグナルがない場合
                if (signal_age < 300 and 
                    not self.is_recent_signal(symbol, 'BUY', 10) and
                    len(self.positions) < 3):  # 最大3ポジション
                    
                    quantity = self.calculate_position_size(current_price)
                    trade = self.execute_buy_order(symbol, current_price, quantity)
                    if trade:
                        self.record_signal(symbol, 'BUY')
                        logging.info(f"買い注文実行: {symbol} @ {current_price}")
            
            # 売りシグナル処理
            elif (signals and 
                  hasattr(signals, 'get') and 
                  signals.get('sell_signals') and 
                  len(signals['sell_signals'].get('timestamps', [])) > 0):
                
                latest_sell_signal = signals['sell_signals']['timestamps'][-1]
                signal_age = (datetime.now() - latest_sell_signal).total_seconds()
                
                # 5分以内の新しいシグナルで、ポジションがある場合
                if (signal_age < 300 and 
                    not self.is_recent_signal(symbol, 'SELL', 10) and
                    f"{symbol}_LONG" in self.positions):
                    
                    trade = self.execute_sell_order(symbol, current_price)
                    if trade:
                        self.record_signal(symbol, 'SELL')
                        logging.info(f"売り注文実行: {symbol} @ {current_price}")
            
            # 資産価値を更新
            self.update_equity({symbol: current_price})
            
        except Exception as e:
            logging.error(f"マーケットデータ処理エラー: {str(e)}")
    
    def start_live_trading(self, symbol: str, strategy, timeframe: str = '1m'):
        """ライブトレーディングを開始"""
        self.strategy = strategy
        self.is_running = True
        
        # データフェッチャーを設定
        if not self.data_fetcher:
            # デモモード用
            try:
                from demo_trading import DemoDataFetcher
                self.data_fetcher = DemoDataFetcher()
            except ImportError:
                from live_trading import RealTimeDataFetcher
                self.data_fetcher = RealTimeDataFetcher()
        
        # ライブデータフィードを開始
        self.data_fetcher.start_live_feed(
            symbol, 
            timeframe, 
            callback=self.process_market_data
        )
        
        logging.info(f"ライブトレーディング開始: {symbol}")
    
    def stop_live_trading(self):
        """ライブトレーディングを停止"""
        self.is_running = False
        if self.data_fetcher:
            self.data_fetcher.stop_live_feed()
        
        logging.info("ライブトレーディング停止")
    
    def get_performance_summary(self) -> Dict:
        """パフォーマンスサマリーを取得"""
        if not self.equity_history:
            return {
                'initial_capital': self.initial_capital,
                'current_equity': self.current_capital,
                'total_return': 0.0,
                'total_trades': len(self.trade_history),
                'active_positions': len(self.positions),
                'cash_balance': self.current_capital
            }
        
        latest_equity = self.equity_history[-1]['equity']
        total_return = ((latest_equity - self.initial_capital) / self.initial_capital) * 100
        
        # 勝率計算
        completed_trades = [t for t in self.trade_history if t['type'] == 'SELL']
        win_trades = [t for t in completed_trades if t.get('profit_loss', 0) > 0]
        win_rate = (len(win_trades) / len(completed_trades) * 100) if completed_trades else 0
        
        return {
            'initial_capital': self.initial_capital,
            'current_equity': latest_equity,
            'current_cash': self.current_capital,
            'unrealized_pnl': latest_equity - self.current_capital,
            'total_return': total_return,
            'total_trades': len(self.trade_history),
            'completed_trades': len(completed_trades),
            'win_rate': win_rate,
            'active_positions': len(self.positions),
            'cash_balance': self.current_capital
        }
