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
  ~3 mm i elementy testera na spodzie), pogłębienia pod łby śrub od spodu
  (stopa słupka Ø9,6 do wysokości 4,4 mm, żeby ścianka wokół pogłębienia miała 1,55 mm), szczeliny wentylacyjne pod
  LDO (U11–U13).
- **Lid:** 11 mm nad PCB (zworki z nasadkami ~9 mm), słupki Ø8 dociskające PCB z otworami Ø4,0 × 8 mm
  na wtopki M3, wycięcia w ściankach: USB-C 13 × 7 mm (miejsce na wtyk z obudową), J3, J4+J5, J6
  (wysokość 5,9 mm – wchodzi żeńska listwa 2,54 mm, piny wystają ~4 mm za ściankę). W pokrywie: okno JP3
  (I2C pull-up), otwór RESET Ø3 z tulejką prowadzącą (wciskanie szpilką), otwory LED TX/RX/PWR/LED1/LED2 Ø2 ze światłowodami (niżej),
  szczeliny wentylacyjne.
- **Pole na naklejkę:** wierzch pokrywy nie ma żadnych napisów – wszystkie opisy są na jednej naklejce **68 × 58 mm**
  (R2, naklejkę robić ~0,5 mm mniejszą). Pole X 11…79, Y 11…69 (układ skryptu, parametr `STICKER`) jest płaskie, na równo
  z wierzchem, a otacza je rowek 0,8 × 0,4 mm (`FRAME_W`, `FRAME_D`). Bez wgłębienia, bo pokrywa drukuje się wierzchem do
  stołu – duże wgłębienie byłoby mostem ~60 mm bez podparcia. Otwory LED i RESET są na lewo od pola, JP3 nad nim,
  szczeliny wentylacyjne pod nim, więc naklejka niczego nie zasłania.
- **Naklejka:** `make_sticker.py` generuje gotowy projekt 67,5 × 57,5 mm (pole minus 0,25 mm na stronę) z opisami na
  wysokości pinów, diod i otworów oraz logo IXCOM; pozycje CH0–CH5, TX, RX i PWR są lekko ściśnięte, bo ich piny / diody leżą blisko
  krawędzi pola lub poza nim – kreska wskazuje właściwe miejsce. W złączach górny rząd pinów to pady nieparzyste (sygnały), dolny parzyste
  (OUT/CLK/SYNC: GND). Drukować w skali 100 % (na A4 jest odcinek kontrolny 50 mm).

  ![Naklejka na pokrywie](preview_sticker.png)
- **Światłowody LED (TX D1, RX D2, PWR D21, LED1 D22 – pin 132, LED2 D23 – pin 134):** osobna część `lightpipes` –
  5 prętów Ø2,2 mm z końcówką Ø1,9 mm,
  która wchodzi w otwór Ø2 w pokrywie i kończy się na równo z jej powierzchnią. Dół pręta 0,3 mm nad diodą 0603.
  Pręty wkłada się od środka pokrywy przed montażem; stopień Ø2,2/Ø1,9 opiera się o pokrywę od spodu, a dioda
  na płytce nie pozwala prętowi wypaść. W pokrywie wokół każdego pręta nieprzezroczysta osłona Ø3,4 (otwór Ø2,4)
  sięgająca 0,4 mm nad diodę – TX i RX (2,9 mm od siebie) mają wspólny blok ze ścianką 0,5 mm, więc światło jednej
  diody nie przechodzi do drugiej. Parametry: `LED_*`, `PIPE_*`, `BORE_D`, `SHROUD_*`.
  Druk: przezroczysty PETG lub żywica (SLA), pręty pionowo, końcówką do góry; górną powierzchnię można zmatowić.
  Zamiennik: gotowe światłowody Ø2 mm przycięte na długość 11,9 mm.
  LED1 i LED2 (4,5 mm od siebie) mają osobne osłony.
- JTAG (J2) i zworki JP1/JP2 (nCONFIG, BOOT_SEL) są dostępne po zdjęciu pokrywy.

## Montaż

4 × **wtopka M3** (heat-set insert, np. M3 × 5,7 mm, Ø zewn. ~4,6–5 mm) wciśnięta lutownicą w słupki pokrywy
(otwór Ø4,0, głębokość 8 mm) i 4 × śruba **M3 × 12** (DIN 912 / ISO 7380) od spodu: pogłębienie w dnie,
słupek, PCB, wtopka (~6,6 mm gwintu w wtopce). Średnicę otworu pod konkretne wtopki ustawia `INSERT_D`.

Druk: pliki **STL są już w pozycji do druku** (Z = 0; base dnem, lid wierzchem do stołu, światłowody
pionowo) – nie odwracać w slicerze, bez podpór. STEP i FCStd są w pozycji montażowej: pokrywa wczytana z nich
wierzchem do góry daje w slicerze „floating regions” (osłony LED i tulejka RESET zaczynają się w powietrzu). PETG/ASA przy dłuższej pracy LDO przy 5 V.

## Pliki

| Plik | Opis |
|---|---|
| `make_enclosure.py` | Skrypt generujący (wszystkie wymiary jako parametry na początku pliku) |
| `make_previews.py` | Podglądy `preview_*.png` z plików STEP (`freecad.exe enclosure\make_previews.py`, wymaga GUI, zamyka FreeCAD) |
| `make_sticker.py` | Generator naklejki (`python enclosure\make_sticker.py`, PDF przez Microsoft Edge) |
| `seqgen16_sticker.svg/.pdf`, `seqgen16_sticker_a4.pdf` | Naklejka 1:1 (strona = naklejka) i arkusz A4 z 6 sztukami i znacznikami cięcia |
| `seqgen16_case.FCStd` | Model FreeCAD: Base, Lid, LightPipes (+ PCB, jeśli był `pcb.step`) |
| `seqgen16_case_base.step/.stl`, `seqgen16_case_lid.step/.stl` | Wyjścia do CAD / slicera |
| `seqgen16_case_lightpipes.step/.stl` | 5 światłowodów LED: TX, RX, PWR, LED1, LED2 |

Generowanie (model płytki opcjonalny – służy do sprawdzenia kolizji, nie jest w repo):

```powershell
& "C:\Program Files\KiCad\10.0\bin\kicad-cli.exe" pcb export step --subst-models -f -o enclosure\pcb.step pcb\seqgen16\seqgen16.kicad_pcb
& "C:\Program Files\FreeCAD 1.1\bin\freecadcmd.exe" enclosure\make_enclosure.py
```

Skrypt wypisuje objętość części wspólnej obudowy z modelem płytki – ma być `0.000 mm3`.
Uwaga: w bibliotece KiCad brak modeli 3D U1 (EQFP-144) i X1 – oba są niskie (< 2 mm).

Pozycje złączy, otworów, LED i przycisku są przepisane z `seqgen16.kicad_pcb` – przy zmianie
rozmieszczenia płytki trzeba je poprawić w skrypcie.
