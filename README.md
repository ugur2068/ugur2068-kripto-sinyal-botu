# 🤖 AI Kripto Trading Sinyal Botu

Binance API ve OpenAI GPT destekli, yüksek doğrulukta BTC/USDT ve ETH/USDT trading sinyalleri üreten Python botu.

---

## ✨ Özellikler

- 📈 **12 Teknik Gösterge**: RSI, MACD, Bollinger Bands, EMA, SMA, ATR, Stochastic RSI, ADX, OBV, VWAP, Ichimoku Cloud, Fibonacci Retracement
- 🤖 **AI Destekli Sinyal**: OpenAI GPT-4o ile teknik verilerin yorumlanması
- 💹 **Çoklu Zaman Dilimi**: 15m, 1h, 4h, 1d desteği
- 🎯 **Ağırlıklı Güven Skoru**: Teknik analiz, AI, hacim ve multi-timeframe uyumu
- 📦 **Renkli CLI Çıktısı**: Kutulu ve emoji'li sinyal gösterimi
- 💾 **Sinyal Geçmişi**: JSON formatında otomatik kayıt
- ⏰ **Otomatik Analiz**: `schedule` ile periyodik çalışma

---

## 🛠️ Kurulum

### 1. Gereksinimleri Yükle

```bash
pip install -r requirements.txt
```

### 2. `.env` Dosyasını Oluştur

```bash
cp .env.example .env
```

`.env` dosyasını düzenleyerek kendi API anahtarlarınızı girin:

```
OPENAI_API_KEY=sk-...
BINANCE_API_KEY=...
BINANCE_API_SECRET=...
OPENAI_MODEL=gpt-4o
```

---

## 🔑 API Anahtarları Alma

### OpenAI API Anahtarı
1. [platform.openai.com](https://platform.openai.com) adresine gidin
2. Hesap oluşturun veya giriş yapın
3. **API Keys** bölümünden yeni anahtar oluşturun
4. Anahtarı `.env` dosyasına `OPENAI_API_KEY` olarak ekleyin

### Binance API Anahtarı
1. [binance.com](https://www.binance.com) adresine gidin
2. Hesabınıza giriş yapın
3. **API Management** bölümünden yeni API anahtarı oluşturun
4. **Okuma izinleri** yeterlidir (işlem yapılmaz)
5. Anahtar ve gizli anahtarı `.env` dosyasına ekleyin

> **Not:** Binance API anahtarı olmadan da çalışır; public endpoint'ler kullanılır.

---

## 🚀 Kullanım

### Tek Seferlik Analiz

```bash
# Tüm çiftler için 1 saatlik analiz (varsayılan)
python main.py --once

# Sadece BTC/USDT için 4 saatlik analiz
python main.py --pair BTCUSDT --timeframe 4h --once

# ETH/USDT için tüm zaman dilimleri
python main.py --pair ETHUSDT --timeframe all --once
```

### Sürekli / Otomatik Analiz

```bash
# Her 60 dakikada bir tüm çiftler için analiz (varsayılan)
python main.py

# Her 30 dakikada bir BTC/USDT 1h analizi
python main.py --pair BTCUSDT --timeframe 1h --interval 30

# Tüm çiftler, tüm zaman dilimleri, 4 saatte bir
python main.py --pair all --timeframe all --interval 240
```

### CLI Parametreleri

| Parametre | Açıklama | Varsayılan |
|-----------|----------|-----------|
| `--pair` | İşlem çifti: `BTCUSDT`, `ETHUSDT` veya `all` | `all` |
| `--timeframe` | Zaman dilimi: `15m`, `1h`, `4h`, `1d` veya `all` | `1h` |
| `--interval` | Otomatik analiz aralığı (dakika) | `60` |
| `--once` | Tek seferlik analiz yapıp çık | - |

---

## 📊 Desteklenen Teknik Göstergeler

| Gösterge | Açıklama |
|----------|----------|
| RSI (14) | Aşırı alım/satım tespiti |
| MACD (12/26/9) | Momentum ve trend yönü |
| Bollinger Bands (20, 2σ) | Fiyat bandı ve volatilite |
| EMA (9, 21, 50, 200) | Üstel hareketli ortalamalar |
| SMA (20, 50, 200) | Basit hareketli ortalamalar |
| ATR (14) | Ortalama gerçek aralık (volatilite) |
| Stochastic RSI | Aşırı alım/satım (momentuma dayalı) |
| ADX (14) | Trend gücü göstergesi |
| OBV | Hacim akışı göstergesi |
| VWAP | Hacim ağırlıklı ortalama fiyat |
| Ichimoku Cloud | Çoklu trend/destek/direnç göstergesi |
| Fibonacci Retracement | Destek/direnç seviyeleri |

---

## ⚙️ Konfigürasyon

`config.py` dosyasında aşağıdaki ayarlar yapılabilir:

| Ayar | Varsayılan | Açıklama |
|------|-----------|----------|
| `TRADING_PAIRS` | `["BTCUSDT", "ETHUSDT"]` | Analiz edilecek çiftler |
| `TIMEFRAMES` | `["15m", "1h", "4h", "1d"]` | Zaman dilimleri |
| `RSI_OVERSOLD` | `30` | RSI aşırı satım eşiği |
| `RSI_OVERBOUGHT` | `70` | RSI aşırı alım eşiği |
| `MIN_CONFIDENCE_THRESHOLD` | `65` | NEUTRAL filtreleme eşiği |
| `DEFAULT_STOP_LOSS_PCT` | `2.0` | Varsayılan stop loss (%) |
| `DEFAULT_TAKE_PROFIT_PCT` | `4.0` | Varsayılan kar hedefi (%) |
| `KLINE_LIMIT` | `500` | Çekilecek mum sayısı |

---

## 📈 Örnek Çıktı

```
╔════════════════════════════════════════════════════╗
║        🤖 AI Kripto Trading Sinyal Botu v1.0      ║
╠════════════════════════════════════════════════════╣
║  Çift: BTC/USDT                                   ║
║  Zaman Dilimi: 1h                                 ║
║  Fiyat: $67,432.50 (+2.34%)                       ║
║  Sinyal: 🟢 LONG                                  ║
║  Güven: ████████░░ 82%                            ║
║  Piyasa: TRENDING                                 ║
╠════════════════════════════════════════════════════╣
║  Giriş: $67,400.00                                ║
║  Stop Loss: $66,052.00                            ║
║  TP1: $68,748.00                                  ║
║  TP2: $70,096.00                                  ║
║  TP3: $71,444.00                                  ║
║  Risk/Ödül: 1:2.0                                 ║
╚════════════════════════════════════════════════════╝
```

---

## ⚠️ Risk Uyarısı ve Yasal Sorumluluk Reddi

> **Bu bot yalnızca eğitim amaçlıdır. Yatırım tavsiyesi niteliği taşımaz.**
>
> Kripto para yatırımları yüksek risk içerir. Sermayenizin tamamını kaybedebilirsiniz.
> Bu yazılımı kullanarak elde edilen sonuçlardan yalnızca siz sorumlusunuz.
> Geliştirici, oluşabilecek finansal kayıplardan sorumlu tutulamaz.

---

## 📝 Lisans

MIT License — Eğitim ve kişisel kullanım için serbesttir.
