import pandas as pd
import numpy as np
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Tuple
from indicators import TechnicalIndicators

class TradingStrategy(ABC):
    """トレード戦略の基底クラス"""
    
    def __init__(self, name: str):
        self.name = name
        self.indicators = TechnicalIndicators()
    
    @abstractmethod
    def generate_signals(self, data: pd.DataFrame, **params) -> pd.DataFrame:
        """売買シグナルを生成する抽象メソッド"""
        pass
    
    @abstractmethod
    def get_required_params(self) -> Dict:
        """必要なパラメータを返す抽象メソッド"""
        pass
    
    def get_strategy_name(self) -> str:
        """戦略名を返す"""
        return self.name

class MovingAverageCrossStrategy(TradingStrategy):
    """移動平均線クロス戦略"""
    
    def __init__(self):
        super().__init__("移動平均線クロス戦略")
    
    def generate_signals(self, data: pd.DataFrame, **params) -> pd.DataFrame:
        short_period = params.get('short_ma_period', 10)
        long_period = params.get('long_ma_period', 30)
        
        # 移動平均線を追加
        data = self.indicators.add_moving_averages(data, short_period, long_period)
        
        short_ma_col = f'ma_short_{short_period}'
        long_ma_col = f'ma_long_{long_period}'
        
        # クロスシグナルを生成
        data['ma_cross'] = 0
        data.loc[data[short_ma_col] > data[long_ma_col], 'ma_cross'] = 1
        data.loc[data[short_ma_col] < data[long_ma_col], 'ma_cross'] = -1
        
        data['ma_cross_change'] = data['ma_cross'].diff()
        
        # 買いシグナル: ゴールデンクロス
        data['buy_signal'] = (data['ma_cross_change'] == 2).astype(int)
        
        # 売りシグナル: デッドクロス
        data['sell_signal'] = (data['ma_cross_change'] == -2).astype(int)
        
        return data
    
    def get_required_params(self) -> Dict:
        return {
            'short_ma_period': {'type': 'int', 'min': 2, 'max': 50, 'default': 10},
            'long_ma_period': {'type': 'int', 'min': 5, 'max': 200, 'default': 30}
        }

class RSIStrategy(TradingStrategy):
    """RSI戦略"""
    
    def __init__(self):
        super().__init__("RSI戦略")
    
    def generate_signals(self, data: pd.DataFrame, **params) -> pd.DataFrame:
        rsi_period = params.get('rsi_period', 14)
        buy_threshold = params.get('rsi_buy_threshold', 30)
        sell_threshold = params.get('rsi_sell_threshold', 70)
        
        # RSIを追加
        data = self.indicators.add_rsi(data, rsi_period)
        
        rsi_col = f'rsi_{rsi_period}'
        
        # RSIシグナルを生成
        data['buy_signal'] = (data[rsi_col] <= buy_threshold).astype(int)
        data['sell_signal'] = (data[rsi_col] >= sell_threshold).astype(int)
        
        return data
    
    def get_required_params(self) -> Dict:
        return {
            'rsi_period': {'type': 'int', 'min': 2, 'max': 50, 'default': 14},
            'rsi_buy_threshold': {'type': 'int', 'min': 10, 'max': 50, 'default': 30},
            'rsi_sell_threshold': {'type': 'int', 'min': 50, 'max': 90, 'default': 70}
        }

class MACDStrategy(TradingStrategy):
    """MACD戦略"""
    
    def __init__(self):
        super().__init__("MACD戦略")
    
    def generate_signals(self, data: pd.DataFrame, **params) -> pd.DataFrame:
        fast_period = params.get('macd_fast', 12)
        slow_period = params.get('macd_slow', 26)
        signal_period = params.get('macd_signal', 9)
        
        # MACDを追加
        data = self.indicators.add_macd(data, fast_period, slow_period, signal_period)
        
        # MACDクロスシグナルを生成
        data['macd_cross'] = (data['macd'] > data['macd_signal']).astype(int)
        data['macd_cross_change'] = data['macd_cross'].diff()
        
        # 買いシグナル: MACDがシグナルを上抜け
        data['buy_signal'] = (data['macd_cross_change'] == 1).astype(int)
        
        # 売りシグナル: MACDがシグナルを下抜け
        data['sell_signal'] = (data['macd_cross_change'] == -1).astype(int)
        
        return data
    
    def get_required_params(self) -> Dict:
        return {
            'macd_fast': {'type': 'int', 'min': 5, 'max': 20, 'default': 12},
            'macd_slow': {'type': 'int', 'min': 20, 'max': 50, 'default': 26},
            'macd_signal': {'type': 'int', 'min': 5, 'max': 20, 'default': 9}
        }

