"""
Binance API veri çekme modülü.
Public REST API endpoint'lerinden piyasa verilerini çeker.
"""

import time
import requests
import pandas as pd
from typing import Optional
import config


class BinanceClient:
    """Binance Public API ile iletişim kuran istemci sınıfı."""

    def __init__(self) -> None:
        """İstemciyi başlatır."""
        self.base_url = config.BINANCE_BASE_URL
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
        })

    def _request(self, endpoint: str, params: Optional[dict] = None) -> dict | list:
        """
        Binance API'ye GET isteği gönderir. Hata durumunda yeniden dener.

        Args:
            endpoint: API endpoint yolu (örn. '/api/v3/klines')
            params: Sorgu parametreleri

        Returns:
            API yanıtı (dict veya list)

        Raises:
            Exception: Maksimum deneme sayısına ulaşıldığında
        """
        url = f"{self.base_url}{endpoint}"
        last_error: Optional[Exception] = None

        for attempt in range(1, config.MAX_RETRIES + 1):
            try:
                response = self.session.get(url, params=params, timeout=10)
                response.raise_for_status()
                time.sleep(config.RATE_LIMIT_SLEEP)
                return response.json()
            except requests.exceptions.RequestException as e:
                last_error = e
                if attempt < config.MAX_RETRIES:
                    wait_time = attempt * 1.0
                    time.sleep(wait_time)

        raise Exception(
            f"Binance API isteği {config.MAX_RETRIES} denemede başarısız oldu: {last_error}"
        )

    def get_klines(
        self,
        symbol: str,
        interval: str,
        limit: int = config.KLINE_LIMIT,
    ) -> pd.DataFrame:
        """
        Belirtilen sembol ve zaman dilimi için mum (kline) verilerini çeker.

        Args:
            symbol: İşlem çifti (örn. 'BTCUSDT')
            interval: Zaman dilimi (örn. '1h', '4h', '1d')
            limit: Döndürülecek mum sayısı

        Returns:
            OHLCV verilerini içeren pandas DataFrame
        """
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit,
        }
        data = self._request("/api/v3/klines", params=params)

        df = pd.DataFrame(
            data,
            columns=[
                "open_time",
                "open",
                "high",
                "low",
                "close",
                "volume",
                "close_time",
                "quote_volume",
                "trades",
                "taker_buy_base",
                "taker_buy_quote",
                "ignore",
            ],
        )

        # Veri tiplerini dönüştür
        numeric_cols = ["open", "high", "low", "close", "volume", "quote_volume"]
        for col in numeric_cols:
            df[col] = pd.to_numeric(df[col], errors="coerce")

        df["open_time"] = pd.to_datetime(df["open_time"], unit="ms")
        df["close_time"] = pd.to_datetime(df["close_time"], unit="ms")
        df = df.set_index("open_time")

        return df

    def get_ticker_price(self, symbol: str) -> float:
        """
        Belirtilen sembol için güncel fiyatı çeker.

        Args:
            symbol: İşlem çifti (örn. 'BTCUSDT')

        Returns:
            Güncel fiyat (float)
        """
        data = self._request("/api/v3/ticker/price", params={"symbol": symbol})
        return float(data["price"])

    def get_24h_ticker(self, symbol: str) -> dict:
        """
        Belirtilen sembol için 24 saatlik değişim istatistiklerini çeker.

        Args:
            symbol: İşlem çifti (örn. 'BTCUSDT')

        Returns:
            24 saatlik istatistikleri içeren dict
        """
        data = self._request("/api/v3/ticker/24hr", params={"symbol": symbol})
        return {
            "symbol": data["symbol"],
            "price": float(data["lastPrice"]),
            "change_pct": float(data["priceChangePercent"]),
            "high_24h": float(data["highPrice"]),
            "low_24h": float(data["lowPrice"]),
            "volume_24h": float(data["volume"]),
            "quote_volume_24h": float(data["quoteVolume"]),
        }

    def get_order_book(self, symbol: str, limit: int = 20) -> dict:
        """
        Belirtilen sembol için emir defteri (order book) derinliğini çeker.

        Args:
            symbol: İşlem çifti (örn. 'BTCUSDT')
            limit: Her taraftan döndürülecek emir sayısı

        Returns:
            Alış ve satış emirlerini içeren dict
        """
        data = self._request("/api/v3/depth", params={"symbol": symbol, "limit": limit})
        bids = [[float(p), float(q)] for p, q in data["bids"]]
        asks = [[float(p), float(q)] for p, q in data["asks"]]
        best_bid = bids[0][0] if bids else 0.0
        best_ask = asks[0][0] if asks else 0.0
        total_bid_volume = sum(q for _, q in bids)
        total_ask_volume = sum(q for _, q in asks)
        return {
            "bids": bids,
            "asks": asks,
            "best_bid": best_bid,
            "best_ask": best_ask,
            "spread": best_ask - best_bid,
            "total_bid_volume": total_bid_volume,
            "total_ask_volume": total_ask_volume,
            "bid_ask_ratio": (
                total_bid_volume / total_ask_volume if total_ask_volume > 0 else 1.0
            ),
        }
