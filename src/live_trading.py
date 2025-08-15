"""
リアルタイムデータ取得とライブトレーディングシミュレーション
実際の取引所からのデータを使用してリアルタイムシミュレーションを実行
"""

import ccxt
import pandas as pd
import numpy as np
import time
from datetime import datetime, timedelta
import asyncio
import threading
import queue
import streamlit as st
from typing import Dict, List, Optional, Tuple
import logging

class RealTimeDataFetcher:
    """リアルタイムデータ取得クラス"""
    
    def __init__(self):
        # 利用可能な取引所（サンドボックスモード）
        self.exchanges = {
            'binance': ccxt.binance({'sandbox': True}),
            'bybit': ccxt.bybit({'sandbox': True}),
            'okx': ccxt.okx({'sandbox': True})
        }
        self.current_exchange = 'binance'
        self.data_queue = queue.Queue()
        self.is_running = False
        
    def get_available_symbols(self, exchange_name: str = None) -> List[str]:
        """利用可能な通貨ペアを取得"""
        try:
            exchange_name = exchange_name or self.current_exchange
            exchange = self.exchanges[exchange_name]
            markets = exchange.load_markets()
            
            # 主要な仮想通貨ペアをフィルタリング
            popular_pairs = []
            for symbol in markets:
                if '/USDT' in symbol and any(base in symbol for base in ['BTC', 'ETH', 'ADA', 'SOL', 'DOGE', 'MATIC', 'DOT', 'LINK']):
                    popular_pairs.append(symbol)
            
            return sorted(popular_pairs)[:20]  # 上位20ペア
            
        except Exception as e:
            st.error(f"シンボル取得エラー: {str(e)}")
            return ['BTC/USDT', 'ETH/USDT', 'ADA/USDT', 'SOL/USDT', 'DOGE/USDT']
    
    def fetch_current_price(self, symbol: str, exchange_name: str = None) -> Optional[Dict]:
        """現在価格を取得"""
        try:
            exchange_name = exchange_name or self.current_exchange
            exchange = self.exchanges[exchange_name]
            ticker = exchange.fetch_ticker(symbol)
            
            return {
                'symbol': symbol,
                'price': ticker['last'],
                'bid': ticker['bid'],
                'ask': ticker['ask'],
                'volume': ticker['baseVolume'],
                'change_24h': ticker['percentage'],
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            logging.error(f"価格取得エラー ({symbol}): {str(e)}")
            return None
    
    def fetch_ohlcv_data(self, symbol: str, timeframe: str = '1m', limit: int = 100, 
                        exchange_name: str = None) -> Optional[pd.DataFrame]:
        """OHLCV データを取得"""
        try:
            exchange_name = exchange_name or self.current_exchange
            exchange = self.exchanges[exchange_name]
            
            ohlcv = exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
            
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)
            
            return df
            
        except Exception as e:
            logging.error(f"OHLCV取得エラー ({symbol}): {str(e)}")
            return None
    
    def start_live_feed(self, symbol: str, timeframe: str = '1m', callback=None):
        """ライブデータフィードを開始"""
        self.is_running = True
        
        def feed_worker():
            while self.is_running:
                try:
                    # 現在価格とOHLCV データを取得
                    current_price = self.fetch_current_price(symbol)
                    ohlcv_data = self.fetch_ohlcv_data(symbol, timeframe, limit=50)
                    
                    if current_price and ohlcv_data is not None:
                        data_point = {
                            'current_price': current_price,
                            'ohlcv_data': ohlcv_data,
                            'timestamp': datetime.now()
                        }
                        
                        self.data_queue.put(data_point)
                        
                        if callback:
                            callback(data_point)
                    
                    # 1分間隔でデータ更新
                    time.sleep(60)
                    
                except Exception as e:
                    logging.error(f"ライブフィードエラー: {str(e)}")
                    time.sleep(10)
        
        # バックグラウンドで実行
        thread = threading.Thread(target=feed_worker, daemon=True)
        thread.start()
    
    def stop_live_feed(self):
        """ライブデータフィードを停止"""
        self.is_running = False
    
    def get_latest_data(self) -> Optional[Dict]:
        """最新のデータを取得"""
        try:
            return self.data_queue.get_nowait()
        except queue.Empty:
            return None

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
        self.data_fetcher = RealTimeDataFetcher()
        
        # リスク管理
        self.max_position_size = 0.1  # 最大ポジションサイズ（資金の10%）
        self.stop_loss_pct = 0.05  # 5%ストップロス
        self.take_profit_pct = 0.10  # 10%テイクプロフィット
        
    def set_strategy(self, strategy):
        """取引戦略を設定"""
        self.strategy = strategy
    
    def calculate_position_size(self, price: float) -> float:
        """ポジションサイズを計算"""
        max_amount = self.current_capital * self.max_position_size
        return min(self.trade_amount, max_amount) / price
    
    def execute_buy_order(self, symbol: str, price: float, quantity: float) -> Dict:
        """買い注文を実行"""
        cost = price * quantity
        fee = cost * 0.001  # 0.1%手数料
        total_cost = cost + fee
        
        if total_cost <= self.current_capital:
            self.current_capital -= total_cost
            
            # ポジションを記録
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
            
            self.positions[f"{symbol}_LONG"] = position
            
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
            
            revenue = price * sell_quantity
            fee = revenue * 0.001  # 0.1%手数料
            net_revenue = revenue - fee
            
            # 損益計算
            profit_loss = (price - position['entry_price']) * sell_quantity - position['fee'] - fee
            
            self.current_capital += net_revenue
            
            # ポジションを削除またはサイズ減少
            if sell_quantity >= position['quantity']:
                del self.positions[position_key]
            else:
                self.positions[position_key]['quantity'] -= sell_quantity
            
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
                self.execute_sell_order(symbol, current_price)
                return 'STOP_LOSS'
            
            # テイクプロフィット
            elif current_price >= position['take_profit']:
                self.execute_sell_order(symbol, current_price)
                return 'TAKE_PROFIT'
        
        return None
    
    def update_equity(self, current_prices: Dict[str, float]):
        """現在の資産価値を更新"""
        total_equity = self.current_capital
        
        # アクティブポジションの含み損益を計算
        for position_key, position in self.positions.items():
            symbol = position['symbol']
            if symbol in current_prices:
                current_value = current_prices[symbol] * position['quantity']
                entry_value = position['entry_price'] * position['quantity']
                total_equity += (current_value - entry_value)
        
        self.equity_history.append({
            'timestamp': datetime.now(),
            'equity': total_equity,
            'cash': self.current_capital,
            'unrealized_pnl': total_equity - self.current_capital
        })
        
        return total_equity
    
    def process_market_data(self, data_point: Dict):
        """マーケットデータを処理してトレード判断"""
        if not self.strategy or not self.is_running:
            return
        
        current_price_info = data_point['current_price']
        ohlcv_data = data_point['ohlcv_data']
        symbol = current_price_info['symbol']
        current_price = current_price_info['price']
        
        # ストップロス・テイクプロフィットチェック
        sl_tp_result = self.check_stop_loss_take_profit(symbol, current_price)
        
        # 戦略シグナル生成
        signals = self.strategy.generate_signals(ohlcv_data)
        
        if signals and len(signals['buy_signals']['timestamps']) > 0:
            # 最新の買いシグナルをチェック
            latest_buy_signal = signals['buy_signals']['timestamps'][-1]
            if (datetime.now() - latest_buy_signal).total_seconds() < 300:  # 5分以内
                quantity = self.calculate_position_size(current_price)
                self.execute_buy_order(symbol, current_price, quantity)
        
        elif signals and len(signals['sell_signals']['timestamps']) > 0:
            # 最新の売りシグナルをチェック
            latest_sell_signal = signals['sell_signals']['timestamps'][-1]
            if (datetime.now() - latest_sell_signal).total_seconds() < 300:  # 5分以内
                self.execute_sell_order(symbol, current_price)
        
        # 資産価値を更新
        self.update_equity({symbol: current_price})
    
    def start_live_trading(self, symbol: str, strategy, timeframe: str = '1m'):
        """ライブトレーディングを開始"""
        self.strategy = strategy
        self.is_running = True
        
        # ライブデータフィードを開始
        self.data_fetcher.start_live_feed(
            symbol, 
            timeframe, 
            callback=self.process_market_data
        )
    
    def stop_live_trading(self):
        """ライブトレーディングを停止"""
        self.is_running = False
        self.data_fetcher.stop_live_feed()
    
    def get_performance_summary(self) -> Dict:
        """パフォーマンスサマリーを取得"""
        if not self.equity_history:
            return {}
        
        latest_equity = self.equity_history[-1]['equity']
        total_return = ((latest_equity - self.initial_capital) / self.initial_capital) * 100
        
        return {
            'initial_capital': self.initial_capital,
            'current_equity': latest_equity,
            'total_return': total_return,
            'total_trades': len(self.trade_history),
            'active_positions': len(self.positions),
            'cash_balance': self.current_capital
        }

