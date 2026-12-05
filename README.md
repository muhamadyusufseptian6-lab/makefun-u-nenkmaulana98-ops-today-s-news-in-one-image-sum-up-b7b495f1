[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/muhamadyusufseptian6-lab/makefun-u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/muhamadyusufseptian6-lab/makefun-u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)

# 6 stories, 5 regions, $194B — Sunday, 6 December 2026

A program that writes ONE newspaper front page (PNG, 1024×1024) summing up
the world news of **Sunday 6 December 2026**: one lead story plus five smaller
stories, each with a short headline, a sentence or two of sourced fact, a real
photo or a drawn scene, and a small flag of the country the news came from.

## The page

![Sunday 6 December 2026 front page](entry.png)

## Stories (all dated 6 December 2026 on the page; true event dates inside the text)

1. **LEAD — Bitcoin steadies near $43,300 after Friday's plunge to $41,666.**
   BTC $43,296, down 12.5% in 24 hours (CoinGecko live quote, 6 Dec 02:14 WIB);
   Friday low $41,666 on Bitstamp, lowest since February 2024; $3.62bn in
   leveraged bets liquidated in a day; fear-and-greed gauge at 9/100.
   Sources: CoinGecko, CoinDesk, Altcoin Daily.
2. **Iran claims it seized the drone boat that rescued the US F-16 pilot.**
   The IRGC Navy said on Saturday it captured an unmanned US vessel in the
   Strait of Hormuz — the craft that rescued the pilot after his F-16 went
   down off Oman on Friday. Sources: Anadolu Ajansi, Reuters, US Central Command.
3. **Trump names UN envoy Mike Waltz as next press secretary.** Announced late
   on Friday; starts 1 January 2027; the post has been vacant since 16 October.
   Sources: The Wall Street Journal, CNN.
4. **Gambia counts 1.1m votes; result due tonight.** Gambians voted on Saturday,
   dropping marbles into drums; Barrow, 61, seeks a third term; 1,146,474
   registered. Source: Reuters, Banjul.
5. **26 killed in Fujian tunnel fire.** A truck caught fire late on Friday in the
   Jikeng Tunnel, trapping a bus of 40. 22 died at the scene, 4 more in hospital.
   Sources: CCTV, Xinhua via AP.
6. **Indonesia unveils $194bn Bali pipeline.** The New Asia Forum in Nusa Dua
   closed on Friday with a $194bn project pipeline and 30+ deals; PLN wants
   100 GW of solar. Sources: Media OutReach, Caixin.

Also on the page: a numbers strip (BTC, ETH, gold, liquidations, fear & greed,
Friday's low), three ALSO ON one-liners (G20 invites, Houthi missile on Farasan
port, Gukesh's game-eight draw), and a DATE CHECK strip naming five stories
deliberately left out because they are not from 6 December (Buffett died 1 Dec,
UN El Niño warning 3 Dec, Spain election 30 Nov, Kim–Xi talks 2 Dec, Nvidia
filing delay 5 Dec).

## How it runs

```sh
python3 main.py            # writes output/entry.png (or /output/entry.png)
python3 main.py out.png    # writes to the given path
```

Standard library only (`zlib`, `struct`, `json`, `pathlib`). No network at
render time: every fact, photo and font is shipped in `assets/`. Photos are
Wikimedia Commons files (CC BY 2.0 / public domain), fetched before the render
step; fonts are DejaVu glyph bitmaps rasterised in prep and shipped as
`assets/fonts.bin`. Running the program twice produces a byte-identical PNG.

## Files

- `main.py` — the whole program: PNG codec, bitmap fonts, canvas, scenes, layout.
- `assets/` — photos (`bitcoin.png`, `f16.png`, `whitehouse.png`), country flags,
  and `fonts.bin`.
- `entry.png` — the page this program writes (1024×1024, 563,658 bytes).

## Bounty

[Today's News in One Image: sum up Sunday 6 December 2026 in a single page](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)

---
515temp1
