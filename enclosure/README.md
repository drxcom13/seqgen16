# Obudowa SeqGen16 (FreeCAD)

Dwuczęściowa obudowa do druku 3D pod płytkę `pcb/seqgen16` (80 × 80 mm). Wymiary zewnętrzne
**85 × 85 × 21,6 mm**, ścianki 2 mm, luz płytka–ścianka 0,5 mm. Narożniki R3, górna krawędź pokrywy
i dolna krawędź podstawy zaokrąglone R1,5 (`R_EDGE`).

![Obudowa](preview_closed.png)
![Rozstrzelony widok](preview_exploded.png)
![Wnętrze pokrywy: osłony diod LED ze światłowodami](preview_lid_inside.png)

## Budowa

- **Podział na wysokości górnej powierzchni PCB.** Kątowe złącza J3/J4/J5 (prawa krawędź) i J6 (górna)
  wystają ~6 mm za krawędź płytki, więc płytki nie da się włożyć w zamkniętą ściankę. Dolna część
  (`base`) kończy się na poziomie górnej strony PCB, pokrywa (`lid`) ma w ściankach wycięcia otwarte
  od dołu – nasuwa się na wystające piny.
- **Base:** dno 2 mm, 4 słupki Ø7 pod otworami M3 (PCB 5 mm nad dnem – miejsce na końcówki pinów THT
  ~3 mm i elementy testera na spodzie), pogłębienia pod łby śrub od spodu, szczeliny wentylacyjne pod
  LDO (U11–U13).
- **Lid:** 11 mm nad PCB (zworki z nasadkami ~9 mm), słupki Ø8 dociskające PCB z otworami Ø4,0 × 8 mm
  na wtopki M3, wycięcia w ściankach: USB-C 13 × 7 mm (miejsce na wtyk z obudową), J3, J4+J5, J6
  (wysokość 5,9 mm – wchodzi żeńska listwa 2,54 mm, piny wystają ~4 mm za ściankę). W pokrywie: okno JP3
  (I2C pull-up), otwór RESET Ø3 z tulejką prowadzącą (wciskanie szpilką), otwory LED TX/RX/PWR Ø2 i LED1/LED2 1,6 × 0,9 mm ze światłowodami (niżej),
  szczeliny wentylacyjne, opisy grawerowane 0,6 mm (nad J3 linia łącząca CH0 i CH15), kieszenie na wkładki.
  **Wgłębienia na naklejki z opisem pinów, osobno przy każdym złączu** (głębokość 0,5 mm, R1,5, lista
  `STICKERS`; naklejkę robić ~0,5 mm mniejszą):

  | Złącze | Wymiar | Położenie (X, Y w układzie skryptu) |
  |---|---|---|
  | OUT (J3) | 13 × 41 mm | 56…69, 30,5…71,5 – na wysokości pinów, CH0 u góry |
  | BASE_CLK (J4) | 13 × 5,6 mm | 56…69, 19,9…25,5 |
  | SYNC (J5) | 13 × 5,5 mm | 56…69, 11,5…17 |
  | PROTO (J6) | 19 × 12 mm | 25,5…44,5, 66,5…78,5 – przy górnej krawędzi |
- **Światłowody LED (TX D1, RX D2, PWR D21):** osobna część `lightpipes` – 3 pręty Ø2,2 mm z końcówką Ø1,9 mm,
  która wchodzi w otwór Ø2 w pokrywie i kończy się na równo z jej powierzchnią. Dół pręta 0,3 mm nad diodą 0603.
  Pręty wkłada się od środka pokrywy przed montażem; stopień Ø2,2/Ø1,9 opiera się o pokrywę od spodu, a dioda
  na płytce nie pozwala prętowi wypaść. W pokrywie wokół każdego pręta nieprzezroczysta osłona Ø3,4 (otwór Ø2,4)
  sięgająca 0,4 mm nad diodę – TX i RX (2,9 mm od siebie) mają wspólny blok ze ścianką 0,5 mm, więc światło jednej
  diody nie przechodzi do drugiej. Parametry: `LED_*`, `PIPE_*`, `BORE_D`, `SHROUD_*`.
  Druk: przezroczysty PETG lub żywica (SLA), pręty pionowo, końcówką do góry; górną powierzchnię można zmatowić.
  Zamiennik: gotowe światłowody Ø2 mm przycięte na długość 11,9 mm.