class MarketDataManager:
    """マーケットデータ管理クラス"""
    
    def __init__(self):
        self.fetcher = RealTimeDataFetcher()
        self.cached_data = {}
        self.last_update = {}
    
    def get_market_overview(self, symbols: List[str]) -> pd.DataFrame:
        """マーケット概要を取得"""
        market_data = []
        
        for symbol in symbols:
            try:
                ticker = self.fetcher.fetch_current_price(symbol)
                if ticker:
                    market_data.append({
                        'Symbol': symbol,
                        'Price': f"${ticker['price']:,.4f}",
                        'Change 24h': f"{ticker.get('change_24h', 0):.2f}%",
                        'Volume': f"{ticker.get('volume', 0):,.0f}",
                        'Bid': f"${ticker.get('bid', 0):,.4f}",
                        'Ask': f"${ticker.get('ask', 0):,.4f}"
                    })
            except Exception as e:
                logging.error(f"マーケットデータ取得エラー ({symbol}): {str(e)}")
        
        return pd.DataFrame(market_data)
    
    def get_price_alerts(self, symbol: str, target_price: float, 
                        alert_type: str = 'above') -> bool:
        """価格アラートをチェック"""
        current_data = self.fetcher.fetch_current_price(symbol)
        if not current_data:
            return False
        
        current_price = current_data['price']
        
        if alert_type == 'above':
            return current_price >= target_price
        elif alert_type == 'below':
            return current_price <= target_price
        
        return False
