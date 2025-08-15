import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
import sys

# パスを追加
sys.path.append(os.path.join(os.path.dirname(__file__)))

from data_loader import DataLoader
from indicators import TechnicalIndicators
from simulator import TradingSimulator
from visualizer import ChartVisualizer
from utils import format_currency, calculate_performance_metrics
from strategies import StrategyManager
from detailed_analyzer import DetailedAnalyzer

def main():
    st.set_page_config(
        page_title="仮想通貨トレードシミュレーター",
        page_icon="📈",
        layout="wide"
    )
    
    st.title("📈 仮想通貨トレード設定シミュレーションアプリ")
    st.markdown("過去の市場データを用いて複数の自動売買戦略をシミュレートし、詳細な分析を行います。")
    
    # サイドバーでパラメータ設定
    with st.sidebar:
        st.header("🔧 設定パラメータ")
        
        # 戦略選択
        st.subheader("🎯 戦略選択")
        strategy_manager = StrategyManager()
        available_strategies = strategy_manager.get_available_strategies()
        
        selected_strategy_key = st.selectbox(
            "トレード戦略",
            options=list(available_strategies.keys()),
            format_func=lambda x: available_strategies[x],
            index=4  # デフォルトでハイブリッド戦略
        )
        
        # データ設定
        st.subheader("📊 データ設定")
        currency_pair = st.selectbox(
            "通貨ペア",
            ["BTC/USDT", "ETH/USDT", "ADA/USDT", "SOL/USDT", "DOGE/USDT"],
            index=0
        )
        
        timeframe = st.selectbox(
            "時間足",
            ["1h", "4h", "1d"],
            index=1
        )
        
        # 期間設定
        end_date = st.date_input(
            "終了日",
            value=datetime.now().date(),
            max_value=datetime.now().date()
        )
        
        start_date = st.date_input(
            "開始日",
            value=end_date - timedelta(days=365),
            max_value=end_date
        )
        
        # 初期設定
        st.subheader("💰 資金設定")
        initial_capital = st.number_input(
            "初期資金 (USDT)",
            min_value=100.0,
            value=10000.0,
            step=100.0
        )
        
        trade_amount_type = st.radio(
            "取引量設定",
            ["固定額", "資金割合"]
        )
        
        if trade_amount_type == "固定額":
            trade_amount = st.number_input(
                "1回あたりの取引額 (USDT)",
                min_value=10.0,
                value=1000.0,
                step=10.0
            )
            trade_percentage = None
        else:
            trade_percentage = st.slider(
                "資金に対する割合 (%)",
                min_value=1,
                max_value=100,
                value=10
            )
            trade_amount = None
        
        # 戦略固有のパラメータ設定
        st.subheader("📊 戦略パラメータ")
        strategy_params = {}
        selected_strategy = strategy_manager.get_strategy(selected_strategy_key)
        
        if selected_strategy:
            required_params = selected_strategy.get_required_params()
            
            for param_name, param_config in required_params.items():
                if param_config['type'] == 'int':
                    strategy_params[param_name] = st.number_input(
                        param_name.replace('_', ' ').title(),
                        min_value=param_config['min'],
                        max_value=param_config['max'],
                        value=param_config['default'],
                        step=1
                    )
                elif param_config['type'] == 'float':
                    strategy_params[param_name] = st.number_input(
                        param_name.replace('_', ' ').title(),
                        min_value=param_config['min'],
                        max_value=param_config['max'],
                        value=param_config['default'],
                        step=0.1
                    )
        
        # リスク管理設定
        st.subheader("⚠️ リスク管理設定")
        stop_loss_pct = st.slider(
            "ロスカット率 (%)",
            min_value=1.0,
            max_value=20.0,
            value=5.0,
            step=0.5
        )
        
        take_profit_pct = st.slider(
            "テイクプロフィット率 (%)",
            min_value=1.0,
            max_value=50.0,
            value=10.0,
            step=0.5
        )
        
        fee_rate = st.slider(
            "取引手数料率 (%)",
            min_value=0.01,
            max_value=1.0,
            value=0.075,
            step=0.005
        )
        
        # ボタン
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🚀 シミュレーション実行", type="primary"):
                st.session_state.run_simulation = True
        
        with col2:
            if st.button("📈 サンプルデータ生成"):
                st.session_state.generate_sample_data = True
        
        # 複数戦略比較
        st.subheader("🔍 複数戦略比較")
        if st.button("📊 全戦略比較実行"):
            st.session_state.run_all_strategies = True
    
    # メインエリア
    if hasattr(st.session_state, 'generate_sample_data') and st.session_state.generate_sample_data:
        generate_sample_data(currency_pair, timeframe, start_date, end_date)
        st.session_state.generate_sample_data = False
    
    if hasattr(st.session_state, 'run_simulation') and st.session_state.run_simulation:
        run_simulation(
            currency_pair, timeframe, start_date, end_date,
            initial_capital, trade_amount, trade_percentage,
            selected_strategy_key, strategy_params,
            stop_loss_pct, take_profit_pct, fee_rate
        )
        st.session_state.run_simulation = False
    elif hasattr(st.session_state, 'run_all_strategies') and st.session_state.run_all_strategies:
        run_all_strategies_comparison(
            currency_pair, timeframe, start_date, end_date,
            initial_capital, trade_amount, trade_percentage,
            stop_loss_pct, take_profit_pct, fee_rate
        )
        st.session_state.run_all_strategies = False
    else:
        # 初期表示
        show_welcome_message()

