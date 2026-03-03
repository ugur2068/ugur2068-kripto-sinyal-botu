"""
Yardımcı fonksiyonlar: renkli çıktı, sinyal görselleştirme ve geçmiş kaydetme.
"""

import json
import os
from datetime import datetime

from colorama import Fore, Style, init
from tabulate import tabulate

# colorama'yı başlat
init(autoreset=True)

# Renk sabitleri
GREEN = Fore.GREEN
RED = Fore.RED
YELLOW = Fore.YELLOW
CYAN = Fore.CYAN
WHITE = Fore.WHITE
MAGENTA = Fore.MAGENTA
RESET = Style.RESET_ALL
BRIGHT = Style.BRIGHT

# Sinyal geçmişi klasörü
HISTORY_DIR = "signal_history"


def get_signal_emoji(signal: str) -> str:
    """
    Sinyal için uygun emoji döndürür.

    Args:
        signal: 'LONG', 'SHORT' veya 'NEUTRAL'

    Returns:
        Emoji string
    """
    if signal == "LONG":
        return "🟢 LONG"
    if signal == "SHORT":
        return "🔴 SHORT"
    return "⚪ NEUTRAL"


def get_confidence_bar(confidence: int, bar_length: int = 10) -> str:
    """
    Güven skorunu görsel bir bar olarak döndürür.

    Args:
        confidence: 0-100 arası güven skoru
        bar_length: Bar uzunluğu (karakter)

    Returns:
        Örnek: '████████░░ 82%'
    """
    filled = round((confidence / 100) * bar_length)
    empty = bar_length - filled
    bar = "█" * filled + "░" * empty
    return f"{bar} {confidence}%"


def format_price(price: float, symbol: str) -> str:
    """
    Fiyatı sembolüne göre formatlar.

    Args:
        price: Fiyat değeri
        symbol: İşlem çifti (örn. 'BTCUSDT', 'ETHUSDT')

    Returns:
        Formatlı fiyat string (örn. '$67,432.50')
    """
    if price is None:
        return "N/A"
    if "BTC" in symbol:
        return f"${price:,.2f}"
    if "ETH" in symbol:
        return f"${price:,.2f}"
    return f"${price:,.4f}"


def print_banner() -> None:
    """Renkli ASCII art başlık yazdırır."""
    banner = f"""
{CYAN}{BRIGHT}
╔══════════════════════════════════════════════════════════╗
║   🤖  AI Kripto Trading Sinyal Botu  v1.0               ║
║   Binance + OpenAI GPT Destekli Teknik Analiz           ║
╚══════════════════════════════════════════════════════════╝
{RESET}"""
    print(banner)


