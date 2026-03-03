"""
OpenAI GPT modeli kullanarak kripto para sinyal üretme modülü.
Teknik analiz verilerini yorumlayarak LONG/SHORT sinyalleri üretir.
"""

import json
import openai

import config


def _build_user_prompt(
    symbol: str,
    current_price: float,
    change_24h: float,
    technical_data: dict,
    signals_dict: dict,
    score: float,
    timeframe: str,
) -> str:
    """
    OpenAI API için kullanıcı prompt'u oluşturur.
    """
    signals_text = "\n".join(
        f"  - {name}: {signal}" for name, signal in signals_dict.items()
    )

    prompt = f"""Aşağıdaki kripto para teknik analiz verilerini değerlendirerek JSON formatında bir trading sinyali üret.

### Piyasa Bilgileri
- Sembol: {symbol}
- Güncel Fiyat: ${current_price:,.2f}
- 24 Saatlik Değişim: %{change_24h:+.2f}
- Zaman Dilimi: {timeframe}

### Teknik Göstergeler
- RSI (14): {technical_data.get('rsi', 'N/A')}
- MACD: {technical_data.get('macd', 'N/A')} | Sinyal: {technical_data.get('macd_signal', 'N/A')} | Histogram: {technical_data.get('macd_histogram', 'N/A')}
- Bollinger Bands: Üst={technical_data.get('bb_upper', 'N/A')} | Orta={technical_data.get('bb_middle', 'N/A')} | Alt={technical_data.get('bb_lower', 'N/A')} | %B={technical_data.get('bb_pct', 'N/A')}
- EMA 9: {technical_data.get('ema_9', 'N/A')} | EMA 21: {technical_data.get('ema_21', 'N/A')} | EMA 50: {technical_data.get('ema_50', 'N/A')} | EMA 200: {technical_data.get('ema_200', 'N/A')}
- SMA 20: {technical_data.get('sma_20', 'N/A')} | SMA 50: {technical_data.get('sma_50', 'N/A')} | SMA 200: {technical_data.get('sma_200', 'N/A')}
- ATR: {technical_data.get('atr', 'N/A')}
- Stochastic RSI K: {technical_data.get('stoch_rsi_k', 'N/A')} | D: {technical_data.get('stoch_rsi_d', 'N/A')}
- ADX: {technical_data.get('adx', 'N/A')} | +DI: {technical_data.get('adx_pos', 'N/A')} | -DI: {technical_data.get('adx_neg', 'N/A')}
- OBV: {technical_data.get('obv', 'N/A')}
- VWAP: {technical_data.get('vwap', 'N/A')}
- Ichimoku A: {technical_data.get('ichimoku_a', 'N/A')} | B: {technical_data.get('ichimoku_b', 'N/A')} | Dönüşüm: {technical_data.get('ichimoku_conv', 'N/A')} | Baz: {technical_data.get('ichimoku_base', 'N/A')}
- Hacim: {technical_data.get('volume', 'N/A')}

### Bireysel Gösterge Sinyalleri
{signals_text}

### Teknik Genel Skor
{score} (−100 ile +100 arası; pozitif = LONG baskısı, negatif = SHORT baskısı)

### Beklenen JSON Çıktısı
Lütfen aşağıdaki formatta JSON döndür:
{{
  "signal": "LONG veya SHORT",
  "confidence": 0-100 arası güven yüzdesi,
  "entry_price": giriş fiyatı,
  "stop_loss": stop loss fiyatı,
  "take_profit_1": birinci kar hedefi,
  "take_profit_2": ikinci kar hedefi,
  "take_profit_3": üçüncü kar hedefi,
  "risk_reward_ratio": risk/ödül oranı,
  "reasoning": "Türkçe kısa açıklama",
  "key_levels": {{"support": [destek seviyeleri], "resistance": [direnç seviyeleri]}},
  "timeframe": "{timeframe}",
  "market_condition": "TRENDING, RANGING veya VOLATILE"
}}
"""
    return prompt


