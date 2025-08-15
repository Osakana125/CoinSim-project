"""
デモ用リアルタイムデータシミュレーター
実際のAPIが利用できない場合のフォールバック機能
"""

import pandas as pd
import numpy as np
import time
import threading
import queue
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging
import random

class DemoDataFetcher:
    """デモ用データ取得クラス"""
    
    def __init__(self):
        self.data_queue = queue.Queue()
        self.is_running = False
        self.base_prices = {
            'BTC/USDT': 43000.0,
            'ETH/USDT': 2600.0,
            'ADA/USDT': 0.48,
            'SOL/USDT': 98.0,
            'DOGE/USDT': 0.082,
            'MATIC/USDT': 0.85,
            'DOT/USDT': 7.2,
            'LINK/USDT': 14.5
        }
        self.price_history = {}
        
        # 各通貨の価格履歴を初期化
        for symbol in self.base_prices:
            self.price_history[symbol] = []
    
    def get_available_symbols(self) -> List[str]:
        """利用可能な通貨ペアを取得（デモ版）"""
        return list(self.base_prices.keys())
    
    def simulate_price_movement(self, symbol: str, current_price: float) -> float:
        """価格変動をシミュレート"""
        # ランダムウォーク + トレンド
        volatility = {
            'BTC/USDT': 0.02,
            'ETH/USDT': 0.025,
            'ADA/USDT': 0.03,
            'SOL/USDT': 0.035,
            'DOGE/USDT': 0.04,
            'MATIC/USDT': 0.035
        }.get(symbol, 0.03)
        
        # ランダムな価格変動 (-2% to +2%)
        change_pct = np.random.normal(0, volatility)
        new_price = current_price * (1 + change_pct)
        
        # 価格が極端に変動しないように制限
        base_price = self.base_prices[symbol]
        if new_price < base_price * 0.7:
            new_price = base_price * 0.7
        elif new_price > base_price * 1.5:
            new_price = base_price * 1.5
        
        return new_price
    
    def fetch_current_price(self, symbol: str) -> Optional[Dict]:
        """現在価格を取得（デモ版）"""
        try:
            if symbol not in self.base_prices:
                return None
            
            # 履歴がない場合は基準価格から開始
            if not self.price_history[symbol]:
                current_price = self.base_prices[symbol]
            else:
                current_price = self.price_history[symbol][-1]['price']
            
            # 新しい価格を生成
            new_price = self.simulate_price_movement(symbol, current_price)
            
            # 24時間変動率をシミュレート
            change_24h = np.random.uniform(-5.0, 5.0)
            
            # Bid/Ask スプレッドを追加
            spread_pct = 0.001  # 0.1%
            bid = new_price * (1 - spread_pct)
            ask = new_price * (1 + spread_pct)
            
            price_data = {
                'symbol': symbol,
                'price': new_price,
                'bid': bid,
                'ask': ask,
                'volume': np.random.uniform(1000, 10000),
                'change_24h': change_24h,
                'timestamp': datetime.now()
            }
            
            # 履歴に追加
            self.price_history[symbol].append(price_data)
            
            # 履歴が長くなりすぎないように制限
            if len(self.price_history[symbol]) > 1000:
                self.price_history[symbol] = self.price_history[symbol][-500:]
            
            return price_data
            
        except Exception as e:
            logging.error(f"デモ価格取得エラー ({symbol}): {str(e)}")
            return None
    
    def fetch_ohlcv_data(self, symbol: str, timeframe: str = '1m', limit: int = 100) -> Optional[pd.DataFrame]:
        """OHLCV データを取得（デモ版）"""
        try:
            if symbol not in self.base_prices:
                return None
            
            # 現在価格を基準にOHLCVデータを生成
            current_price = self.base_prices[symbol]
            if self.price_history[symbol]:
                current_price = self.price_history[symbol][-1]['price']
            
            # 時間軸の設定
            end_time = datetime.now()
            time_delta = timedelta(minutes=1)  # デモでは1分間隔
            
            data = []
            price = current_price
            
            for i in range(limit):
                timestamp = end_time - (time_delta * (limit - i - 1))
                
                # OHLCV生成
                open_price = price
                volatility = np.random.uniform(0.005, 0.02)  # 0.5-2%の変動
                
                high = open_price * (1 + volatility * np.random.uniform(0.2, 1.0))
                low = open_price * (1 - volatility * np.random.uniform(0.2, 1.0))
                close = np.random.uniform(low, high)
                volume = np.random.uniform(100, 1000)
                
                data.append([timestamp, open_price, high, low, close, volume])
                price = close
            
            df = pd.DataFrame(data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df.set_index('timestamp', inplace=True)
            
            return df
            
        except Exception as e:
            logging.error(f"デモOHLCV取得エラー ({symbol}): {str(e)}")
            return None
    
    def start_live_feed(self, symbol: str, timeframe: str = '1m', callback=None):
        """ライブデータフィードを開始（デモ版）"""
        self.is_running = True
        
        def feed_worker():
            while self.is_running:
                try:
                    # デモデータを生成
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
                    
                    # デモでは10秒間隔で更新
                    time.sleep(10)
                    
                except Exception as e:
                    logging.error(f"デモライブフィードエラー: {str(e)}")
                    time.sleep(5)
        
        # バックグラウンドで実行
        thread = threading.Thread(target=feed_worker, daemon=True)
        thread.start()
    
    def stop_live_feed(self):
        """ライブデータフィードを停止"""
        self.is_running = False

class DemoMarketDataManager:
    """デモ用マーケットデータ管理クラス"""
    
    def __init__(self):
        self.fetcher = DemoDataFetcher()
        self.cached_data = {}
    
    def get_market_overview(self, symbols: List[str]) -> pd.DataFrame:
        """マーケット概要を取得（デモ版）"""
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
                logging.error(f"デモマーケットデータ取得エラー ({symbol}): {str(e)}")
        
        return pd.DataFrame(market_data)

# 実際のccxtライブラリが利用できない場合のフォールバック
try:
    import ccxt
    CCXT_AVAILABLE = True
except ImportError:
    CCXT_AVAILABLE = False
    logging.warning("ccxtライブラリが利用できません。デモモードで実行します。")

def get_data_fetcher():
    """環境に応じて適切なデータ取得クラスを返す"""
    if CCXT_AVAILABLE:
        try:
            # 実際のccxtを試用
            from live_trading import RealTimeDataFetcher
            fetcher = RealTimeDataFetcher()
            # 接続テスト
            fetcher.get_available_symbols()
            return fetcher
        except Exception as e:
            logging.warning(f"リアルデータ取得に失敗: {str(e)}。デモモードに切り替えます。")
    
    # デモモードにフォールバック
    return DemoDataFetcher()

def get_market_manager():
    """環境に応じて適切なマーケット管理クラスを返す"""
    if CCXT_AVAILABLE:
        try:
            from live_trading import MarketDataManager
            return MarketDataManager()
        except Exception as e:
            logging.warning(f"リアルマーケットデータに失敗: {str(e)}。デモモードに切り替えます。")
    
    return DemoMarketDataManager()
