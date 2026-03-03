"""
Konfigürasyon ayarları.
.env dosyasından API anahtarlarını ve diğer ayarları yükler.
"""

import os
from dotenv import load_dotenv

# .env dosyasını yükle
load_dotenv()

# API Anahtarları
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
BINANCE_API_KEY: str = os.getenv("BINANCE_API_KEY", "")
BINANCE_API_SECRET: str = os.getenv("BINANCE_API_SECRET", "")

# OpenAI Model
OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o")

# Trading çiftleri
TRADING_PAIRS: list[str] = ["BTCUSDT", "ETHUSDT"]

# Desteklenen zaman dilimleri
TIMEFRAMES: list[str] = ["15m", "1h", "4h", "1d"]

# RSI eşik değerleri
RSI_OVERSOLD: int = 30
RSI_OVERBOUGHT: int = 70

# MACD ayarları
MACD_FAST: int = 12
MACD_SLOW: int = 26
MACD_SIGNAL: int = 9

# Bollinger Bands ayarları
BB_PERIOD: int = 20
BB_STD_DEV: int = 2

# EMA periyotları
EMA_PERIODS: list[int] = [9, 21, 50, 200]

# SMA periyotları
SMA_PERIODS: list[int] = [20, 50, 200]

# Risk yönetimi
DEFAULT_STOP_LOSS_PCT: float = 2.0
DEFAULT_TAKE_PROFIT_PCT: float = 4.0

# Minimum güven eşiği (bu eşiğin altındaki sinyaller NEUTRAL olarak işaretlenir)
MIN_CONFIDENCE_THRESHOLD: int = 65

# Kline (mum) limiti
KLINE_LIMIT: int = 500

# Binance API base URL
BINANCE_BASE_URL: str = "https://api.binance.com"

# Rate limiting (saniye cinsinden bekleme süresi)
RATE_LIMIT_SLEEP: float = 0.1

# Maksimum yeniden deneme sayısı
MAX_RETRIES: int = 3
