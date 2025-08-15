import pandas as pd
import numpy as np
from typing import Dict, List, Union
import locale

def format_currency(amount: float, currency: str = "USDT") -> str:
    """通貨フォーマット"""
    try:
        return f"{amount:,.2f} {currency}"
    except:
        return f"{amount:.2f} {currency}"

def format_percentage(value: float, decimals: int = 2) -> str:
    """パーセンテージフォーマット"""
    return f"{value:.{decimals}f}%"

def calculate_performance_metrics(results: Dict) -> Dict:
    """パフォーマンス指標を計算"""
    try:
        initial_capital = results['initial_capital']
        final_capital = results['final_capital']
        total_trades = results['total_trades']
        winning_trades = results['winning_trades']
        losing_trades = results['losing_trades']
        total_profit = results['total_profit']
        total_loss = results['total_loss']
        max_drawdown = results['max_drawdown']
        
        # 基本指標
        total_pnl = final_capital - initial_capital
        total_return = (total_pnl / initial_capital) * 100 if initial_capital > 0 else 0
        win_rate = (winning_trades / max(total_trades, 1)) * 100
        
        # プロフィットファクター
        profit_factor = total_profit / max(total_loss, 0.01) if total_loss > 0 else float('inf')
        
        # その他の指標
        avg_win = total_profit / max(winning_trades, 1) if winning_trades > 0 else 0
        avg_loss = total_loss / max(losing_trades, 1) if losing_trades > 0 else 0
        
        return {
            'total_pnl': total_pnl,
            'total_return': total_return,
            'final_equity': final_capital,
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': win_rate,
            'profit_factor': profit_factor,
            'max_drawdown': max_drawdown,
            'gross_profit': total_profit,
            'gross_loss': total_loss,
            'avg_win': avg_win,
            'avg_loss': avg_loss
        }
    except Exception as e:
        print(f"パフォーマンス指標の計算に失敗しました: {str(e)}")
        return {}

def calculate_sharpe_ratio(returns: pd.Series, risk_free_rate: float = 0.02) -> float:
    """シャープレシオを計算"""
    try:
        excess_returns = returns - risk_free_rate / 252  # 日次リスクフリーレート
        return excess_returns.mean() / excess_returns.std() * np.sqrt(252)
    except:
        return 0.0

def calculate_sortino_ratio(returns: pd.Series, risk_free_rate: float = 0.02) -> float:
    """ソルティノレシオを計算"""
    try:
        excess_returns = returns - risk_free_rate / 252
        downside_returns = excess_returns[excess_returns < 0]
        downside_deviation = downside_returns.std() * np.sqrt(252)
        return (excess_returns.mean() * 252) / downside_deviation if downside_deviation > 0 else 0
    except:
        return 0.0

def calculate_calmar_ratio(returns: pd.Series, max_drawdown: float) -> float:
    """カルマーレシオを計算"""
    try:
        annual_return = returns.mean() * 252
        return annual_return / max(abs(max_drawdown), 0.01)
    except:
        return 0.0

def calculate_var(returns: pd.Series, confidence_level: float = 0.05) -> float:
    """VaR（Value at Risk）を計算"""
    try:
        return np.percentile(returns, confidence_level * 100)
    except:
        return 0.0

def calculate_maximum_drawdown(equity_curve: pd.Series) -> Dict:
    """最大ドローダウンの詳細を計算"""
    try:
        # 累積最高値を計算
        running_max = equity_curve.expanding().max()
        
        # ドローダウンを計算
        drawdown = (equity_curve - running_max) / running_max
        
        # 最大ドローダウン
        max_dd = drawdown.min()
        max_dd_date = drawdown.idxmin()
        
        # ドローダウン期間を計算
        dd_start = running_max[running_max == equity_curve.loc[max_dd_date]].index[0]
        
        # 回復日を計算
        recovery_dates = equity_curve[equity_curve.index > max_dd_date]
        recovery_dates = recovery_dates[recovery_dates >= equity_curve.loc[max_dd_date]]
        recovery_date = recovery_dates.index[0] if len(recovery_dates) > 0 else None
        
        return {
            'max_drawdown_pct': max_dd * 100,
            'max_drawdown_date': max_dd_date,
            'drawdown_start': dd_start,
            'recovery_date': recovery_date,
            'drawdown_duration': (max_dd_date - dd_start).days if dd_start else 0,
            'recovery_duration': (recovery_date - max_dd_date).days if recovery_date else None
        }
    except Exception as e:
        print(f"最大ドローダウンの計算に失敗しました: {str(e)}")
        return {}

