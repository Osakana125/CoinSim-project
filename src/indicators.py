import pandas as pd
import numpy as np

class TechnicalIndicators:
    """テクニカル指標を計算するクラス"""
    
    def __init__(self):
        pass
    
    def add_moving_averages(self, data, short_period, long_period):
        """移動平均線を追加する"""
        data = data.copy()
        
        # 短期移動平均線
        data[f'ma_short_{short_period}'] = data['close'].rolling(window=short_period).mean()
        
        # 長期移動平均線
        data[f'ma_long_{long_period}'] = data['close'].rolling(window=long_period).mean()
        
        return data
    
    def add_rsi(self, data, period=14):
        """RSI（Relative Strength Index）を追加する"""
        data = data.copy()
        
        # 価格変化を計算
        delta = data['close'].diff()
        
        # 上昇と下落を分離
        gain = delta.where(delta > 0, 0)
        loss = -delta.where(delta < 0, 0)
        
        # 平均上昇と平均下落を計算
        avg_gain = gain.rolling(window=period).mean()
        avg_loss = loss.rolling(window=period).mean()
        
        # RSを計算
        rs = avg_gain / avg_loss
        
        # RSIを計算
        data[f'rsi_{period}'] = 100 - (100 / (1 + rs))
        
        return data
    
    def add_macd(self, data, fast_period=12, slow_period=26, signal_period=9):
        """MACD（Moving Average Convergence Divergence）を追加する"""
        data = data.copy()
        
        # 指数移動平均を計算
        ema_fast = data['close'].ewm(span=fast_period).mean()
        ema_slow = data['close'].ewm(span=slow_period).mean()
        
        # MACDラインを計算
        data['macd'] = ema_fast - ema_slow
        
        # シグナルラインを計算
        data['macd_signal'] = data['macd'].ewm(span=signal_period).mean()
        
        # ヒストグラムを計算
        data['macd_histogram'] = data['macd'] - data['macd_signal']
        
        return data
    
    def add_bollinger_bands(self, data, period=20, std_dev=2):
        """ボリンジャーバンドを追加する"""
        data = data.copy()
        
        # 中心線（移動平均）
        data['bb_middle'] = data['close'].rolling(window=period).mean()
        
        # 標準偏差
        rolling_std = data['close'].rolling(window=period).std()
        
        # 上下バンド
        data['bb_upper'] = data['bb_middle'] + (rolling_std * std_dev)
        data['bb_lower'] = data['bb_middle'] - (rolling_std * std_dev)
        
        return data
    
    def add_stochastic(self, data, k_period=14, d_period=3):
        """ストキャスティクスを追加する"""
        data = data.copy()
        
        # 最高値と最安値
        high_roll = data['high'].rolling(window=k_period).max()
        low_roll = data['low'].rolling(window=k_period).min()
        
        # %Kを計算
        data['stoch_k'] = 100 * (data['close'] - low_roll) / (high_roll - low_roll)
        
        # %Dを計算（%Kの移動平均）
        data['stoch_d'] = data['stoch_k'].rolling(window=d_period).mean()
        
        return data
    
    def add_atr(self, data, period=14):
        """ATR（Average True Range）を追加する"""
        data = data.copy()
        
        # True Rangeを計算
        high_low = data['high'] - data['low']
        high_prev_close = abs(data['high'] - data['close'].shift(1))
        low_prev_close = abs(data['low'] - data['close'].shift(1))
        
        true_range = pd.concat([high_low, high_prev_close, low_prev_close], axis=1).max(axis=1)
        
        # ATRを計算（True Rangeの移動平均）
        data[f'atr_{period}'] = true_range.rolling(window=period).mean()
        
        return data
    
    def add_volume_indicators(self, data):
        """ボリューム指標を追加する"""
        data = data.copy()
        
        # ボリューム移動平均
        data['volume_ma'] = data['volume'].rolling(window=20).mean()
        
        # ボリューム比率
        data['volume_ratio'] = data['volume'] / data['volume_ma']
        
        # On Balance Volume (OBV)
        data['obv'] = (data['volume'] * np.where(data['close'] > data['close'].shift(1), 1, -1)).cumsum()
        
        return data
    
    def generate_signals(self, data, short_ma_period, long_ma_period, rsi_period,
                        rsi_buy_threshold, rsi_sell_threshold):
        """売買シグナルを生成する"""
        data = data.copy()
        
        short_ma_col = f'ma_short_{short_ma_period}'
        long_ma_col = f'ma_long_{long_ma_period}'
        rsi_col = f'rsi_{rsi_period}'
        
        # 移動平均線のクロスを検出
        data['ma_cross'] = 0
        data.loc[data[short_ma_col] > data[long_ma_col], 'ma_cross'] = 1  # ゴールデンクロス
        data.loc[data[short_ma_col] < data[long_ma_col], 'ma_cross'] = -1  # デッドクロス
        
        # 前の期間とのクロス状態変化を検出
        data['ma_cross_change'] = data['ma_cross'].diff()
        
        # 買いシグナル: ゴールデンクロス + RSI低水準
        buy_signal = (
            (data['ma_cross_change'] == 2) &  # -1から1への変化（ゴールデンクロス）
            (data[rsi_col] <= rsi_buy_threshold)
        )
        
        # 売りシグナル: デッドクロス + RSI高水準
        sell_signal = (
            (data['ma_cross_change'] == -2) &  # 1から-1への変化（デッドクロス）
            (data[rsi_col] >= rsi_sell_threshold)
        )
        
        data['buy_signal'] = buy_signal.astype(int)
        data['sell_signal'] = sell_signal.astype(int)
        
        return data
    
    def calculate_support_resistance(self, data, window=20):
        """サポート・レジスタンスラインを計算する"""
        data = data.copy()
        
        # ローカル最高値と最安値を検出
        data['local_high'] = data['high'].rolling(window=window, center=True).max() == data['high']
        data['local_low'] = data['low'].rolling(window=window, center=True).min() == data['low']
        
        # サポート・レジスタンスレベルを抽出
        resistance_levels = data[data['local_high']]['high'].tolist()
        support_levels = data[data['local_low']]['low'].tolist()
        
        return {
            'resistance_levels': resistance_levels,
            'support_levels': support_levels
        }
    
    def add_custom_indicator(self, data, indicator_func, **kwargs):
        """カスタム指標を追加する（拡張性のため）"""
        return indicator_func(data, **kwargs)
