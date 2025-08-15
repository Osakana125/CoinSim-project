"""
ライブトレーディング用UIコンポーネント
リアルタイムデータ表示とライブシミュレーション管理（デモモード対応）
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import time
from datetime import datetime, timedelta
import asyncio
from typing import Dict, List
from strategies import StrategyManager
from styles import (
    create_metric_card, create_success_message, create_warning_message, 
    create_error_message
)

# デモモード対応
try:
    from live_trading import RealTimeDataFetcher, MarketDataManager
    REAL_MODE = True
except ImportError:
    from demo_trading import DemoDataFetcher as RealTimeDataFetcher
    from demo_trading import DemoMarketDataManager as MarketDataManager
    REAL_MODE = False

# 共通シミュレーター
from live_simulator import LiveTradingSimulator

if not REAL_MODE:
    st.info("🔧 デモモードで実行中 - シミュレーション用のダミーデータを使用しています")

class LiveTradingUI:
    """ライブトレーディングUI管理クラス"""
    
    def __init__(self):
        # デモモード優先で初期化
        try:
            if REAL_MODE:
                self.data_fetcher = RealTimeDataFetcher()
                self.market_manager = MarketDataManager()
            else:
                from demo_trading import DemoDataFetcher, DemoMarketDataManager
                self.data_fetcher = DemoDataFetcher()
                self.market_manager = DemoMarketDataManager()
        except Exception as e:
            # フォールバックでデモモード
            from demo_trading import DemoDataFetcher, DemoMarketDataManager
            self.data_fetcher = DemoDataFetcher()
            self.market_manager = DemoMarketDataManager()
            st.warning(f"リアルデータ接続に失敗しました。デモモードで実行します: {str(e)}")
        
        self.simulator = None
        
        # セッション状態の初期化
        if 'live_trading_active' not in st.session_state:
            st.session_state.live_trading_active = False
        if 'live_data_cache' not in st.session_state:
            st.session_state.live_data_cache = {}
        if 'price_alerts' not in st.session_state:
            st.session_state.price_alerts = []
    
    def render_market_overview(self):
        """マーケット概要を表示"""
        st.markdown("### 📊 リアルタイムマーケット概要")
        
        # 主要通貨ペアの選択
        major_pairs = ['BTC/USDT', 'ETH/USDT', 'ADA/USDT', 'SOL/USDT', 'DOGE/USDT', 'MATIC/USDT']
        
        try:
            market_df = self.market_manager.get_market_overview(major_pairs)
            
            if not market_df.empty:
                # リアルタイム価格表示
                cols = st.columns(3)
                for i, (_, row) in enumerate(market_df.iterrows()):
                    with cols[i % 3]:
                        symbol = row['Symbol']
                        price = row['Price']
                        change = row['Change 24h']
                        
                        # 変化率による色分け
                        change_val = float(change.replace('%', ''))
                        delta_color = "normal" if change_val >= 0 else "inverse"
                        
                        create_metric_card(
                            f"💰 {symbol}",
                            price,
                            delta=change_val,
                            help_text=f"24時間変動: {change}"
                        )
                
                # 詳細テーブル
                st.markdown("#### 📋 詳細マーケットデータ")
                st.dataframe(market_df, use_container_width=True)
                
            else:
                create_warning_message("マーケットデータの取得に失敗しました。")
                
        except Exception as e:
            create_error_message(f"マーケットデータエラー: {str(e)}")
    
    def render_live_trading_controls(self):
        """ライブトレーディング制御パネル"""
        st.markdown("### 🚀 ライブトレーディングシミュレーション")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            # 取引設定
            st.markdown("#### ⚙️ 取引設定")
            
            # 通貨ペア選択
            try:
                available_symbols = self.data_fetcher.get_available_symbols()
                selected_symbol = st.selectbox(
                    "📈 通貨ペア",
                    available_symbols,
                    index=0,
                    help="取引する通貨ペアを選択"
                )
            except:
                selected_symbol = st.selectbox(
                    "📈 通貨ペア",
                    ['BTC/USDT', 'ETH/USDT', 'ADA/USDT'],
                    index=0
                )
            
            # 戦略選択
            strategy_manager = StrategyManager()
            available_strategies = strategy_manager.get_available_strategies()
            
            selected_strategy_key = st.selectbox(
                "🎯 取引戦略",
                list(available_strategies.keys()),
                format_func=lambda x: available_strategies[x],
                index=4,  # ハイブリッド戦略をデフォルト
                help="ライブトレーディングで使用する戦略"
            )
            
            # 資金設定
            initial_capital = st.number_input(
                "💰 初期資金 (USDT)",
                min_value=1000.0,
                max_value=1000000.0,
                value=10000.0,
                step=1000.0,
                help="シミュレーション用の仮想資金"
            )
            
            trade_amount = st.number_input(
                "📊 取引額 (USDT)",
                min_value=100.0,
                max_value=initial_capital * 0.5,
                value=1000.0,
                step=100.0,
                help="1回の取引での投資額"
            )
            
            # リスク管理設定
            st.markdown("#### ⚠️ リスク管理")
            col1_risk, col2_risk = st.columns(2)
            
            with col1_risk:
                stop_loss = st.slider(
                    "🛑 ストップロス (%)",
                    min_value=1.0,
                    max_value=10.0,
                    value=5.0,
                    step=0.5,
                    help="損失がこの割合に達したら自動決済"
                )
            
            with col2_risk:
                take_profit = st.slider(
                    "🎯 テイクプロフィット (%)",
                    min_value=2.0,
                    max_value=20.0,
                    value=10.0,
                    step=1.0,
                    help="利益がこの割合に達したら自動決済"
                )
        
        with col2:
            # 制御ボタン
            st.markdown("#### 🎮 制御パネル")
            
            if not st.session_state.live_trading_active:
                if st.button("🚀 ライブトレーディング開始", type="primary", use_container_width=True):
                    self.start_live_trading(
                        selected_symbol, selected_strategy_key, 
                        initial_capital, trade_amount, stop_loss, take_profit
                    )
            else:
                if st.button("⏹️ ライブトレーディング停止", type="secondary", use_container_width=True):
                    self.stop_live_trading()
            
            # ステータス表示
            if st.session_state.live_trading_active:
                st.markdown("""
                <div style="background: linear-gradient(45deg, #1b5e20 0%, #2e7d32 100%); 
                           padding: 15px; border-radius: 10px; text-align: center; margin: 10px 0;">
                    <strong style="color: white;">🟢 ライブトレーディング実行中</strong>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown("""
                <div style="background: linear-gradient(45deg, #424242 0%, #616161 100%); 
                           padding: 15px; border-radius: 10px; text-align: center; margin: 10px 0;">
                    <strong style="color: white;">⚫ ライブトレーディング停止中</strong>
                </div>
                """, unsafe_allow_html=True)
        
        return selected_symbol, selected_strategy_key
    
    def render_live_performance(self):
        """ライブパフォーマンス表示"""
        if not st.session_state.live_trading_active or not self.simulator:
            st.info("ライブトレーディングを開始するとパフォーマンスが表示されます。")
            return
        
        st.markdown("### 📈 ライブパフォーマンス")
        
        # パフォーマンスサマリー取得
        performance = self.simulator.get_performance_summary()
        
        if performance:
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                create_metric_card(
                    "現在資産",
                    f"${performance['current_equity']:,.2f}",
                    delta=performance['total_return'],
                    help_text="含み損益を含む総資産"
                )
            
            with col2:
                create_metric_card(
                    "現金残高",
                    f"${performance['cash_balance']:,.2f}",
                    help_text="取引可能な現金残高"
                )
            
            with col3:
                create_metric_card(
                    "総収益率",
                    f"{performance['total_return']:.2f}%",
                    delta=performance['total_return'],
                    help_text="初期資金からの収益率"
                )
            
            with col4:
                create_metric_card(
                    "取引回数",
                    str(performance['total_trades']),
                    help_text="実行された取引の総数"
                )
            
            # アクティブポジション
            if performance['active_positions'] > 0:
                st.markdown("#### 📋 アクティブポジション")
                positions_data = []
                for pos_key, position in self.simulator.positions.items():
                    positions_data.append({
                        'Symbol': position['symbol'],
                        'Type': position['type'],
                        'Quantity': f"{position['quantity']:.6f}",
                        'Entry Price': f"${position['entry_price']:.4f}",
                        'Stop Loss': f"${position['stop_loss']:.4f}",
                        'Take Profit': f"${position['take_profit']:.4f}",
                        'Entry Time': position['entry_time'].strftime('%H:%M:%S')
                    })
                
                if positions_data:
                    st.dataframe(pd.DataFrame(positions_data), use_container_width=True)
            
            # 最新取引履歴
            if self.simulator.trade_history:
                st.markdown("#### 📊 最新取引履歴")
                recent_trades = self.simulator.trade_history[-10:]  # 最新10件
                trades_df = pd.DataFrame(recent_trades)
                
                if not trades_df.empty:
                    # タイムスタンプのフォーマット
                    trades_df['timestamp'] = trades_df['timestamp'].dt.strftime('%H:%M:%S')
                    st.dataframe(trades_df, use_container_width=True)
    
    def render_price_alerts(self):
        """価格アラート設定"""
        st.markdown("### 🔔 価格アラート")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            alert_symbol = st.selectbox(
                "通貨ペア",
                ['BTC/USDT', 'ETH/USDT', 'ADA/USDT', 'SOL/USDT'],
                key="alert_symbol"
            )
        
        with col2:
            alert_price = st.number_input(
                "アラート価格 ($)",
                min_value=0.01,
                value=50000.0,
                step=100.0,
                key="alert_price"
            )
        
        with col3:
            alert_type = st.selectbox(
                "条件",
                ["above", "below"],
                format_func=lambda x: "以上" if x == "above" else "以下",
                key="alert_type"
            )
        
        if st.button("🔔 アラート追加", use_container_width=True):
            new_alert = {
                'symbol': alert_symbol,
                'price': alert_price,
                'type': alert_type,
                'created': datetime.now()
            }
            st.session_state.price_alerts.append(new_alert)
            create_success_message(f"{alert_symbol} のアラートを追加しました")
        
        # 既存アラート表示
        if st.session_state.price_alerts:
            st.markdown("#### 📋 設定済みアラート")
            for i, alert in enumerate(st.session_state.price_alerts):
                col1, col2, col3 = st.columns([2, 2, 1])
                
                with col1:
                    st.write(f"**{alert['symbol']}**")
                
                with col2:
                    condition = "以上" if alert['type'] == "above" else "以下"
                    st.write(f"${alert['price']:,.2f} {condition}")
                
                with col3:
                    if st.button("削除", key=f"delete_alert_{i}"):
                        st.session_state.price_alerts.pop(i)
                        st.rerun()
    
    def start_live_trading(self, symbol: str, strategy_key: str, 
                          initial_capital: float, trade_amount: float,
                          stop_loss: float, take_profit: float):
        """ライブトレーディングを開始"""
        try:
            # シミュレーター初期化
            self.simulator = LiveTradingSimulator(
                initial_capital=initial_capital,
                trade_amount=trade_amount
            )
            
            # データフェッチャーを設定
            self.simulator.set_data_fetcher(self.data_fetcher)
            
            # リスク管理設定
            self.simulator.stop_loss_pct = stop_loss / 100
            self.simulator.take_profit_pct = take_profit / 100
            
            # 戦略設定
            strategy_manager = StrategyManager()
            strategy = strategy_manager.get_strategy(strategy_key)
            
            # ライブトレーディング開始
            self.simulator.start_live_trading(symbol, strategy)
            
            st.session_state.live_trading_active = True
            st.session_state.live_trading_symbol = symbol
            st.session_state.live_trading_strategy = strategy_key
            
            mode_text = "リアルモード" if REAL_MODE else "デモモード"
            create_success_message(f"{symbol} で{mode_text}ライブトレーディングを開始しました！")
            
        except Exception as e:
            create_error_message(f"ライブトレーディング開始エラー: {str(e)}")
            import traceback
            st.error(traceback.format_exc())
    
    def stop_live_trading(self):
        """ライブトレーディングを停止"""
        try:
            if self.simulator:
                self.simulator.stop_live_trading()
                
                # 最終パフォーマンス保存
                final_performance = self.simulator.get_performance_summary()
                st.session_state.last_live_performance = final_performance
            
            st.session_state.live_trading_active = False
            create_success_message("ライブトレーディングを停止しました。")
            
        except Exception as e:
            create_error_message(f"ライブトレーディング停止エラー: {str(e)}")
    
    def render_live_chart(self, symbol: str):
        """ライブチャートを表示"""
        try:
            # リアルタイムデータ取得
            ohlcv_data = self.data_fetcher.fetch_ohlcv_data(symbol, '1m', limit=100)
            current_price = self.data_fetcher.fetch_current_price(symbol)
            
            if ohlcv_data is not None and current_price:
                # チャート作成
                fig = make_subplots(
                    rows=2, cols=1,
                    shared_xaxes=True,
                    vertical_spacing=0.05,
                    subplot_titles=[f'{symbol} ライブ価格', '出来高'],
                    row_heights=[0.8, 0.2]
                )
                
                # ローソク足チャート
                fig.add_trace(go.Candlestick(
                    x=ohlcv_data.index,
                    open=ohlcv_data['open'],
                    high=ohlcv_data['high'],
                    low=ohlcv_data['low'],
                    close=ohlcv_data['close'],
                    name='価格'
                ), row=1, col=1)
                
                # 現在価格ライン
                fig.add_hline(
                    y=current_price['price'],
                    line_dash="solid",
                    line_color="yellow",
                    line_width=3,
                    annotation_text=f"現在価格: ${current_price['price']:,.4f}",
                    row=1, col=1
                )
                
                # 出来高
                fig.add_trace(go.Bar(
                    x=ohlcv_data.index,
                    y=ohlcv_data['volume'],
                    name='出来高',
                    marker_color='rgba(55, 126, 184, 0.7)'
                ), row=2, col=1)
                
                # ダークテーマ適用
                fig.update_layout(
                    title=f"🔴 LIVE: {symbol}",
                    height=600,
                    paper_bgcolor='#1a1a1a',
                    plot_bgcolor='#2d2d2d',
                    font_color='#ffffff',
                    xaxis_rangeslider_visible=False
                )
                
                st.plotly_chart(fig, use_container_width=True)
                
                # 現在価格情報
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    create_metric_card(
                        "現在価格",
                        f"${current_price['price']:,.4f}",
                        delta=current_price.get('change_24h', 0),
                        help_text="リアルタイム価格"
                    )
                
                with col2:
                    create_metric_card(
                        "Bid/Ask",
                        f"${current_price.get('bid', 0):,.4f} / ${current_price.get('ask', 0):,.4f}",
                        help_text="買い注文価格 / 売り注文価格"
                    )
                
                with col3:
                    create_metric_card(
                        "24時間出来高",
                        f"{current_price.get('volume', 0):,.0f}",
                        help_text="24時間の取引量"
                    )
            else:
                create_warning_message("ライブデータの取得に失敗しました。")
                
        except Exception as e:
            create_error_message(f"ライブチャートエラー: {str(e)}")

def render_live_trading_page():
    """ライブトレーディングページのメイン関数"""
    live_ui = LiveTradingUI()
    
    st.markdown("## 🔴 ライブトレーディングシミュレーション")
    st.markdown("リアルタイムのマーケットデータを使用して実際の取引環境をシミュレート")
    
    # タブ構成
    tab1, tab2, tab3, tab4 = st.tabs(["📊 マーケット概要", "🚀 ライブトレーディング", "📈 パフォーマンス", "🔔 価格アラート"])
    
    with tab1:
        live_ui.render_market_overview()
    
    with tab2:
        symbol, strategy = live_ui.render_live_trading_controls()
        st.markdown("---")
        live_ui.render_live_chart(symbol)
    
    with tab3:
        live_ui.render_live_performance()
    
    with tab4:
        live_ui.render_price_alerts()
