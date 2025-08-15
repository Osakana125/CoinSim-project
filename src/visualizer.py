import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np

class ChartVisualizer:
    """チャート可視化を担当するクラス"""
    
    def __init__(self):
        self.colors = {
            'bullish': '#26a69a',
            'bearish': '#ef5350',
            'ma_short': '#ff9800',
            'ma_long': '#2196f3',
            'rsi': '#9c27b0',
            'volume': '#607d8b',
            'buy_signal': '#4caf50',
            'sell_signal': '#f44336',
            'support': '#8bc34a',
            'resistance': '#ff5722'
        }
    
    def create_candlestick_chart(self, data: pd.DataFrame, title: str = "価格チャート") -> go.Figure:
        """ローソク足チャートを作成"""
        fig = go.Figure(data=go.Candlestick(
            x=data.index,
            open=data['open'],
            high=data['high'],
            low=data['low'],
            close=data['close'],
            name="価格",
            increasing_line_color=self.colors['bullish'],
            decreasing_line_color=self.colors['bearish']
        ))
        
        fig.update_layout(
            title=title,
            xaxis_title="日時",
            yaxis_title="価格 (USDT)",
            xaxis_rangeslider_visible=False
        )
        
        return fig
    
    def add_moving_averages(self, fig: go.Figure, data: pd.DataFrame, 
                           short_period: int, long_period: int):
        """移動平均線を追加"""
        short_ma_col = f'ma_short_{short_period}'
        long_ma_col = f'ma_long_{long_period}'
        
        if short_ma_col in data.columns:
            fig.add_trace(go.Scatter(
                x=data.index,
                y=data[short_ma_col],
                mode='lines',
                name=f'短期MA({short_period})',
                line=dict(color=self.colors['ma_short'], width=2)
            ))
        
        if long_ma_col in data.columns:
            fig.add_trace(go.Scatter(
                x=data.index,
                y=data[long_ma_col],
                mode='lines',
                name=f'長期MA({long_period})',
                line=dict(color=self.colors['ma_long'], width=2)
            ))
    
    def add_rsi_subplot(self, fig: go.Figure, data: pd.DataFrame, rsi_period: int = 14,
                       buy_threshold: int = 30, sell_threshold: int = 70, row: int = 2):
        """RSIサブプロットを追加"""
        rsi_col = f'rsi_{rsi_period}'
        
        if rsi_col in data.columns:
            # RSIライン
            fig.add_trace(go.Scatter(
                x=data.index,
                y=data[rsi_col],
                mode='lines',
                name=f'RSI({rsi_period})',
                line=dict(color=self.colors['rsi'], width=2),
                yaxis='y2'
            ), row=row, col=1)
            
            # 閾値ライン
            fig.add_hline(
                y=buy_threshold, 
                line_dash="dash", 
                line_color="green", 
                annotation_text=f"買い閾値({buy_threshold})",
                row=row, col=1
            )
            
            fig.add_hline(
                y=sell_threshold, 
                line_dash="dash", 
                line_color="red", 
                annotation_text=f"売り閾値({sell_threshold})",
                row=row, col=1
            )
    
    def add_volume_subplot(self, fig: go.Figure, data: pd.DataFrame, row: int = 3):
        """ボリュームサブプロットを追加"""
        colors = ['red' if close < open_ else 'green' 
                 for close, open_ in zip(data['close'], data['open'])]
        
        fig.add_trace(go.Bar(
            x=data.index,
            y=data['volume'],
            name='出来高',
            marker_color=colors,
            opacity=0.7
        ), row=row, col=1)
    
    def add_trade_signals(self, fig: go.Figure, signals: dict, trades: list):
        """売買シグナルと実際の取引を追加"""
        # 買いシグナル
        if signals['buy_signals']['timestamps']:
            fig.add_trace(go.Scatter(
                x=signals['buy_signals']['timestamps'],
                y=signals['buy_signals']['prices'],
                mode='markers',
                name='買いシグナル',
                marker=dict(
                    symbol='triangle-up',
                    size=12,
                    color=self.colors['buy_signal']
                )
            ))
        
        # 売りシグナル
        if signals['sell_signals']['timestamps']:
            fig.add_trace(go.Scatter(
                x=signals['sell_signals']['timestamps'],
                y=signals['sell_signals']['prices'],
                mode='markers',
                name='売りシグナル',
                marker=dict(
                    symbol='triangle-down',
                    size=12,
                    color=self.colors['sell_signal']
                )
            ))
        
        # 実際の取引
        buy_trades = [t for t in trades if t['type'] == 'BUY']
        sell_trades = [t for t in trades if t['type'] == 'SELL']
        
        if buy_trades:
            fig.add_trace(go.Scatter(
                x=[t['timestamp'] for t in buy_trades],
                y=[t['price'] for t in buy_trades],
                mode='markers',
                name='実際の買い',
                marker=dict(
                    symbol='circle',
                    size=10,
                    color='darkgreen',
                    line=dict(width=2, color='white')
                )
            ))
        
        if sell_trades:
            fig.add_trace(go.Scatter(
                x=[t['timestamp'] for t in sell_trades],
                y=[t['price'] for t in sell_trades],
                mode='markers',
                name='実際の売り',
                marker=dict(
                    symbol='circle',
                    size=10,
                    color='darkred',
                    line=dict(width=2, color='white')
                )
            ))
    
    def create_full_chart(self, data: pd.DataFrame, signals: dict, trades: list,
                         currency_pair: str, timeframe: str) -> go.Figure:
        """完全なチャートを作成（価格、RSI、ボリューム）"""
        # サブプロットを作成
        fig = make_subplots(
            rows=3, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.03,
            subplot_titles=['価格チャート', 'RSI', '出来高'],
            row_heights=[0.6, 0.2, 0.2]
        )
        
        # ローソク足チャート
        fig.add_trace(go.Candlestick(
            x=data.index,
            open=data['open'],
            high=data['high'],
            low=data['low'],
            close=data['close'],
            name="価格",
            increasing_line_color=self.colors['bullish'],
            decreasing_line_color=self.colors['bearish']
        ), row=1, col=1)
        
        # 移動平均線を追加
        for col in data.columns:
            if col.startswith('ma_short_'):
                period = col.split('_')[-1]
                fig.add_trace(go.Scatter(
                    x=data.index,
                    y=data[col],
                    mode='lines',
                    name=f'短期MA({period})',
                    line=dict(color=self.colors['ma_short'], width=2)
                ), row=1, col=1)
            elif col.startswith('ma_long_'):
                period = col.split('_')[-1]
                fig.add_trace(go.Scatter(
                    x=data.index,
                    y=data[col],
                    mode='lines',
                    name=f'長期MA({period})',
                    line=dict(color=self.colors['ma_long'], width=2)
                ), row=1, col=1)
        
        # RSIを追加
        for col in data.columns:
            if col.startswith('rsi_'):
                period = col.split('_')[-1]
                fig.add_trace(go.Scatter(
                    x=data.index,
                    y=data[col],
                    mode='lines',
                    name=f'RSI({period})',
                    line=dict(color=self.colors['rsi'], width=2)
                ), row=2, col=1)
                
                # RSI閾値ライン
                fig.add_hline(y=30, line_dash="dash", line_color="green", row=2, col=1)
                fig.add_hline(y=70, line_dash="dash", line_color="red", row=2, col=1)
                break
        
        # ボリューム
        colors = ['red' if close < open_ else 'green' 
                 for close, open_ in zip(data['close'], data['open'])]
        
        fig.add_trace(go.Bar(
            x=data.index,
            y=data['volume'],
            name='出来高',
            marker_color=colors,
            opacity=0.7
        ), row=3, col=1)
        
        # 売買シグナルと取引を追加
        self.add_trade_signals(fig, signals, trades)
        
        # レイアウト設定
        fig.update_layout(
            title=f"{currency_pair} - {timeframe} トレード分析",
            xaxis_title="日時",
            height=800,
            showlegend=True,
            xaxis_rangeslider_visible=False
        )
        
        # Y軸設定
        fig.update_yaxes(title_text="価格 (USDT)", row=1, col=1)
        fig.update_yaxes(title_text="RSI", row=2, col=1, range=[0, 100])
        fig.update_yaxes(title_text="出来高", row=3, col=1)
        
        return fig
    
    def create_equity_curve_chart(self, equity_curve: pd.Series, initial_capital: float) -> go.Figure:
        """資産曲線チャートを作成"""
        fig = go.Figure()
        
        # 資産曲線
        fig.add_trace(go.Scatter(
            x=equity_curve.index,
            y=equity_curve.values,
            mode='lines',
            name='資産額',
            line=dict(color='blue', width=3)
        ))
        
        # 初期資金ライン
        fig.add_hline(
            y=initial_capital,
            line_dash="dash",
            line_color="gray",
            annotation_text=f"初期資金: {initial_capital:,.0f} USDT"
        )
        
        # 最高値と最安値をマーク
        max_equity = equity_curve.max()
        min_equity = equity_curve.min()
        
        max_idx = equity_curve.idxmax()
        min_idx = equity_curve.idxmin()
        
        fig.add_trace(go.Scatter(
            x=[max_idx],
            y=[max_equity],
            mode='markers',
            name='最高値',
            marker=dict(symbol='star', size=15, color='gold')
        ))
        
        fig.add_trace(go.Scatter(
            x=[min_idx],
            y=[min_equity],
            mode='markers',
            name='最安値',
            marker=dict(symbol='x', size=15, color='red')
        ))
        
        fig.update_layout(
            title="資産曲線",
            xaxis_title="日時",
            yaxis_title="資産額 (USDT)",
            height=500,
            showlegend=True
        )
        
        return fig
    
    def create_performance_comparison_chart(self, results_list: list, labels: list) -> go.Figure:
        """複数戦略のパフォーマンス比較チャート"""
        metrics = ['total_return', 'win_rate', 'profit_factor', 'max_drawdown']
        metric_names = ['総リターン(%)', '勝率(%)', 'プロフィットファクター', '最大ドローダウン(%)']
        
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=metric_names,
            specs=[[{"type": "bar"}, {"type": "bar"}],
                   [{"type": "bar"}, {"type": "bar"}]]
        )
        
        for i, (metric, name) in enumerate(zip(metrics, metric_names)):
            row = i // 2 + 1
            col = i % 2 + 1
            
            values = [result[metric] for result in results_list]
            
            fig.add_trace(go.Bar(
                x=labels,
                y=values,
                name=name,
                showlegend=False
            ), row=row, col=col)
        
        fig.update_layout(
            title="戦略パフォーマンス比較",
            height=600
        )
        
        return fig
    
    def create_drawdown_chart(self, equity_curve: pd.Series) -> go.Figure:
        """ドローダウンチャートを作成"""
        # 累積最高値を計算
        running_max = equity_curve.expanding().max()
        
        # ドローダウンを計算
        drawdown = (equity_curve - running_max) / running_max * 100
        
        fig = go.Figure()
        
        # ドローダウン
        fig.add_trace(go.Scatter(
            x=drawdown.index,
            y=drawdown.values,
            mode='lines',
            name='ドローダウン',
            line=dict(color='red', width=2),
            fill='tonexty'
        ))
        
        # ゼロライン
        fig.add_hline(y=0, line_color="black", line_width=1)
        
        fig.update_layout(
            title="ドローダウン推移",
            xaxis_title="日時",
            yaxis_title="ドローダウン (%)",
            height=400
        )
        
        return fig