def print_signal_box(result: dict) -> None:
    """
    Sinyal sonucunu kutulu ve renkli formatta konsola yazdırır.

    Args:
        result: signal_engine.analyze_pair() çıktısı
    """
    symbol = result.get("symbol", "N/A")
    price = result.get("current_price")
    change_24h = result.get("change_24h", 0.0) or 0.0
    signal = result.get("signal", "NEUTRAL")
    confidence = result.get("confidence", 0)
    entry = result.get("entry_price")
    stop_loss = result.get("stop_loss")
    tp1 = result.get("take_profit_1")
    tp2 = result.get("take_profit_2")
    tp3 = result.get("take_profit_3")
    rr = result.get("risk_reward_ratio")
    timeframe = result.get("timeframe", "N/A")
    market_cond = result.get("market_condition", "N/A")
    error = result.get("error")

    # Hata durumu
    if error:
        print(f"{RED}[HATA] {symbol} ({timeframe}): {error}{RESET}")
        return

    # Renk seçimi
    if signal == "LONG":
        signal_color = GREEN
    elif signal == "SHORT":
        signal_color = RED
    else:
        signal_color = YELLOW

    change_color = GREEN if change_24h >= 0 else RED
    change_str = f"{change_24h:+.2f}%"

    price_str = format_price(price, symbol) if price else "N/A"
    entry_str = format_price(entry, symbol) if entry else "N/A"
    sl_str = format_price(stop_loss, symbol) if stop_loss else "N/A"
    tp1_str = format_price(tp1, symbol) if tp1 else "N/A"
    tp2_str = format_price(tp2, symbol) if tp2 else "N/A"
    tp3_str = format_price(tp3, symbol) if tp3 else "N/A"
    rr_str = f"1:{rr}" if rr else "N/A"
    conf_bar = get_confidence_bar(confidence)

    width = 52
    line = "║" + " " * width + "║"
    sep = "╠" + "═" * width + "╣"

    def row(label: str, value: str, color: str = WHITE) -> str:
        content = f" {label}: {color}{value}{RESET}"
        # Görünür uzunluk hesapla (ANSI kaçış dizileri hariç)
        visible = f" {label}: {value}"
        padding = width - len(visible)
        return f"║{content}{' ' * max(padding, 0)}║"

    print(f"{CYAN}╔{'═' * width}╗{RESET}")
    print(f"{CYAN}║{BRIGHT}{'  🤖 AI Kripto Trading Sinyal Botu v1.0':^{width}}{RESET}{CYAN}║{RESET}")
    print(f"{CYAN}{sep}{RESET}")
    print(row(" Çift", f"{symbol[:3]}/{symbol[3:]}", CYAN))
    print(row(" Zaman Dilimi", timeframe, WHITE))
    print(row(" Fiyat", f"{price_str} ({change_str})", change_color))
    print(row(" Sinyal", get_signal_emoji(signal), signal_color))
    print(row(" Güven", conf_bar, signal_color))
    print(row(" Piyasa", market_cond, YELLOW))
    print(f"{CYAN}{sep}{RESET}")
    print(row(" Giriş", entry_str, WHITE))
    print(row(" Stop Loss", sl_str, RED))
    print(row(" TP1", tp1_str, GREEN))
    print(row(" TP2", tp2_str, GREEN))
    print(row(" TP3", tp3_str, GREEN))
    print(row(" Risk/Ödül", rr_str, YELLOW))
    print(f"{CYAN}╚{'═' * width}╝{RESET}")
    print()


def print_technical_summary(signals_dict: dict, score: float) -> None:
    """
    Teknik gösterge sinyallerini tablo formatında yazdırır.

    Args:
        signals_dict: Gösterge adı -> sinyal eşlemesi
        score: Teknik genel skor
    """
    if not signals_dict:
        return

    table_data = []
    for name, signal in signals_dict.items():
        if signal == "LONG":
            colored = f"{GREEN}{signal}{RESET}"
        elif signal == "SHORT":
            colored = f"{RED}{signal}{RESET}"
        else:
            colored = f"{YELLOW}{signal}{RESET}"
        table_data.append([name, colored])

    print(f"\n{CYAN}{BRIGHT}📊 Teknik Gösterge Özeti{RESET}")
    print(tabulate(table_data, headers=["Gösterge", "Sinyal"], tablefmt="rounded_outline"))

    score_color = GREEN if score > 0 else (RED if score < 0 else YELLOW)
    print(f"\n{WHITE}Genel Teknik Skor: {score_color}{BRIGHT}{score:+.1f}{RESET}\n")


def save_signal_history(result: dict) -> str:
    """
    Sinyal sonucunu JSON dosyasına kaydeder.

    Args:
        result: signal_engine.analyze_pair() çıktısı

    Returns:
        Kaydedilen dosyanın yolu
    """
    os.makedirs(HISTORY_DIR, exist_ok=True)

    symbol = result.get("symbol", "UNKNOWN")
    timeframe = result.get("timeframe", "unknown")
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    filename = f"{HISTORY_DIR}/{symbol}_{timeframe}_{timestamp}.json"

    # DataFrame'leri ve serileştirilemeyen nesneleri temizle
    safe_result = {
        k: v for k, v in result.items()
        if not hasattr(v, "to_dict")  # pandas DataFrame gibi nesneleri atla
    }

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(safe_result, f, ensure_ascii=False, indent=2, default=str)

    return filename
