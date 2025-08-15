import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
from datetime import datetime
import calendar

class DetailedAnalyzer:
    """詳細分析を行うクラス"""
    
    def __init__(self):
        pass
    
    def analyze_monthly_performance(self, trades: List[Dict], equity_curve: pd.Series) -> pd.DataFrame:
        """月ごとの損益分析"""
        if not trades:
            return pd.DataFrame()
        
        # トレードをDataFrameに変換
        trades_df = pd.DataFrame(trades)
        trades_df['timestamp'] = pd.to_datetime(trades_df['timestamp'])
        trades_df['year_month'] = trades_df['timestamp'].dt.to_period('M')
        
        # 売りトレードのみを対象（損益が確定している）
        sell_trades = trades_df[trades_df['type'] == 'SELL'].copy()
        
        if sell_trades.empty:
            return pd.DataFrame()
        
        # 月ごとの集計
        monthly_stats = sell_trades.groupby('year_month').agg({
            'pnl': ['sum', 'count', 'mean'],
            'value': 'sum'
        }).round(2)
        
        # カラム名を整理
        monthly_stats.columns = ['月間損益', 'トレード回数', '平均損益', '取引額']
        
        # 勝率計算
        monthly_wins = sell_trades[sell_trades['pnl'] > 0].groupby('year_month').size()
        monthly_total = sell_trades.groupby('year_month').size()
        monthly_stats['勝率(%)'] = (monthly_wins / monthly_total * 100).fillna(0).round(2)
        
        # 月間リターン計算（資産曲線から）
        if not equity_curve.empty:
            equity_monthly = equity_curve.resample('ME').last()  # 'M'から'ME'に変更
            monthly_returns = equity_monthly.pct_change() * 100
            monthly_returns.index = monthly_returns.index.to_period('M')
            monthly_stats['月間リターン(%)'] = monthly_returns.round(2)
        
        # 累積損益
        monthly_stats['累積損益'] = monthly_stats['月間損益'].cumsum()
        
        return monthly_stats.reset_index()
    
    def calculate_consecutive_wins_losses(self, trades: List[Dict]) -> Dict:
        """最大連続勝利/敗北数を計算"""
        if not trades:
            return {
                'max_consecutive_wins': 0,
                'max_consecutive_losses': 0,
                'current_streak': 0,
                'current_streak_type': 'None'
            }
        
        # 売りトレード（損益確定）のみを対象
        sell_trades = [t for t in trades if t['type'] == 'SELL']
        
        if not sell_trades:
            return {
                'max_consecutive_wins': 0,
                'max_consecutive_losses': 0,
                'current_streak': 0,
                'current_streak_type': 'None'
            }
        
        # 勝敗の判定
        win_loss_sequence = [1 if trade['pnl'] > 0 else -1 for trade in sell_trades]
        
        max_wins = 0
        max_losses = 0
        current_wins = 0
        current_losses = 0
        
        for result in win_loss_sequence:
            if result == 1:  # 勝ち
                current_wins += 1
                current_losses = 0
                max_wins = max(max_wins, current_wins)
            else:  # 負け
                current_losses += 1
                current_wins = 0
                max_losses = max(max_losses, current_losses)
        
        # 現在のストリーク
        if win_loss_sequence:
            last_result = win_loss_sequence[-1]
            if last_result == 1:
                current_streak = current_wins
                current_streak_type = 'Win'
            else:
                current_streak = current_losses
                current_streak_type = 'Loss'
        else:
            current_streak = 0
            current_streak_type = 'None'
        
        return {
            'max_consecutive_wins': max_wins,
            'max_consecutive_losses': max_losses,
            'current_streak': current_streak,
            'current_streak_type': current_streak_type
        }
    
    def calculate_recovery_factor(self, total_return: float, max_drawdown: float) -> float:
        """リカバリーファクターを計算"""
        if max_drawdown == 0:
            return float('inf') if total_return > 0 else 0
        
        return total_return / abs(max_drawdown)
    
    def calculate_calmar_ratio(self, annual_return: float, max_drawdown: float) -> float:
        """カルマーレシオを計算"""
        if max_drawdown == 0:
            return float('inf') if annual_return > 0 else 0
        
        return annual_return / abs(max_drawdown)
    
    def calculate_ulcer_index(self, equity_curve: pd.Series) -> float:
        """アルサー指数を計算"""
        if equity_curve.empty:
            return 0
        
        # 累積最高値を計算
        running_max = equity_curve.expanding().max()
        
        # ドローダウンを計算
        drawdowns = (equity_curve - running_max) / running_max * 100
        
        # アルサー指数 = sqrt(平均(ドローダウン²))
        ulcer_index = np.sqrt((drawdowns ** 2).mean())
        
        return ulcer_index
    
    def analyze_trade_duration(self, trades: List[Dict]) -> Dict:
        """トレード期間の分析"""
        if len(trades) < 2:
            return {}
        
        trades_df = pd.DataFrame(trades)
        trades_df['timestamp'] = pd.to_datetime(trades_df['timestamp'])
        
        # 買いと売りをペアにする
        buy_trades = trades_df[trades_df['type'] == 'BUY'].copy()
        sell_trades = trades_df[trades_df['type'] == 'SELL'].copy()
        
        if buy_trades.empty or sell_trades.empty:
            return {}
        
        durations = []
        
        # シンプルなペアリング（時系列順）
        for i in range(min(len(buy_trades), len(sell_trades))):
            buy_time = buy_trades.iloc[i]['timestamp']
            sell_time = sell_trades.iloc[i]['timestamp']
            duration = (sell_time - buy_time).total_seconds() / 3600  # 時間単位
            durations.append(duration)
        
        if not durations:
            return {}
        
        return {
            'avg_duration_hours': np.mean(durations),
            'median_duration_hours': np.median(durations),
            'min_duration_hours': np.min(durations),
            'max_duration_hours': np.max(durations),
            'std_duration_hours': np.std(durations)
        }
    
    def calculate_risk_metrics(self, equity_curve: pd.Series, trades: List[Dict]) -> Dict:
        """リスク指標を計算"""
        if equity_curve.empty:
            return {}
        
        # リターン系列を計算
        returns = equity_curve.pct_change().dropna()
        
        # 年換算リターン（時間足に応じて調整が必要）
        periods_per_year = 365 * 24  # 1時間足の場合
        annual_return = returns.mean() * periods_per_year
        annual_volatility = returns.std() * np.sqrt(periods_per_year)
        
        # シャープレシオ（リスクフリーレート2%と仮定）
        risk_free_rate = 0.02
        sharpe_ratio = (annual_return - risk_free_rate) / annual_volatility if annual_volatility > 0 else 0
        
        # ソルティノレシオ
        downside_returns = returns[returns < 0]
        downside_deviation = downside_returns.std() * np.sqrt(periods_per_year) if len(downside_returns) > 0 else 0
        sortino_ratio = (annual_return - risk_free_rate) / downside_deviation if downside_deviation > 0 else 0
        
        # VaR (5%信頼水準)
        var_5 = np.percentile(returns, 5) if len(returns) > 0 else 0
        
        # 最大ドローダウン詳細
        running_max = equity_curve.expanding().max()
        drawdowns = (equity_curve - running_max) / running_max
        max_drawdown = drawdowns.min()
        
        # ドローダウン期間
        dd_start_idx = None
        dd_end_idx = None
        max_dd_duration = 0
        current_dd_duration = 0
        
        for i, dd in enumerate(drawdowns):
            if dd < 0:
                if dd_start_idx is None:
                    dd_start_idx = i
                current_dd_duration += 1
            else:
                if dd_start_idx is not None:
                    max_dd_duration = max(max_dd_duration, current_dd_duration)
                    dd_start_idx = None
                    current_dd_duration = 0
        
        return {
            'annual_return': annual_return * 100,
            'annual_volatility': annual_volatility * 100,
            'sharpe_ratio': sharpe_ratio,
            'sortino_ratio': sortino_ratio,
            'var_5_percent': var_5 * 100,
            'max_drawdown_percent': max_drawdown * 100,
            'max_drawdown_duration': max_dd_duration,
            'ulcer_index': self.calculate_ulcer_index(equity_curve)
        }
    
    def generate_comprehensive_report(self, results: Dict, trades: List[Dict], 
                                    equity_curve: pd.Series, strategy_name: str) -> Dict:
        """包括的なレポートを生成"""
        
        # 基本指標
        basic_metrics = {
            'strategy_name': strategy_name,
            'total_return': results.get('total_return', 0),
            'final_capital': results.get('final_capital', 0),
            'total_trades': results.get('total_trades', 0),
            'win_rate': results.get('win_rate', 0),
            'profit_factor': results.get('profit_factor', 0),
            'max_drawdown': results.get('max_drawdown', 0)
        }
        
        # 月次分析
        monthly_performance = self.analyze_monthly_performance(trades, equity_curve)
        
        # 連続勝敗
        consecutive_stats = self.calculate_consecutive_wins_losses(trades)
        
        # リカバリーファクター
        recovery_factor = self.calculate_recovery_factor(
            basic_metrics['total_return'], 
            basic_metrics['max_drawdown']
        )
        
        # トレード期間分析
        duration_analysis = self.analyze_trade_duration(trades)
        
        # リスク指標
        risk_metrics = self.calculate_risk_metrics(equity_curve, trades)
        
        return {
            'basic_metrics': basic_metrics,
            'monthly_performance': monthly_performance,
            'consecutive_stats': consecutive_stats,
            'recovery_factor': recovery_factor,
            'duration_analysis': duration_analysis,
            'risk_metrics': risk_metrics
        }
    
    def compare_strategies(self, strategy_results: List[Dict]) -> pd.DataFrame:
        """複数戦略の比較分析"""
        comparison_data = []
        
        for result in strategy_results:
            basic = result['basic_metrics']
            consecutive = result['consecutive_stats']
            risk = result.get('risk_metrics', {})
            
            comparison_data.append({
                '戦略名': basic['strategy_name'],
                '総リターン(%)': basic['total_return'],
                '勝率(%)': basic['win_rate'],
                'プロフィットファクター': basic['profit_factor'],
                '最大ドローダウン(%)': basic['max_drawdown'],
                '最大連続勝利': consecutive['max_consecutive_wins'],
                '最大連続敗北': consecutive['max_consecutive_losses'],
                'リカバリーファクター': result['recovery_factor'],
                'シャープレシオ': risk.get('sharpe_ratio', 0),
                '年間ボラティリティ(%)': risk.get('annual_volatility', 0)
            })
        
        return pd.DataFrame(comparison_data).round(2)
