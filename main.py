"""
Ana çalıştırma dosyası.
CLI argümanlarını işler ve sinyal analizini başlatır.
"""

import argparse
import sys
import time

import schedule

import config
from binance_client import BinanceClient
from signal_engine import SignalEngine
from utils import (
    print_banner,
    print_signal_box,
    print_technical_summary,
    save_signal_history,
)


def check_api_keys() -> bool:
    """
    Gerekli API anahtarlarının varlığını kontrol eder.

    Returns:
        Tüm anahtarlar mevcutsa True, eksikse False
    """
    if not config.OPENAI_API_KEY:
        print(
            "[HATA] OPENAI_API_KEY bulunamadı! "
            "Lütfen .env dosyasına OpenAI API anahtarınızı ekleyin."
        )
        return False
    return True


def run_analysis(engine: SignalEngine, pairs: list[str], timeframes: list[str]) -> None:
    """
    Seçili çiftler ve zaman dilimleri için analiz çalıştırır ve sonuçları gösterir.

    Args:
        engine: SignalEngine örneği
        pairs: Analiz edilecek işlem çiftleri
        timeframes: Analiz edilecek zaman dilimleri
    """
    print(f"\n[BİLGİ] Analiz başlıyor... ({', '.join(pairs)} | {', '.join(timeframes)})\n")

    for symbol in pairs:
        for tf in timeframes:
            result = engine.analyze_pair(symbol, tf)
            print_signal_box(result)

            if result.get("signals_dict"):
                print_technical_summary(result["signals_dict"], result.get("tech_score", 0))

            try:
                filepath = save_signal_history(result)
                print(f"[BİLGİ] Sinyal kaydedildi: {filepath}\n")
            except Exception as e:
                print(f"[UYARI] Sinyal kaydedilemedi: {e}\n")


def parse_args() -> argparse.Namespace:
    """CLI argümanlarını ayrıştırır."""
    parser = argparse.ArgumentParser(
        description="🤖 AI Kripto Trading Sinyal Botu - Binance + OpenAI GPT",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--pair",
        type=str,
        default="all",
        help="İşlem çifti: BTCUSDT, ETHUSDT veya all (varsayılan: all)",
    )
    parser.add_argument(
        "--timeframe",
        type=str,
        default="1h",
        help="Zaman dilimi: 15m, 1h, 4h, 1d veya all (varsayılan: 1h)",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=60,
        help="Otomatik analiz aralığı (dakika, varsayılan: 60)",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Tek seferlik analiz yap ve çık",
    )
    return parser.parse_args()


def resolve_pairs(pair_arg: str) -> list[str]:
    """Pair argümanını geçerli çift listesine dönüştürür."""
    if pair_arg.lower() == "all":
        return config.TRADING_PAIRS
    pair = pair_arg.upper()
    if pair not in config.TRADING_PAIRS:
        print(
            f"[HATA] Geçersiz çift: {pair}. "
            f"Desteklenenler: {', '.join(config.TRADING_PAIRS)} veya 'all'"
        )
        sys.exit(1)
    return [pair]


def resolve_timeframes(tf_arg: str) -> list[str]:
    """Timeframe argümanını geçerli zaman dilimi listesine dönüştürür."""
    if tf_arg.lower() == "all":
        return config.TIMEFRAMES
    if tf_arg not in config.TIMEFRAMES:
        print(
            f"[HATA] Geçersiz zaman dilimi: {tf_arg}. "
            f"Desteklenenler: {', '.join(config.TIMEFRAMES)} veya 'all'"
        )
        sys.exit(1)
    return [tf_arg]


def main() -> None:
    """Ana giriş noktası."""
    args = parse_args()
    print_banner()

    if not check_api_keys():
        sys.exit(1)

    pairs = resolve_pairs(args.pair)
    timeframes = resolve_timeframes(args.timeframe)

    client = BinanceClient()
    engine = SignalEngine(client=client)

    if args.once:
        run_analysis(engine, pairs, timeframes)
        return

    # Periyodik analiz
    print(f"[BİLGİ] Bot başlatıldı. Her {args.interval} dakikada analiz yapılacak.")
    print("[BİLGİ] Durdurmak için Ctrl+C tuşlarına basın.\n")

    # İlk analizi hemen çalıştır
    run_analysis(engine, pairs, timeframes)

    def scheduled_job() -> None:
        run_analysis(engine, pairs, timeframes)

    schedule.every(args.interval).minutes.do(scheduled_job)

    try:
        while True:
            schedule.run_pending()
            time.sleep(30)
    except KeyboardInterrupt:
        print("\n[BİLGİ] Bot durduruldu. Güle güle!")


if __name__ == "__main__":
    main()