def generate_sample_data(currency_pair, timeframe, start_date, end_date):
    """サンプルデータを生成する"""
    st.header("📈 サンプルデータ生成")
    
    with st.spinner("サンプルデータを生成中..."):
        try:
            data_loader = DataLoader()
            data = data_loader.generate_sample_data(
                currency_pair, timeframe, start_date, end_date
            )
            
            st.success(f"サンプルデータを生成しました（{len(data)}件のデータ）")
            
            # データプレビュー
            st.subheader("データプレビュー")
            st.dataframe(data.head(10))
            
            # 基本的なチャート表示
            fig = go.Figure(data=go.Candlestick(
                x=data.index,
                open=data['open'],
                high=data['high'],
                low=data['low'],
                close=data['close']
            ))
            
            fig.update_layout(
                title=f"{currency_pair} - {timeframe} ローソク足チャート",
                xaxis_title="日時",
                yaxis_title="価格 (USDT)",
                height=600
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
        except Exception as e:
            st.error(f"サンプルデータの生成に失敗しました: {str(e)}")

def run_simulation(currency_pair, timeframe, start_date, end_date,
                  initial_capital, trade_amount, trade_percentage,
                  selected_strategy_key, strategy_params,
                  stop_loss_pct, take_profit_pct, fee_rate):
    """シミュレーションを実行する"""
    
    st.header("🚀 シミュレーション結果")
    
    with st.spinner("シミュレーションを実行中..."):
        try:
            # データ読み込み
            data_loader = DataLoader()
            data = data_loader.load_data(currency_pair, timeframe, start_date, end_date)
            
            if data is None or len(data) == 0:
                st.error("データが見つかりません。先にサンプルデータを生成してください。")
                return
            
            # 戦略とシミュレーター準備
            strategy_manager = StrategyManager()
            selected_strategy = strategy_manager.get_strategy(selected_strategy_key)
            
            simulator = TradingSimulator(
                initial_capital=initial_capital,
                trade_amount=trade_amount,
                trade_percentage=trade_percentage,
                stop_loss_pct=stop_loss_pct / 100,
                take_profit_pct=take_profit_pct / 100,
                fee_rate=fee_rate / 100
            )
            
            # シミュレーション実行
            results = simulator.run_simulation(data, selected_strategy, **strategy_params)
            
            # 詳細分析
            analyzer = DetailedAnalyzer()
            detailed_analysis = analyzer.generate_comprehensive_report(
                results, results['trades'], results['equity_curve'], 
                selected_strategy.get_strategy_name()
            )
            
            # 結果表示
            display_detailed_results(data, results, detailed_analysis, currency_pair, timeframe)
            
        except Exception as e:
            st.error(f"シミュレーションの実行に失敗しました: {str(e)}")
            st.exception(e)

def run_all_strategies_comparison(currency_pair, timeframe, start_date, end_date,
                                initial_capital, trade_amount, trade_percentage,
                                stop_loss_pct, take_profit_pct, fee_rate):
    """全戦略の比較実行"""
    
    st.header("📊 全戦略比較結果")
    
    with st.spinner("全戦略のシミュレーションを実行中..."):
        try:
            # データ読み込み
            data_loader = DataLoader()
            data = data_loader.load_data(currency_pair, timeframe, start_date, end_date)
            
            if data is None or len(data) == 0:
                st.error("データが見つかりません。先にサンプルデータを生成してください。")
                return
            
            strategy_manager = StrategyManager()
            available_strategies = strategy_manager.get_available_strategies()
            all_results = []
            
            # 各戦略でシミュレーション実行
            progress_bar = st.progress(0)
            for i, (strategy_key, strategy_name) in enumerate(available_strategies.items()):
                strategy = strategy_manager.get_strategy(strategy_key)
                
                # デフォルトパラメータを使用
                default_params = {}
                required_params = strategy.get_required_params()
                for param_name, param_config in required_params.items():
                    default_params[param_name] = param_config['default']
                
                simulator = TradingSimulator(
                    initial_capital=initial_capital,
                    trade_amount=trade_amount,
                    trade_percentage=trade_percentage,
                    stop_loss_pct=stop_loss_pct / 100,
                    take_profit_pct=take_profit_pct / 100,
                    fee_rate=fee_rate / 100
                )
                
                results = simulator.run_simulation(data, strategy, **default_params)
                
                # 詳細分析
                analyzer = DetailedAnalyzer()
                detailed_analysis = analyzer.generate_comprehensive_report(
                    results, results['trades'], results['equity_curve'], strategy_name
                )
                
                all_results.append(detailed_analysis)
                progress_bar.progress((i + 1) / len(available_strategies))
            
            # 比較結果表示
            display_strategy_comparison(all_results)
            
        except Exception as e:
            st.error(f"戦略比較の実行に失敗しました: {str(e)}")
            st.exception(e)

def display_detailed_results(data, results, detailed_analysis, currency_pair, timeframe):
    """詳細結果を表示する"""
    
    basic_metrics = detailed_analysis['basic_metrics']
    consecutive_stats = detailed_analysis['consecutive_stats']
    monthly_performance = detailed_analysis['monthly_performance']
    recovery_factor = detailed_analysis['recovery_factor']
    duration_analysis = detailed_analysis.get('duration_analysis', {})
    risk_metrics = detailed_analysis.get('risk_metrics', {})
    
    # パフォーマンス指標
    st.subheader("📊 基本パフォーマンス指標")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("総損益", format_currency(basic_metrics['final_capital'] - basic_metrics.get('initial_capital', 10000)), 
                 delta=f"{basic_metrics['total_return']:.2f}%")
        st.metric("最終資産額", format_currency(basic_metrics['final_capital']))
    
    with col2:
        st.metric("取引回数", basic_metrics['total_trades'])
        st.metric("勝率", f"{basic_metrics['win_rate']:.2f}%")
    
    with col3:
        st.metric("プロフィットファクター", f"{basic_metrics['profit_factor']:.2f}")
        st.metric("最大ドローダウン", f"{basic_metrics['max_drawdown']:.2f}%")
    
    with col4:
        st.metric("リカバリーファクター", f"{recovery_factor:.2f}")
        st.metric("最大連続勝利", consecutive_stats['max_consecutive_wins'])
        st.metric("最大連続敗北", consecutive_stats['max_consecutive_losses'])
    
    # 詳細リスク指標
    if risk_metrics:
        st.subheader("⚠️ 詳細リスク指標")
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("年間リターン", f"{risk_metrics.get('annual_return', 0):.2f}%")
            st.metric("年間ボラティリティ", f"{risk_metrics.get('annual_volatility', 0):.2f}%")
        
        with col2:
            st.metric("シャープレシオ", f"{risk_metrics.get('sharpe_ratio', 0):.2f}")
            st.metric("ソルティノレシオ", f"{risk_metrics.get('sortino_ratio', 0):.2f}")
        
        with col3:
            st.metric("VaR (5%)", f"{risk_metrics.get('var_5_percent', 0):.2f}%")
            st.metric("アルサー指数", f"{risk_metrics.get('ulcer_index', 0):.2f}")
        
        with col4:
            if duration_analysis:
                st.metric("平均保有時間", f"{duration_analysis.get('avg_duration_hours', 0):.1f}h")
                st.metric("最大保有時間", f"{duration_analysis.get('max_duration_hours', 0):.1f}h")
    
    # 月次パフォーマンス
    if not monthly_performance.empty:
        st.subheader("📅 月次パフォーマンス")
        st.dataframe(monthly_performance, use_container_width=True)
        
        # 月次パフォーマンスグラフ
        fig_monthly = go.Figure()
        fig_monthly.add_trace(go.Bar(
            x=monthly_performance['year_month'].astype(str),
            y=monthly_performance['月間損益'],
            name='月間損益',
            marker_color=['green' if x > 0 else 'red' for x in monthly_performance['月間損益']]
        ))
        
        fig_monthly.update_layout(
            title="月間損益推移",
            xaxis_title="月",
            yaxis_title="損益 (USDT)",
            height=400
        )
        
        st.plotly_chart(fig_monthly, use_container_width=True)
    
    # 資産曲線グラフ
    st.subheader("📈 資産曲線")
    equity_chart = create_equity_chart(results['equity_curve'])
    st.plotly_chart(equity_chart, use_container_width=True)
    
    # トレード履歴
    st.subheader("📋 トレード履歴")
    if len(results['trades']) > 0:
        trades_df = pd.DataFrame(results['trades'])
        # 日時フォーマット調整
        trades_df['timestamp'] = pd.to_datetime(trades_df['timestamp']).dt.strftime('%Y-%m-%d %H:%M')
        st.dataframe(trades_df, use_container_width=True)
    else:
        st.info("シミュレーション期間中にトレードは発生しませんでした。")
    
    # チャート分析
    st.subheader("📊 チャート分析")
    chart_visualizer = ChartVisualizer()
    chart = chart_visualizer.create_full_chart(
        data, results['signals'], results['trades'], currency_pair, timeframe
    )
    st.plotly_chart(chart, use_container_width=True)

def display_strategy_comparison(all_results):
    """戦略比較結果を表示"""
    
    st.subheader("🏆 戦略比較サマリー")
    
    # 比較テーブル作成
    analyzer = DetailedAnalyzer()
    comparison_df = analyzer.compare_strategies(all_results)
    
    # 最高パフォーマンス戦略をハイライト
    best_return_idx = comparison_df['総リターン(%)'].idxmax()
    best_sharpe_idx = comparison_df['シャープレシオ'].idxmax()
    best_recovery_idx = comparison_df['リカバリーファクター'].idxmax()
    
    st.markdown(f"""
    **🥇 最高リターン**: {comparison_df.loc[best_return_idx, '戦略名']} ({comparison_df.loc[best_return_idx, '総リターン(%)']:.2f}%)
    
    **📊 最高シャープレシオ**: {comparison_df.loc[best_sharpe_idx, '戦略名']} ({comparison_df.loc[best_sharpe_idx, 'シャープレシオ']:.2f})
    
    **💪 最高リカバリーファクター**: {comparison_df.loc[best_recovery_idx, '戦略名']} ({comparison_df.loc[best_recovery_idx, 'リカバリーファクター']:.2f})
    """)
    
    # 比較テーブル表示
    st.dataframe(comparison_df, use_container_width=True)
    
    # パフォーマンス比較チャート
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=['総リターン(%)', 'シャープレシオ', 'プロフィットファクター', '最大ドローダウン(%)'],
        specs=[[{"type": "bar"}, {"type": "bar"}],
               [{"type": "bar"}, {"type": "bar"}]]
    )
    
    # 総リターン
    fig.add_trace(go.Bar(
        x=comparison_df['戦略名'],
        y=comparison_df['総リターン(%)'],
        name='総リターン',
        showlegend=False,
        marker_color='blue'
    ), row=1, col=1)
    
    # シャープレシオ
    fig.add_trace(go.Bar(
        x=comparison_df['戦略名'],
        y=comparison_df['シャープレシオ'],
        name='シャープレシオ',
        showlegend=False,
        marker_color='green'
    ), row=1, col=2)
    
    # プロフィットファクター
    fig.add_trace(go.Bar(
        x=comparison_df['戦略名'],
        y=comparison_df['プロフィットファクター'],
        name='プロフィットファクター',
        showlegend=False,
        marker_color='orange'
    ), row=2, col=1)
    
    # 最大ドローダウン（負の値なので絶対値）
    fig.add_trace(go.Bar(
        x=comparison_df['戦略名'],
        y=comparison_df['最大ドローダウン(%)'].abs(),
        name='最大ドローダウン',
        showlegend=False,
        marker_color='red'
    ), row=2, col=2)
    
    fig.update_layout(
        title="戦略パフォーマンス比較",
        height=600
    )
    
    st.plotly_chart(fig, use_container_width=True)

