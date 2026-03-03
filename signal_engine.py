"""
Sinyal motoru - tüm bileşenleri birleştirerek kapsamlı trading sinyalleri üretir.
"""

from typing import Optional

import pandas as pd

import config
from binance_client import BinanceClient
import technical_analysis as ta_module
import ai_signal_generator


class SignalEngine:
    """Tüm analiz bileşenlerini bir araya getiren sinyal motoru."""

    def __init__(self, client: Optional[BinanceClient] = None) -> None:
        """
        SignalEngine'i başlatır.

        Args:
            client: BinanceClient örneği; verilmezse otomatik oluşturulur.
        """
        self.client = client or BinanceClient()

    def _calculate_volume_confirmation(self, df: pd.DataFrame) -> float:
        """
        Hacim konfirmasyonu skorunu hesaplar (0.0 - 1.0).
        Son mumun hacmi ortalamanın üzerindeyse pozitif sinyal.
        """
        if len(df) < 20:
            return 0.5
        avg_volume = df["volume"].iloc[-20:].mean()
        last_volume = df["volume"].iloc[-1]
        if avg_volume <= 0:
            return 0.5
        ratio = last_volume / avg_volume
        # ratio > 1.5 → güçlü hacim, 1.0 → normal, < 0.5 → zayıf hacim
        return min(ratio / 3.0, 1.0)

    def _calculate_final_confidence(
        self,
        tech_score: float,
        ai_confidence: int,
        volume_conf: float,
        timeframe_agreement: float,
    ) -> int:
        """
        Ağırlıklı ortalama ile nihai güven skorunu hesaplar.

        Ağırlıklar:
          - Teknik gösterge konsensüsü: %40
          - AI model güveni: %35
          - Hacim konfirmasyonu: %15
          - Multi-timeframe uyumu: %10
        """
        # tech_score -100..+100 → 0..100 (tüm ağırlıklarda yüzde birimi kullanmak için)
        tech_conf = abs(tech_score)

        final = (
            tech_conf * 0.40
            + ai_confidence * 0.35
            + volume_conf * 100 * 0.15
            + timeframe_agreement * 100 * 0.10
        )
        return int(min(max(round(final), 0), 100))

    def analyze_pair(self, symbol: str, timeframe: str) -> dict:
        """
        Tek bir sembol ve zaman dilimi için kapsamlı analiz yapar.

        Args:
            symbol: İşlem çifti (örn. 'BTCUSDT')
            timeframe: Zaman dilimi (örn. '1h')

        Returns:
            Analiz sonuçlarını içeren dict
        """
        try:
            # 1. Binance'den veri çek
            df = self.client.get_klines(symbol, timeframe)
            ticker = self.client.get_24h_ticker(symbol)
            current_price = ticker["price"]
            change_24h = ticker["change_pct"]

            # 2. Teknik göstergeleri hesapla
            df = ta_module.add_all_indicators(df)

            # 3. Teknik skoru hesapla
            tech_score = ta_module.calculate_technical_score(df)
            signals_dict = ta_module.get_all_signals(df)
            tech_data = ta_module.get_latest_indicator_values(df)

            # 4. Hacim konfirmasyonu
            volume_conf = self._calculate_volume_confirmation(df)

            # 5. AI sinyal üret
            ai_result = ai_signal_generator.generate_ai_signal(
                symbol=symbol,
                current_price=current_price,
                change_24h=change_24h,
                technical_data=tech_data,
                signals_dict=signals_dict,
                score=tech_score,
                timeframe=timeframe,
            )

            # 6. Nihai güven skorunu hesapla (single timeframe → timeframe_agreement=0.5)
            final_confidence = self._calculate_final_confidence(
                tech_score=tech_score,
                ai_confidence=int(ai_result.get("confidence", 50)),
                volume_conf=volume_conf,
                timeframe_agreement=0.5,
            )

            # 7. Sinyal filtreleme
            signal = ai_result.get("signal", "NEUTRAL")
            if final_confidence < config.MIN_CONFIDENCE_THRESHOLD:
                signal = "NEUTRAL"

            return {
                "symbol": symbol,
                "timeframe": timeframe,
                "current_price": current_price,
                "change_24h": change_24h,
                "signal": signal,
                "confidence": final_confidence,
                "ai_confidence": ai_result.get("confidence", 50),
                "tech_score": tech_score,
                "entry_price": ai_result.get("entry_price", current_price),
                "stop_loss": ai_result.get("stop_loss"),
                "take_profit_1": ai_result.get("take_profit_1"),
                "take_profit_2": ai_result.get("take_profit_2"),
                "take_profit_3": ai_result.get("take_profit_3"),
                "risk_reward_ratio": ai_result.get("risk_reward_ratio"),
                "reasoning": ai_result.get("reasoning", ""),
                "key_levels": ai_result.get("key_levels", {"support": [], "resistance": []}),
                "market_condition": ai_result.get("market_condition", "UNKNOWN"),
                "signals_dict": signals_dict,
                "tech_data": tech_data,
                "volume_24h": ticker.get("volume_24h"),
                "error": None,
            }

        except Exception as e:
            return {
                "symbol": symbol,
                "timeframe": timeframe,
                "current_price": None,
                "change_24h": None,
                "signal": "NEUTRAL",
                "confidence": 0,
                "ai_confidence": 0,
                "tech_score": 0,
                "entry_price": None,
                "stop_loss": None,
                "take_profit_1": None,
                "take_profit_2": None,
                "take_profit_3": None,
                "risk_reward_ratio": None,
                "reasoning": "",
                "key_levels": {"support": [], "resistance": []},
                "market_condition": "UNKNOWN",
                "signals_dict": {},
                "tech_data": {},
                "volume_24h": None,
                "error": str(e),
            }

    def analyze_all(
        self,
        pairs: Optional[list[str]] = None,
        timeframes: Optional[list[str]] = None,
    ) -> list[dict]:
        """
        Seçili tüm çiftler ve zaman dilimleri için analiz yapar.

        Args:
            pairs: Analiz edilecek çiftler; None ise config.TRADING_PAIRS kullanılır.
            timeframes: Analiz edilecek zaman dilimleri; None ise config.TIMEFRAMES kullanılır.

        Returns:
            Her çift/timeframe kombinasyonu için analiz sonuçları listesi
        """
        pairs = pairs or config.TRADING_PAIRS
        timeframes = timeframes or config.TIMEFRAMES
        results = []
        for symbol in pairs:
            for tf in timeframes:
                result = self.analyze_pair(symbol, tf)
                results.append(result)
        return results
