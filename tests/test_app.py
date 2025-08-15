import unittest
import pandas as pd
import numpy as np
import sys
import os

# パスを追加
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from data_loader import DataLoader
from indicators import TechnicalIndicators
from simulator import TradingSimulator
from utils import calculate_performance_metrics, validate_parameters

class TestDataLoader(unittest.TestCase):
    """DataLoaderクラスのテスト"""
    
    def setUp(self):
        self.data_loader = DataLoader()
    
    def test_generate_sample_data(self):
        """サンプルデータ生成のテスト"""
        from datetime import date, timedelta
        
        end_date = date.today()
        start_date = end_date - timedelta(days=30)
        
        data = self.data_loader.generate_sample_data(
            "BTC/USDT", "1h", start_date, end_date
        )
        
        self.assertIsNotNone(data)
        self.assertGreater(len(data), 0)
        self.assertIn('open', data.columns)
        self.assertIn('high', data.columns)
        self.assertIn('low', data.columns)
        self.assertIn('close', data.columns)
        self.assertIn('volume', data.columns)
        
        # データの整合性チェック
        for i, row in data.iterrows():
            self.assertGreaterEqual(row['high'], row['open'])
            self.assertGreaterEqual(row['high'], row['close'])
            self.assertLessEqual(row['low'], row['open'])
            self.assertLessEqual(row['low'], row['close'])
            self.assertGreater(row['volume'], 0)

class TestTechnicalIndicators(unittest.TestCase):
    """TechnicalIndicatorsクラスのテスト"""
    
    def setUp(self):
        self.indicators = TechnicalIndicators()
        # テスト用のサンプルデータを作成
        dates = pd.date_range('2023-01-01', periods=100, freq='1H')
        np.random.seed(42)
        prices = 100 + np.cumsum(np.random.randn(100) * 0.1)
        
        self.test_data = pd.DataFrame({
            'open': prices + np.random.randn(100) * 0.05,
            'high': prices + abs(np.random.randn(100)) * 0.1,
            'low': prices - abs(np.random.randn(100)) * 0.1,
            'close': prices,
            'volume': np.random.randint(1000, 10000, 100)
        }, index=dates)
        
        # High/Lowの調整
        self.test_data['high'] = np.maximum.reduce([
            self.test_data['high'], self.test_data['open'], self.test_data['close']
        ])
        self.test_data['low'] = np.minimum.reduce([
            self.test_data['low'], self.test_data['open'], self.test_data['close']
        ])
    
    def test_add_moving_averages(self):
        """移動平均線追加のテスト"""
        data_with_ma = self.indicators.add_moving_averages(self.test_data, 10, 20)
        
        self.assertIn('ma_short_10', data_with_ma.columns)
        self.assertIn('ma_long_20', data_with_ma.columns)
        
        # NaNでない値があることを確認
        self.assertGreater(data_with_ma['ma_short_10'].notna().sum(), 0)
        self.assertGreater(data_with_ma['ma_long_20'].notna().sum(), 0)
    
    def test_add_rsi(self):
        """RSI追加のテスト"""
        data_with_rsi = self.indicators.add_rsi(self.test_data, 14)
        
        self.assertIn('rsi_14', data_with_rsi.columns)
        
        # RSIの値が0-100の範囲内であることを確認
        rsi_values = data_with_rsi['rsi_14'].dropna()
        self.assertTrue((rsi_values >= 0).all())
        self.assertTrue((rsi_values <= 100).all())
    
    def test_generate_signals(self):
        """シグナル生成のテスト"""
        data_with_indicators = self.indicators.add_moving_averages(self.test_data, 10, 20)
        data_with_indicators = self.indicators.add_rsi(data_with_indicators, 14)
        
        data_with_signals = self.indicators.generate_signals(
            data_with_indicators, 10, 20, 14, 30, 70
        )
        
        self.assertIn('buy_signal', data_with_signals.columns)
        self.assertIn('sell_signal', data_with_signals.columns)
        
        # シグナルが0または1であることを確認
        self.assertTrue(data_with_signals['buy_signal'].isin([0, 1]).all())
        self.assertTrue(data_with_signals['sell_signal'].isin([0, 1]).all())