def create_equity_chart(equity_curve):
    """資産曲線チャートを作成"""
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=equity_curve.index,
        y=equity_curve.values,
        mode='lines',
        name='資産額',
        line=dict(color='blue', width=2)
    ))
    
    fig.update_layout(
        title="資産曲線",
        xaxis_title="日時",
        yaxis_title="資産額 (USDT)",
        height=400,
        showlegend=True
    )
    
    return fig

def show_welcome_message():
    """ウェルカムメッセージを表示"""
    st.header("👋 ようこそ！")
    
    st.markdown("""
    このアプリケーションでは、複数の仮想通貨自動売買戦略をシミュレートできます。
    
    ### 🚀 使用方法
    
    1. **サンプルデータ生成**: 左のサイドバーで通貨ペア、期間、時間足を設定し、「サンプルデータ生成」ボタンをクリック
    2. **戦略選択**: 利用可能な戦略から選択し、パラメータを設定
    3. **シミュレーション実行**: 「シミュレーション実行」ボタンをクリックして結果を確認
    4. **戦略比較**: 「全戦略比較実行」で複数戦略の性能を一度に比較
    
    ### 📊 利用可能な戦略
    
    - **移動平均線クロス戦略**: ゴールデンクロス・デッドクロスによる売買
    - **RSI戦略**: RSI指標による逆張り戦略
    - **MACD戦略**: MACDクロスによる売買
    - **ボリンジャーバンド戦略**: バンドタッチによる逆張り
    - **ハイブリッド戦略**: 移動平均線 + RSIの複合戦略
    
    ### 📈 詳細分析機能
    
    - **月次パフォーマンス**: 月ごとの損益とリターン分析
    - **連続勝敗**: 最大連続勝利・敗北数の計算
    - **リカバリーファクター**: リスク調整後リターンの評価
    - **詳細リスク指標**: シャープレシオ、ソルティノレシオ、VaRなど
    - **トレード期間分析**: 平均保有時間の分析
    
    ### ⚠️ 注意事項
    
    - これはシミュレーションツールです。実際の投資判断には使用しないでください
    - 過去のパフォーマンスは将来の結果を保証するものではありません
    - 実際の取引には様々なリスクが伴います
    """)

if __name__ == "__main__":
    main()