- **Światłowody LED1 (D22, pin 132) i LED2 (D23, pin 134):** diody leżą tylko 1,9 mm od siebie, więc zamiast
  prętów są dwie płaskie belki 1,8 × 1,1 mm (wzdłuż diody) z końcówką 1,5 × 0,8 mm w otworze 1,6 × 0,9 mm.
  Wspólna osłona z dwoma otworami 2,0 × 1,3 mm, ścianka między nimi 0,6 mm, ścianka zewnętrzna 0,5 mm.
  Parametry: `USER_LEDS`, `UPIPE`, `UTIP`, `UHOLE`, `UBORE`, `USHROUD_WALL`.
  Opis na pokrywie: jeden napis „LED1/2” (dwa osobne przy rozstawie 1,9 mm byłyby nieczytelne); LED1 = otwór
  bliżej tylnej krawędzi (złącza J6), LED2 = bliżej przedniej.
- **Wkładki w drugim kolorze (napis „SeqGen16” i logo IXCOM z płytki):** w pokrywie kieszenie głębokie na 1 mm
  (`INLAY_DEPTH`), osobna część `inlays` – 14 kawałków (8 liter, 6 części logo) mniejszych o **0,1 mm na stronę**
  (`INLAY_CLEAR`, luz 0,2 mm na szerokość), grubość 1 mm – po wciśnięciu równo z powierzchnią pokrywy. Napis 7,5 mm,
  logo z footprintu `LOGO1` (`seqgen16:IXCOM_Logo`) w skali ×2,8 (ok. 39 × 10 mm), linie co najmniej 1 mm
  (`LOGO_MIN_W`), małe kółka jako pełne kropki – cieńszych linii nie da się wydrukować jako wkładki. Najcieńsze
  miejsca wkładek ok. 0,8 mm, ścianki między kieszeniami ok. 0,85 mm. Druk wkładek widoczną stroną do stołu
  (gładka powierzchnia), z innego filamentu (np. biały PLA/PETG); przy luźnym pasowaniu kropla kleju CA.
  Luz do zmiany w `INLAY_CLEAR` (0,05–0,15 mm zależnie od drukarki).
- JTAG (J2) i zworki JP1/JP2 (nCONFIG, BOOT_SEL) są dostępne po zdjęciu pokrywy.

## Montaż

4 × **wtopka M3** (heat-set insert, np. M3 × 5,7 mm, Ø zewn. ~4,6–5 mm) wciśnięta lutownicą w słupki pokrywy
(otwór Ø4,0, głębokość 8 mm) i 4 × śruba **M3 × 12** (DIN 912 / ISO 7380) od spodu: pogłębienie w dnie,
słupek, PCB, wtopka (~6,6 mm gwintu w wtopce). Średnicę otworu pod konkretne wtopki ustawia `INSERT_D`.

Druk: base dnem do stołu, lid górą do stołu (bez podpór). PETG/ASA przy dłuższej pracy LDO przy 5 V.

## Pliki

| Plik | Opis |
|---|---|
| `make_enclosure.py` | Skrypt generujący (wszystkie wymiary jako parametry na początku pliku) |
| `make_previews.py` | Podglądy `preview_*.png` z plików STEP (`freecad.exe enclosure\make_previews.py`, wymaga GUI, zamyka FreeCAD) |
| `seqgen16_case.FCStd` | Model FreeCAD: Base, Lid, LightPipes, Inlays (+ PCB, jeśli był `pcb.step`) |
| `seqgen16_case_base.step/.stl`, `seqgen16_case_lid.step/.stl` | Wyjścia do CAD / slicera |
| `seqgen16_case_lightpipes.step/.stl` | 5 światłowodów LED: TX, RX, PWR, LED1, LED2 (w pozycji montażowej) |
| `seqgen16_case_inlays.step/.stl` | wkładki napisu i logo (w pozycji montażowej, drugi kolor) |

Generowanie (model płytki opcjonalny – służy do sprawdzenia kolizji, nie jest w repo):

```powershell
& "C:\Program Files\KiCad\10.0\bin\kicad-cli.exe" pcb export step --subst-models -f -o enclosure\pcb.step pcb\seqgen16\seqgen16.kicad_pcb
& "C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" enclosure\make_enclosure.py
```

Skrypt wypisuje objętość części wspólnej obudowy z modelem płytki – ma być `0.000 mm3`.
Uwaga: w bibliotece KiCad brak modeli 3D U1 (EQFP-144) i X1 – oba są niskie (< 2 mm).

Pozycje złączy, otworów, LED i przycisku są przepisane z `seqgen16.kicad_pcb` – przy zmianie
rozmieszczenia płytki trzeba je poprawić w skrypcie.