def _fallback_signal(score: float, current_price: float, timeframe: str) -> dict:
    """
    API hatası durumunda teknik skora dayalı basit sinyal üretir.
    """
    if score > 20:
        signal = "LONG"
        confidence = min(int(abs(score) * 0.7), 85)
    elif score < -20:
        signal = "SHORT"
        confidence = min(int(abs(score) * 0.7), 85)
    else:
        signal = "NEUTRAL"
        confidence = 40

    stop_loss_pct = config.DEFAULT_STOP_LOSS_PCT / 100
    take_profit_pct = config.DEFAULT_TAKE_PROFIT_PCT / 100

    if signal == "LONG":
        stop_loss = round(current_price * (1 - stop_loss_pct), 2)
        tp1 = round(current_price * (1 + stop_loss_pct), 2)
        tp2 = round(current_price * (1 + take_profit_pct), 2)
        tp3 = round(current_price * (1 + take_profit_pct * 1.5), 2)
    elif signal == "SHORT":
        stop_loss = round(current_price * (1 + stop_loss_pct), 2)
        tp1 = round(current_price * (1 - stop_loss_pct), 2)
        tp2 = round(current_price * (1 - take_profit_pct), 2)
        tp3 = round(current_price * (1 - take_profit_pct * 1.5), 2)
    else:
        stop_loss = round(current_price * (1 - stop_loss_pct), 2)
        tp1 = round(current_price * (1 + stop_loss_pct), 2)
        tp2 = round(current_price * (1 + take_profit_pct), 2)
        tp3 = round(current_price * (1 + take_profit_pct * 1.5), 2)

    return {
        "signal": signal,
        "confidence": confidence,
        "entry_price": current_price,
        "stop_loss": stop_loss,
        "take_profit_1": tp1,
        "take_profit_2": tp2,
        "take_profit_3": tp3,
        "risk_reward_ratio": round(take_profit_pct / stop_loss_pct, 1),
        "reasoning": "Teknik gösterge skoruna dayalı otomatik sinyal (AI kullanılamadı).",
        "key_levels": {"support": [], "resistance": []},
        "timeframe": timeframe,
        "market_condition": "UNKNOWN",
    }


def generate_ai_signal(
    symbol: str,
    current_price: float,
    change_24h: float,
    technical_data: dict,
    signals_dict: dict,
    score: float,
    timeframe: str,
) -> dict:
    """
    OpenAI GPT modeli kullanarak trading sinyali üretir.

    Args:
        symbol: İşlem çifti (örn. 'BTCUSDT')
        current_price: Güncel fiyat
        change_24h: 24 saatlik değişim yüzdesi
        technical_data: Teknik gösterge değerleri
        signals_dict: Bireysel gösterge sinyalleri
        score: Teknik genel skor (-100 ile +100)
        timeframe: Zaman dilimi

    Returns:
        Sinyal bilgilerini içeren dict
    """
    if not config.OPENAI_API_KEY:
        return _fallback_signal(score, current_price, timeframe)

    try:
        client = openai.OpenAI(api_key=config.OPENAI_API_KEY)
        user_prompt = _build_user_prompt(
            symbol=symbol,
            current_price=current_price,
            change_24h=change_24h,
            technical_data=technical_data,
            signals_dict=signals_dict,
            score=score,
            timeframe=timeframe,
        )

        response = client.chat.completions.create(
            model=config.OPENAI_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Sen dünyaca ünlü bir kripto para analisti ve tradersin. "
                        "Teknik analiz verilerini değerlendirip LONG veya SHORT sinyal üretiyorsun. "
                        "Yanıtını her zaman geçerli JSON formatında ver."
                    ),
                },
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.3,
        )

        content = response.choices[0].message.content
        result = json.loads(content)

        # Zorunlu alanların varlığını kontrol et ve eksik alanları doldur
        required_keys = [
            "signal",
            "confidence",
            "entry_price",
            "stop_loss",
            "take_profit_1",
            "take_profit_2",
            "take_profit_3",
            "risk_reward_ratio",
            "reasoning",
            "key_levels",
            "timeframe",
            "market_condition",
        ]
        fallback = _fallback_signal(score, current_price, timeframe)
        for key in required_keys:
            if key not in result:
                result[key] = fallback[key]

        # Sinyali büyük harfe çevir ve doğrula
        result["signal"] = str(result.get("signal", "NEUTRAL")).upper()
        if result["signal"] not in ("LONG", "SHORT", "NEUTRAL"):
            result["signal"] = fallback["signal"]

        return result

    except (openai.OpenAIError, json.JSONDecodeError, KeyError, ValueError) as e:
        print(f"[UYARI] AI sinyal üretilemedi {symbol} {timeframe} için ({e}), teknik skor kullanılıyor.")
        return _fallback_signal(score, current_price, timeframe)
