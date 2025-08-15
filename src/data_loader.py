import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import ccxt

class DataLoader:
    """データの読み込みと生成を行うクラス"""
    
    def __init__(self):
        self.data_dir = os.path.join(os.path.dirname(__file__), "..", "data")
        os.makedirs(self.data_dir, exist_ok=True)
    
    def load_data(self, currency_pair, timeframe, start_date, end_date):
        """データを読み込む"""
        try:
            # ファイル名を生成
            filename = f"{currency_pair.replace('/', '_')}_{timeframe}_{start_date}_{end_date}.csv"
            filepath = os.path.join(self.data_dir, filename)
            
            if os.path.exists(filepath):
                # CSVファイルから読み込み
                data = pd.read_csv(filepath, index_col=0, parse_dates=True)
                return data
            else:
                # ファイルが存在しない場合はサンプルデータを生成
                return self.generate_sample_data(currency_pair, timeframe, start_date, end_date)
        
        except Exception as e:
            print(f"データの読み込みに失敗しました: {str(e)}")
            return None
    
    def generate_sample_data(self, currency_pair, timeframe, start_date, end_date):
        """サンプルデータを生成する"""
        try:
            # 時間足に応じた時間間隔を設定
            timeframe_minutes = {
                "1h": 60,
                "4h": 240,
                "1d": 1440
            }
            
            if timeframe not in timeframe_minutes:
                raise ValueError(f"サポートされていない時間足: {timeframe}")
            
            minutes = timeframe_minutes[timeframe]
            
            # 日時範囲を生成
            start_datetime = pd.to_datetime(start_date)
            end_datetime = pd.to_datetime(end_date) + timedelta(days=1)
            
            date_range = pd.date_range(
                start=start_datetime,
                end=end_datetime,
                freq=f"{minutes}min"
            )
            
            # 基本価格を設定（通貨ペアによって異なる）
            base_prices = {
                "BTC/USDT": 45000,
                "ETH/USDT": 3000,
                "ADA/USDT": 0.5,
                "SOL/USDT": 100,
                "DOGE/USDT": 0.08
            }
            
            base_price = base_prices.get(currency_pair, 1000)
            
            # ランダムウォークでOHLCVデータを生成
            np.random.seed(42)  # 再現性のため
            
            # 価格変動率を生成
            returns = np.random.normal(0, 0.02, len(date_range))  # 2%の標準偏差
            
            # トレンド要素を追加
            trend = np.sin(np.arange(len(date_range)) * 2 * np.pi / (len(date_range) / 4)) * 0.01
            returns += trend
            
            # 累積リターンから価格を計算
            prices = base_price * np.exp(np.cumsum(returns))
            
            # OHLCデータを生成
            data = []
            
            for i, timestamp in enumerate(date_range):
                if i == 0:
                    open_price = prices[i]
                else:
                    open_price = close_price
                
                # ボラティリティを追加
                volatility = np.random.uniform(0.005, 0.03)  # 0.5%から3%
                
                high_price = open_price * (1 + volatility * np.random.uniform(0, 1))
                low_price = open_price * (1 - volatility * np.random.uniform(0, 1))
                close_price = open_price + (prices[i] - open_price) * 0.8 + \
                             np.random.normal(0, open_price * 0.01)
                
                # High/Lowの調整
                high_price = max(high_price, open_price, close_price)
                low_price = min(low_price, open_price, close_price)
                
                # ボリュームを生成
                volume = np.random.uniform(1000, 10000)
                
                data.append({
                    "open": round(open_price, 4),
                    "high": round(high_price, 4),
                    "low": round(low_price, 4),
                    "close": round(close_price, 4),
                    "volume": round(volume, 2)
                })
            
            # DataFrameを作成
            df = pd.DataFrame(data, index=date_range)
            
            # CSVファイルに保存
            filename = f"{currency_pair.replace('/', '_')}_{timeframe}_{start_date}_{end_date}.csv"
            filepath = os.path.join(self.data_dir, filename)
            df.to_csv(filepath)
            
            return df
        
        except Exception as e:
            print(f"サンプルデータの生成に失敗しました: {str(e)}")
            return None
    
    def fetch_real_data(self, currency_pair, timeframe, start_date, end_date):
        """取引所から実際のデータを取得する（将来の拡張用）"""
        try:
            # Binanceから取得する例
            exchange = ccxt.binance()
            
            # タイムスタンプに変換
            since = int(pd.to_datetime(start_date).timestamp() * 1000)
            
            # OHLCVデータを取得
            ohlcv = exchange.fetch_ohlcv(
                symbol=currency_pair,
                timeframe=timeframe,
                since=since
            )
            
            # DataFrameに変換
            df = pd.DataFrame(
                ohlcv,
                columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
            )
            
            # タイムスタンプを日時に変換
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)
            
            # 期間でフィルタリング
            df = df[df.index <= pd.to_datetime(end_date)]
            
            return df
        
        except Exception as e:
            print(f"実データの取得に失敗しました: {str(e)}")
            return None
    
    def save_data(self, data, currency_pair, timeframe, start_date, end_date):
        """データをCSVファイルに保存する"""
        try:
            filename = f"{currency_pair.replace('/', '_')}_{timeframe}_{start_date}_{end_date}.csv"
            filepath = os.path.join(self.data_dir, filename)
            data.to_csv(filepath)
            return True
        except Exception as e:
            print(f"データの保存に失敗しました: {str(e)}")
            return False
    
    def list_available_data(self):
        """利用可能なデータファイルのリストを取得する"""
        try:
            csv_files = [f for f in os.listdir(self.data_dir) if f.endswith('.csv')]
            return csv_files
        except Exception as e:
            print(f"データファイルの一覧取得に失敗しました: {str(e)}")
            return []