def validate_parameters(params: Dict) -> Dict:
    """パラメータの検証"""
    errors = []
    warnings = []
    
    # 必須パラメータの確認
    required_params = ['initial_capital', 'short_ma_period', 'long_ma_period']
    for param in required_params:
        if param not in params or params[param] is None:
            errors.append(f"必須パラメータが不足しています: {param}")
    
    # 数値の妥当性確認
    if 'initial_capital' in params and params['initial_capital'] <= 0:
        errors.append("初期資金は正の値である必要があります")
    
    if 'short_ma_period' in params and 'long_ma_period' in params:
        if params['short_ma_period'] >= params['long_ma_period']:
            errors.append("短期移動平均線の期間は長期移動平均線の期間より短くする必要があります")
    
    if 'rsi_buy_threshold' in params and 'rsi_sell_threshold' in params:
        if params['rsi_buy_threshold'] >= params['rsi_sell_threshold']:
            warnings.append("RSI買い閾値が売り閾値以上です。シグナルが発生しない可能性があります")
    
    if 'stop_loss_pct' in params and params['stop_loss_pct'] <= 0:
        warnings.append("ストップロス率が0以下です。リスク管理が機能しません")
    
    if 'take_profit_pct' in params and params['take_profit_pct'] <= 0:
        warnings.append("テイクプロフィット率が0以下です")
    
    return {
        'is_valid': len(errors) == 0,
        'errors': errors,
        'warnings': warnings
    }

def optimize_parameters_grid(data: pd.DataFrame, parameter_ranges: Dict, 
                           simulator_class, objective_function: str = 'total_return') -> Dict:
    """グリッドサーチによるパラメータ最適化"""
    from itertools import product
    
    # パラメータ組み合わせを生成
    param_names = list(parameter_ranges.keys())
    param_values = list(parameter_ranges.values())
    
    results = []
    best_score = -float('inf')
    best_params = None
    
    for combination in product(*param_values):
        params = dict(zip(param_names, combination))
        
        try:
            # シミュレーターのインスタンスを作成
            simulator = simulator_class(**params)
            
            # シミュレーション実行
            result = simulator.run_simulation(data, **params)
            
            # 目的関数の値を取得
            score = result.get(objective_function, -float('inf'))
            
            results.append({
                'params': params,
                'score': score,
                'result': result
            })
            
            if score > best_score:
                best_score = score
                best_params = params
        
        except Exception as e:
            print(f"パラメータ組み合わせでエラー: {params}, エラー: {str(e)}")
            continue
    
    return {
        'best_params': best_params,
        'best_score': best_score,
        'all_results': results
    }

def generate_report(results: Dict, params: Dict) -> str:
    """シミュレーション結果のレポートを生成"""
    try:
        metrics = calculate_performance_metrics(results)
        
        report = f"""
# トレードシミュレーション結果レポート

## パラメータ設定
- 初期資金: {format_currency(params.get('initial_capital', 0))}
- 短期移動平均: {params.get('short_ma_period', 'N/A')}期間
- 長期移動平均: {params.get('long_ma_period', 'N/A')}期間
- RSI期間: {params.get('rsi_period', 'N/A')}
- RSI買い閾値: {params.get('rsi_buy_threshold', 'N/A')}
- RSI売り閾値: {params.get('rsi_sell_threshold', 'N/A')}
- ストップロス: {format_percentage(params.get('stop_loss_pct', 0))}
- テイクプロフィット: {format_percentage(params.get('take_profit_pct', 0))}

## パフォーマンス概要
- **総損益**: {format_currency(metrics.get('total_pnl', 0))}
- **総リターン**: {format_percentage(metrics.get('total_return', 0))}
- **最終資産額**: {format_currency(metrics.get('final_equity', 0))}

## トレード統計
- **総取引回数**: {metrics.get('total_trades', 0)}回
- **勝ちトレード**: {metrics.get('winning_trades', 0)}回
- **負けトレード**: {metrics.get('losing_trades', 0)}回
- **勝率**: {format_percentage(metrics.get('win_rate', 0))}

## リスク指標
- **プロフィットファクター**: {metrics.get('profit_factor', 0):.2f}
- **最大ドローダウン**: {format_percentage(metrics.get('max_drawdown', 0))}
- **総利益**: {format_currency(metrics.get('gross_profit', 0))}
- **総損失**: {format_currency(metrics.get('gross_loss', 0))}

---
*本レポートはシミュレーション結果であり、実際の投資結果を保証するものではありません。*
        """
        
        return report.strip()
    
    except Exception as e:
        return f"レポート生成中にエラーが発生しました: {str(e)}"

def export_results_to_csv(results: Dict, filename: str = "simulation_results.csv") -> bool:
    """結果をCSVファイルにエクスポート"""
    try:
        # トレード履歴をDataFrameに変換
        if 'trades' in results and results['trades']:
            trades_df = pd.DataFrame(results['trades'])
            trades_df.to_csv(filename, index=False)
            return True
        else:
            print("エクスポートするトレードデータがありません")
            return False
    except Exception as e:
        print(f"CSVエクスポートに失敗しました: {str(e)}")
        return False

def calculate_correlation_matrix(price_data: Dict[str, pd.Series]) -> pd.DataFrame:
    """複数通貨ペアの相関行列を計算"""
    try:
        # データを結合
        combined_data = pd.DataFrame(price_data)
        
        # 相関行列を計算
        correlation_matrix = combined_data.corr()
        
        return correlation_matrix
    
    except Exception as e:
        print(f"相関行列の計算に失敗しました: {str(e)}")
        return pd.DataFrame()