class BollingerBandsStrategy(TradingStrategy):
    """ボリンジャーバンド戦略"""
    
    def __init__(self):
        super().__init__("ボリンジャーバンド戦略")
    
    def generate_signals(self, data: pd.DataFrame, **params) -> pd.DataFrame:
        bb_period = params.get('bb_period', 20)
        bb_std = params.get('bb_std', 2)
        
        # ボリンジャーバンドを追加
        data = self.indicators.add_bollinger_bands(data, bb_period, bb_std)
        
        # シグナル生成: バンドタッチで逆張り
        data['buy_signal'] = (data['close'] <= data['bb_lower']).astype(int)
        data['sell_signal'] = (data['close'] >= data['bb_upper']).astype(int)
        
        return data
    
    def get_required_params(self) -> Dict:
        return {
            'bb_period': {'type': 'int', 'min': 10, 'max': 50, 'default': 20},
            'bb_std': {'type': 'float', 'min': 1.0, 'max': 3.0, 'default': 2.0}
        }

class HybridStrategy(TradingStrategy):
    """ハイブリッド戦略（MA + RSI）"""
    
    def __init__(self):
        super().__init__("ハイブリッド戦略（MA + RSI）")
    
    def generate_signals(self, data: pd.DataFrame, **params) -> pd.DataFrame:
        short_period = params.get('short_ma_period', 10)
        long_period = params.get('long_ma_period', 30)
        rsi_period = params.get('rsi_period', 14)
        rsi_buy_threshold = params.get('rsi_buy_threshold', 30)
        rsi_sell_threshold = params.get('rsi_sell_threshold', 70)
        
        # 指標を追加
        data = self.indicators.add_moving_averages(data, short_period, long_period)
        data = self.indicators.add_rsi(data, rsi_period)
        
        short_ma_col = f'ma_short_{short_period}'
        long_ma_col = f'ma_long_{long_period}'
        rsi_col = f'rsi_{rsi_period}'
        
        # MAクロスを計算
        data['ma_cross'] = 0
        data.loc[data[short_ma_col] > data[long_ma_col], 'ma_cross'] = 1
        data.loc[data[short_ma_col] < data[long_ma_col], 'ma_cross'] = -1
        data['ma_cross_change'] = data['ma_cross'].diff()
        
        # 複合シグナル生成
        data['buy_signal'] = (
            (data['ma_cross_change'] == 2) &  # ゴールデンクロス
            (data[rsi_col] <= rsi_buy_threshold)  # RSI低水準
        ).astype(int)
        
        data['sell_signal'] = (
            (data['ma_cross_change'] == -2) &  # デッドクロス
            (data[rsi_col] >= rsi_sell_threshold)  # RSI高水準
        ).astype(int)
        
        return data
    
    def get_required_params(self) -> Dict:
        return {
            'short_ma_period': {'type': 'int', 'min': 2, 'max': 50, 'default': 10},
            'long_ma_period': {'type': 'int', 'min': 5, 'max': 200, 'default': 30},
            'rsi_period': {'type': 'int', 'min': 2, 'max': 50, 'default': 14},
            'rsi_buy_threshold': {'type': 'int', 'min': 10, 'max': 50, 'default': 30},
            'rsi_sell_threshold': {'type': 'int', 'min': 50, 'max': 90, 'default': 70}
        }

class StrategyManager:
    """戦略管理クラス"""
    
    def __init__(self):
        self.strategies = {
            'ma_cross': MovingAverageCrossStrategy(),
            'rsi': RSIStrategy(),
            'macd': MACDStrategy(),
            'bollinger': BollingerBandsStrategy(),
            'hybrid': HybridStrategy()
        }
    
    def get_strategy(self, strategy_name: str) -> TradingStrategy:
        """戦略を取得"""
        return self.strategies.get(strategy_name)
    
    def get_available_strategies(self) -> Dict[str, str]:
        """利用可能な戦略のリストを取得"""
        return {key: strategy.get_strategy_name() for key, strategy in self.strategies.items()}
    
    def get_strategy_params(self, strategy_name: str) -> Dict:
        """戦略のパラメータを取得"""
        strategy = self.get_strategy(strategy_name)
        if strategy:
            return strategy.get_required_params()
        return {}
    
    def add_custom_strategy(self, key: str, strategy: TradingStrategy):
        """カスタム戦略を追加"""
        self.strategies[key] = strategy
