"""
Teknik analiz göstergeleri hesaplama modülü.
ta kütüphanesi kullanarak RSI, MACD, Bollinger Bands ve diğer göstergeleri hesaplar.
"""

import numpy as np
import pandas as pd
import ta
import ta.momentum
import ta.trend
import ta.volatility
import ta.volume

import config


def add_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    DataFrame'e tüm teknik göstergeleri ekler.

    Args:
        df: OHLCV verilerini içeren DataFrame

    Returns:
        Göstergeler eklenmiş DataFrame
    """
    df = df.copy()

    close = df["close"]
    high = df["high"]
    low = df["low"]
    volume = df["volume"]

    # RSI
    rsi = ta.momentum.RSIIndicator(close=close, window=14)
    df["rsi"] = rsi.rsi()

    # MACD
    macd_ind = ta.trend.MACD(
        close=close,
        window_fast=config.MACD_FAST,
        window_slow=config.MACD_SLOW,
        window_sign=config.MACD_SIGNAL,
    )
    df["macd"] = macd_ind.macd()
    df["macd_signal"] = macd_ind.macd_signal()
    df["macd_histogram"] = macd_ind.macd_diff()

    # Bollinger Bands
    bb = ta.volatility.BollingerBands(
        close=close,
        window=config.BB_PERIOD,
        window_dev=config.BB_STD_DEV,
    )
    df["bb_upper"] = bb.bollinger_hband()
    df["bb_middle"] = bb.bollinger_mavg()
    df["bb_lower"] = bb.bollinger_lband()
    df["bb_width"] = bb.bollinger_wband()
    df["bb_pct"] = bb.bollinger_pband()

    # EMA'lar
    for period in config.EMA_PERIODS:
        ema = ta.trend.EMAIndicator(close=close, window=period)
        df[f"ema_{period}"] = ema.ema_indicator()

    # SMA'lar
    for period in config.SMA_PERIODS:
        sma = ta.trend.SMAIndicator(close=close, window=period)
        df[f"sma_{period}"] = sma.sma_indicator()

    # ATR
    atr = ta.volatility.AverageTrueRange(high=high, low=low, close=close, window=14)
    df["atr"] = atr.average_true_range()

    # Stochastic RSI
    stoch_rsi = ta.momentum.StochRSIIndicator(close=close, window=14, smooth1=3, smooth2=3)
    df["stoch_rsi_k"] = stoch_rsi.stochrsi_k()
    df["stoch_rsi_d"] = stoch_rsi.stochrsi_d()

    # ADX
    adx_ind = ta.trend.ADXIndicator(high=high, low=low, close=close, window=14)
    df["adx"] = adx_ind.adx()
    df["adx_pos"] = adx_ind.adx_pos()
    df["adx_neg"] = adx_ind.adx_neg()

    # OBV
    obv = ta.volume.OnBalanceVolumeIndicator(close=close, volume=volume)
    df["obv"] = obv.on_balance_volume()

    # VWAP (manuel hesaplama)
    df["vwap"] = (
        (df["close"] * df["volume"]).cumsum() / df["volume"].cumsum()
    )

    # Ichimoku Cloud
    ichimoku = ta.trend.IchimokuIndicator(
        high=high,
        low=low,
        window1=9,
        window2=26,
        window3=52,
    )
    df["ichimoku_a"] = ichimoku.ichimoku_a()
    df["ichimoku_b"] = ichimoku.ichimoku_b()
    df["ichimoku_base"] = ichimoku.ichimoku_base_line()
    df["ichimoku_conv"] = ichimoku.ichimoku_conversion_line()

    # Fibonacci Retracement seviyeleri (son 50 mum üzerinden)
    window = min(50, len(df))
    recent_high = df["high"].iloc[-window:].max()
    recent_low = df["low"].iloc[-window:].min()
    diff = recent_high - recent_low
    df["fib_0"] = recent_low
    df["fib_236"] = recent_low + 0.236 * diff
    df["fib_382"] = recent_low + 0.382 * diff
    df["fib_500"] = recent_low + 0.500 * diff
    df["fib_618"] = recent_low + 0.618 * diff
    df["fib_786"] = recent_low + 0.786 * diff
    df["fib_100"] = recent_high

    return df


def get_rsi_signal(df: pd.DataFrame) -> str:
    """
    RSI göstergesine göre sinyal üretir.

    Returns:
        'LONG', 'SHORT' veya 'NEUTRAL'
    """
    rsi = df["rsi"].iloc[-1]
    if pd.isna(rsi):
        return "NEUTRAL"
    if rsi <= config.RSI_OVERSOLD:
        return "LONG"
    if rsi >= config.RSI_OVERBOUGHT:
        return "SHORT"
    return "NEUTRAL"


def get_macd_signal(df: pd.DataFrame) -> str:
    """
    MACD göstergesine göre sinyal üretir.

    Returns:
        'LONG', 'SHORT' veya 'NEUTRAL'
    """
    if len(df) < 2:
        return "NEUTRAL"
    macd_now = df["macd"].iloc[-1]
    signal_now = df["macd_signal"].iloc[-1]
    macd_prev = df["macd"].iloc[-2]
    signal_prev = df["macd_signal"].iloc[-2]

    if pd.isna(macd_now) or pd.isna(signal_now):
        return "NEUTRAL"

    # MACD, sinyal çizgisini yukarı kestiyse LONG
    if macd_prev <= signal_prev and macd_now > signal_now:
        return "LONG"
    # MACD, sinyal çizgisini aşağı kestiyse SHORT
    if macd_prev >= signal_prev and macd_now < signal_now:
        return "SHORT"
    # Trendin devamı
    if macd_now > signal_now:
        return "LONG"
    if macd_now < signal_now:
        return "SHORT"
    return "NEUTRAL"


def get_bollinger_signal(df: pd.DataFrame) -> str:
    """
    Bollinger Bands göstergesine göre sinyal üretir.

    Returns:
        'LONG', 'SHORT' veya 'NEUTRAL'
    """
    close = df["close"].iloc[-1]
    bb_upper = df["bb_upper"].iloc[-1]
    bb_lower = df["bb_lower"].iloc[-1]
    bb_pct = df["bb_pct"].iloc[-1]

    if pd.isna(bb_upper) or pd.isna(bb_lower):
        return "NEUTRAL"

    if close <= bb_lower or bb_pct < 0.05:
        return "LONG"
    if close >= bb_upper or bb_pct > 0.95:
        return "SHORT"
    return "NEUTRAL"


def get_ema_signal(df: pd.DataFrame) -> str:
    """
    EMA'lara göre sinyal üretir (EMA 9/21 ve fiyat/EMA50 ilişkisi).

    Returns:
        'LONG', 'SHORT' veya 'NEUTRAL'
    """
    close = df["close"].iloc[-1]
    ema_9 = df["ema_9"].iloc[-1]
    ema_21 = df["ema_21"].iloc[-1]
    ema_50 = df["ema_50"].iloc[-1]

    if pd.isna(ema_9) or pd.isna(ema_21) or pd.isna(ema_50):
        return "NEUTRAL"

    long_signals = 0
    short_signals = 0

    if ema_9 > ema_21:
        long_signals += 1
    else:
        short_signals += 1

    if close > ema_50:
        long_signals += 1
    else:
        short_signals += 1

    if long_signals > short_signals:
        return "LONG"
    if short_signals > long_signals:
        return "SHORT"
    return "NEUTRAL"


def get_stoch_rsi_signal(df: pd.DataFrame) -> str:
    """
    Stochastic RSI'ya göre sinyal üretir.

    Returns:
        'LONG', 'SHORT' veya 'NEUTRAL'
    """
    k = df["stoch_rsi_k"].iloc[-1]
    d = df["stoch_rsi_d"].iloc[-1]

    if pd.isna(k) or pd.isna(d):
        return "NEUTRAL"

    if k < 0.2 and d < 0.2:
        return "LONG"
    if k > 0.8 and d > 0.8:
        return "SHORT"
    return "NEUTRAL"


def get_adx_signal(df: pd.DataFrame) -> str:
    """
    ADX göstergesine göre sinyal üretir.
    Güçlü trend varsa (+DI ve -DI farkına bakarak) sinyal üretir.

    Returns:
        'LONG', 'SHORT' veya 'NEUTRAL'
    """
    adx = df["adx"].iloc[-1]
    adx_pos = df["adx_pos"].iloc[-1]
    adx_neg = df["adx_neg"].iloc[-1]

    if pd.isna(adx) or pd.isna(adx_pos) or pd.isna(adx_neg):
        return "NEUTRAL"

    # ADX > 25 güçlü trend sinyali
    if adx > 25:
        if adx_pos > adx_neg:
            return "LONG"
        if adx_neg > adx_pos:
            return "SHORT"
    return "NEUTRAL"


def get_obv_signal(df: pd.DataFrame) -> str:
    """
    OBV göstergesine göre sinyal üretir (OBV trendine bakarak).

    Returns:
        'LONG', 'SHORT' veya 'NEUTRAL'
    """
    if len(df) < 5:
        return "NEUTRAL"

    obv_recent = df["obv"].iloc[-5:]
    if obv_recent.isna().all():
        return "NEUTRAL"

    # OBV trendini hesapla
    obv_change = obv_recent.iloc[-1] - obv_recent.iloc[0]
    if obv_change > 0:
        return "LONG"
    if obv_change < 0:
        return "SHORT"
    return "NEUTRAL"


def get_ichimoku_signal(df: pd.DataFrame) -> str:
    """
    Ichimoku Cloud göstergesine göre sinyal üretir.

    Returns:
        'LONG', 'SHORT' veya 'NEUTRAL'
    """
    close = df["close"].iloc[-1]
    ichimoku_a = df["ichimoku_a"].iloc[-1]
    ichimoku_b = df["ichimoku_b"].iloc[-1]
    conv = df["ichimoku_conv"].iloc[-1]
    base = df["ichimoku_base"].iloc[-1]

    if pd.isna(ichimoku_a) or pd.isna(ichimoku_b):
        return "NEUTRAL"

    cloud_top = max(ichimoku_a, ichimoku_b)
    cloud_bottom = min(ichimoku_a, ichimoku_b)

    long_signals = 0
    short_signals = 0

    if close > cloud_top:
        long_signals += 1
    elif close < cloud_bottom:
        short_signals += 1

    if not pd.isna(conv) and not pd.isna(base):
        if conv > base:
            long_signals += 1
        else:
            short_signals += 1

    if long_signals > short_signals:
        return "LONG"
    if short_signals > long_signals:
        return "SHORT"
    return "NEUTRAL"


def get_all_signals(df: pd.DataFrame) -> dict:
    """
    Tüm bireysel teknik gösterge sinyallerini döndürür.

    Args:
        df: Göstergeler eklenmiş DataFrame

    Returns:
        Gösterge adı -> sinyal ('LONG'/'SHORT'/'NEUTRAL') eşlemesi
    """
    return {
        "RSI": get_rsi_signal(df),
        "MACD": get_macd_signal(df),
        "Bollinger Bands": get_bollinger_signal(df),
        "EMA": get_ema_signal(df),
        "Stochastic RSI": get_stoch_rsi_signal(df),
        "ADX": get_adx_signal(df),
        "OBV": get_obv_signal(df),
        "Ichimoku": get_ichimoku_signal(df),
    }


def calculate_technical_score(df: pd.DataFrame) -> float:
    """
    Tüm teknik göstergelere dayalı genel skoru hesaplar.
    Her LONG sinyali +1, her SHORT sinyali -1, NEUTRAL 0 puan verir.
    Skor -100 ile +100 arasında normalleştirilir.

    Args:
        df: Göstergeler eklenmiş DataFrame

    Returns:
        -100 ile +100 arasında teknik skor
    """
    signals = get_all_signals(df)
    total = len(signals)
    if total == 0:
        return 0.0

    score = sum(
        1 if s == "LONG" else (-1 if s == "SHORT" else 0)
        for s in signals.values()
    )
    return round((score / total) * 100, 2)


def get_latest_indicator_values(df: pd.DataFrame) -> dict:
    """
    Son mum için tüm gösterge değerlerini döndürür.

    Args:
        df: Göstergeler eklenmiş DataFrame

    Returns:
        Gösterge değerlerini içeren dict
    """
    last = df.iloc[-1]

    def safe_float(val) -> float | None:
        return round(float(val), 4) if not pd.isna(val) else None

    return {
        "rsi": safe_float(last.get("rsi")),
        "macd": safe_float(last.get("macd")),
        "macd_signal": safe_float(last.get("macd_signal")),
        "macd_histogram": safe_float(last.get("macd_histogram")),
        "bb_upper": safe_float(last.get("bb_upper")),
        "bb_middle": safe_float(last.get("bb_middle")),
        "bb_lower": safe_float(last.get("bb_lower")),
        "bb_pct": safe_float(last.get("bb_pct")),
        "ema_9": safe_float(last.get("ema_9")),
        "ema_21": safe_float(last.get("ema_21")),
        "ema_50": safe_float(last.get("ema_50")),
        "ema_200": safe_float(last.get("ema_200")),
        "sma_20": safe_float(last.get("sma_20")),
        "sma_50": safe_float(last.get("sma_50")),
        "sma_200": safe_float(last.get("sma_200")),
        "atr": safe_float(last.get("atr")),
        "stoch_rsi_k": safe_float(last.get("stoch_rsi_k")),
        "stoch_rsi_d": safe_float(last.get("stoch_rsi_d")),
        "adx": safe_float(last.get("adx")),
        "adx_pos": safe_float(last.get("adx_pos")),
        "adx_neg": safe_float(last.get("adx_neg")),
        "obv": safe_float(last.get("obv")),
        "vwap": safe_float(last.get("vwap")),
        "ichimoku_a": safe_float(last.get("ichimoku_a")),
        "ichimoku_b": safe_float(last.get("ichimoku_b")),
        "ichimoku_conv": safe_float(last.get("ichimoku_conv")),
        "ichimoku_base": safe_float(last.get("ichimoku_base")),
        "volume": safe_float(last.get("volume")),
    }