class TestTradingSimulator(unittest.TestCase):
    """TradingSimulatorクラスのテスト"""
    
    def setUp(self):
        self.simulator = TradingSimulator(
            initial_capital=10000,
            trade_amount=1000,
            stop_loss_pct=0.05,
            take_profit_pct=0.10,
            fee_rate=0.00075
        )
        
        # テスト用データ
        dates = pd.date_range('2023-01-01', periods=100, freq='1H')
        np.random.seed(42)
        prices = 100 + np.cumsum(np.random.randn(100) * 0.1)
        
        self.test_data = pd.DataFrame({
            'open': prices,
            'high': prices + 0.5,
            'low': prices - 0.5,
            'close': prices,
            'volume': np.random.randint(1000, 10000, 100)
        }, index=dates)
    
    def test_execute_buy(self):
        """買い注文実行のテスト"""
        result = self.simulator.execute_buy(
            price=100.0,
            timestamp=pd.Timestamp('2023-01-01'),
            reason="Test"
        )
        
        self.assertTrue(result)
        self.assertGreater(self.simulator.current_position, 0)
        self.assertEqual(self.simulator.current_position_price, 100.0)
        self.assertEqual(len(self.simulator.trades), 1)
    
    def test_execute_sell(self):
        """売り注文実行のテスト"""
        # 先に買いポジションを作成
        self.simulator.execute_buy(100.0, pd.Timestamp('2023-01-01'), "Test")
        
        # 売り注文実行
        result = self.simulator.execute_sell(
            price=110.0,
            timestamp=pd.Timestamp('2023-01-02'),
            reason="Test"
        )
        
        self.assertTrue(result)
        self.assertEqual(self.simulator.current_position, 0)
        self.assertEqual(len(self.simulator.trades), 2)
    
    def test_stop_loss_take_profit(self):
        """ストップロス・テイクプロフィットのテスト"""
        # 買いポジション作成
        self.simulator.execute_buy(100.0, pd.Timestamp('2023-01-01'), "Test")
        
        # ストップロステスト（5%下落）
        result = self.simulator.check_stop_loss_take_profit(
            current_price=95.0,
            timestamp=pd.Timestamp('2023-01-02')
        )
        
        self.assertTrue(result)
        self.assertEqual(self.simulator.current_position, 0)

class TestUtils(unittest.TestCase):
    """ユーティリティ関数のテスト"""
    
    def test_validate_parameters(self):
        """パラメータ検証のテスト"""
        # 正常なパラメータ
        valid_params = {
            'initial_capital': 10000,
            'short_ma_period': 10,
            'long_ma_period': 20,
            'rsi_buy_threshold': 30,
            'rsi_sell_threshold': 70
        }
        
        result = validate_parameters(valid_params)
        self.assertTrue(result['is_valid'])
        self.assertEqual(len(result['errors']), 0)
        
        # 無効なパラメータ
        invalid_params = {
            'initial_capital': -1000,
            'short_ma_period': 20,
            'long_ma_period': 10  # 短期 > 長期（エラー）
        }
        
        result = validate_parameters(invalid_params)
        self.assertFalse(result['is_valid'])
        self.assertGreater(len(result['errors']), 0)
    
    def test_calculate_performance_metrics(self):
        """パフォーマンス指標計算のテスト"""
        sample_results = {
            'initial_capital': 10000,
            'final_capital': 11000,
            'total_trades': 10,
            'winning_trades': 6,
            'losing_trades': 4,
            'total_profit': 1500,
            'total_loss': 500,
            'max_drawdown': 5.0
        }
        
        metrics = calculate_performance_metrics(sample_results)
        
        self.assertEqual(metrics['total_pnl'], 1000)
        self.assertEqual(metrics['total_return'], 10.0)
        self.assertEqual(metrics['win_rate'], 60.0)
        self.assertEqual(metrics['profit_factor'], 3.0)

if __name__ == '__main__':
    unittest.main()
