# CLAUDE.md – notatki dla kolejnych sesji Claude Code

Ten plik jest czytany automatycznie przez Claude Code przy pracy w tym repozytorium.
Zawiera kontekst, którego nie widać w samym kodzie: decyzje, pułapki środowiska i stan prac.
Szczegóły techniczne użytkowe są w `README.md`, protokół w `PROTOCOL.md`.

## Projekt w skrócie

16-kanałowy **cyfrowy** generator sekwencji testowych na płytce **MAX 10 10M08 Evaluation Kit**
(10M08SAE144C8G, 50 MHz). PC (Python) → RS-232 (USB-UART 3,3 V) → **Nios V/c** w FPGA → 16 bloków VHDL
`seq_channel` (1 blok = 1 kanał). Dodatkowe wyjścia BASE_CLK i SYNC wyrównane co do taktu z kanałami.

## Komunikacja z użytkownikiem

- Użytkownik pisze **po polsku** – odpowiadaj po polsku.
- **Aplikacja PC wyłącznie po angielsku** (UI, komunikaty, CLI, docstringi w `pc/`).
- Dokumentacja (`README.md`, `PROTOCOL.md`) po polsku. Komentarze w VHDL/C po polsku bez znaków
  diakrytycznych (ASCII) – zachowaj ten styl.

## Kluczowe decyzje (i dlaczego)

| Decyzja | Powód |
|---|---|
| **Nios V/c**, nie Nios II | Quartus 25.1 nie ma już rdzenia Nios II Gen2 w Platform Designerze. Nios V/m też działa (`build_fpga.ps1 -Cpu niosv_m`), ale zajmuje ~96 % LE – V/c ~56 %. |
| Firmware **bare-metal** (własne `crt0.S`, `link.ld`), bez HAL/BSP | Mieści się w 16 KB RAM (~2,6 KB kodu), brak zależności od narzędzi BSP. V/c nie ma CSR/przerwań → crt0 nie używa CSR, firmware na pollingu. |
| Źródła FPGA w **VHDL** | Wymóg użytkownika (pierwotnie było Verilog). |
| Wyjścia **tylko cyfrowe 0/1** | Wymóg użytkownika; wcześniej był sigma-delta 8-bit – usunięty. Pamięć kanału 1024 × 1 bit. |
| Krok liczony od **wspólnej podstawy 1 µs** (rejestr PERIOD = µs − 1, 20 bit) | Krok 1 µs … 1,048 s. Aplikacja dopuszcza 1 µs … 1 s (pierwotne wymaganie 1 ms … 1 s, rozszerzone na prośbę). |
| START restartuje podstawę 1 µs, BASE_CLK i SYNC | Pierwszy krok trwa dokładnie zadany czas, zbocza BASE_CLK/SYNC = zbocza kanałów. |
| BASE_CLK nadaje **tylko gdy pracuje kanał**; przy START wyjścia BASE_CLK/SYNC schodzą na 1 takt do 0 | Błąd wykryty symulacją: gdy BASE_CLK był w stanie 1 w chwili START, nie było zbocza narastającego. |
| Rejestry PERIOD/LAST/CFG **tylko do zapisu**, firmware trzyma kopie (`shadow`) | Oszczędność ~200+ LE na multiplekserze odczytu. |
| `FAST_OUTPUT_REGISTER` na wszystkich wyjściach kanałów/BASE_CLK/SYNC | Minimalny rozrzut zboczy między pinami; każde wyjście musi pochodzić wprost z rejestru (nie psuj tego). |
| **Zamiennik U1 = 10M16SAE144** (`build_fpga.ps1 -Device 10M16SAE144C8G`), nie wersja D | 2026-12-12: problem z dostępnością 10M08SAE144. Użytkownik chciał opcji z układem D (osobne zasilanie rdzenia, wybór rezystorem 0 Ω), ale MAX 10 D nie istnieje w E144 (Quartus 25.1: tylko F256/U324/F484/V81/DB610). 10M16SAE144 ma identyczne piny (także VCC_ONE/VCCA/GND – sprawdzone w `.pin`), płytka bez zmian. |
| Protokół binarny `A5 5A | CMD | LEN | payload | CRC16-CCITT-FALSE` | Odporny na śmieci na linii; opis w `PROTOCOL.md`. Wersja firmware 2.3. |

## Środowisko (ten komputer użytkownika)

- Quartus Prime Lite **25.1std**: `C:\altera_lite\25.1std` (Questa FSE w `questa_fse`).
  (2026-11-21/22 instalacje się zmieniały: chwilowo był tylko 24.1std w `C:\intelFPGA_lite`, potem odinstalowany.
  Zanim zbudujesz, sprawdź, czy `quartus_sh.exe` istnieje; inną instalację podaj przez `-Quartus`.)
- KiCad 10 (`C:\Program Files\KiCad\10.0\bin\kicad-cli.exe` – eksport netlisty do weryfikacji). Projekt własnej
  płytki `pcb/seqgen16`: arkusze FPGA, USB (FT232RNL, USB-C; od 2026-11-24 cała płytka za FB1 = Würth 74279221601 (1206, 600 Ω, 2,5 A; od 2026-11-25, wcześniej TDK MPZ2012S601AT000)
  : strona złącza = sieć `VBUS_USB` (TVS D24 SMF5.0A, symbol Diode:SM6T6V8A, pin 1 = katoda, D_SMF),
  za koralikiem `VBUS_FT` (FT232 C1/C2, ~4,8 µF – limit USB 10 µF),
  dalej klucz U10 TPS22917DBV (ON = VIN, CT C45 2,2n do VIN → narastanie ~5 ms, inrush ~55 mA, QOD NC) → `VBUS`
  dla reszty płytki (~54 µF: C15 47u, C16, wejścia LDO VCCB)), Power (**U9 = TI TPSM828302** od 2026-11-23, zamiast
  EP5388QI: moduł buck 2 A z cewką, wariant TPSM828302ARDSR = QFN-FCMOD-9 3×3 mm RDS0009A – jedyny aktywny;
  karta SLVSGM1D; piny 1 VIN, 2 GND, 3 MODE, 4 FB, 5 VOS, 6 VOUT, 7 PG, 8 SW, 9 EN; VFB 0,5 V; dzielnik
  R35 1,43M / R36 255k → 3,304 V (wartości policzone, nie z karty; R36 musi być 200k–600k); MODE = GND (auto
  PSM/PWM); EN z VBUS przez R23/C17; PG i SW niepodłączone; CIN C16 4,7u, COUT C18 47u ≥ 12 µF efektywnie.
  Footprint `seqgen16:TI_RDS0009A_QFN-FCMOD-9_3x3mm` (biblioteka projektu `seqgen16.pretty` + `fp-lib-table`,
  2026-11-23): współrzędne padów wyciągnięte z wektorów rysunku TI 4228326/D (str. 38 karty, skala 25X), pady 6/8
  wg otworu maski (SMD), pozostałe NSMD z maską +0,05 mm, pasta 6/8 −12 %. Symbol w `seqgen16.kicad_sym`.
  **VCCB programowane** (2026-11-24, wszystkie grupy jednakowo): U11 TLV75801PDRV → `VCCB_A` (U4, U5), U12 → `VCCB_B`
  (U6, U7, U8), z VBUS; VOUT = 0,55 V × (1 + Rtop/Rbot), Rtop 20k, Rbot 8,87k (1,8 V); dodatkowe rezystory do GND
  przez piny FPGA open-drain (stan niski = aktywny): `VSEL_2V5_N` 15,4k (2,5 V, pin 39), `VSEL_3V3_N` 7,32k (3,3 V,
  pin 41), oba → 4,0 V, `VSEL_5V_N` 2,94k (pin 43, nastawa 5,53 V → dropout ≈ VBUS − 40 mV). EN obu LDO = `VCCB_EN`
  (R48 100k do +3V3), Q1 2N7002 zwiera EN do GND, gdy `VCCB_OFF` (pin 38) wysoki (R49 100k do +3V3 na bramce – stan wyłączony też
  przy niesterowanym pinie FPGA) – słabe pull-upy FPGA podczas
  konfiguracji → LDO wyłączone, wyjścia TXU w Hi-Z (Ioff). Bez klucza 5 V równolegle: TLV758P ma rozładowanie
  wyjścia 95 Ω przy EN = 0. Moc w LDO przy 1,8 V i 20 mA/wyjście: ~0,5–0,65 W na układ (RθJA 80 °C/W, WSON).
  Sterowanie (2026-11-24): rejestr VCCB (0x0009) w `seq_gen16` – każdy zapis wyłącza LDO na 2,5 ms (rozładowanie),
  potem włącza nowy poziom; top: `vccb_off` = not en, `vsel_*_n` = '0' albo 'Z' (open-drain, bez pull-upów w .qsf).
  Firmware 2.2: SET_VOUT 0x14 / GET_VOUT 0x15 (level 0 = off … 5 = 5 V), po starcie 0, zapis tylko przy zmianie.
  PC: `SeqGen.set_output_voltage()`, `Project.output_voltage` (domyślnie 3,3 V, wysyłane w `upload_project`),
  GUI panel „Output level”, CLI `vout`. Na sprzęcie jeszcze nie sprawdzone (płytka nie istnieje).
  `layout_power.py` nie zawiera bloku VCCB (dodany skryptem jednorazowym) – ponowne uruchomienie usunie jego
  połączenia.
  **Tester protokołów (2026-11-25, etap 1 = tryby master):** arkusz `tester.kicad_sch` („Protocol tester”, strona 7,
  utworzony skryptem jednorazowym – brak skryptu layout). J6 2x6 (1 PVCC, 2/4/8 GND, 3 SCK, 5 MOSI, 6 MISO, 7 CS,
  9 SDA, 10 SCL, 11 TX, 12 RX), PVCC z U13 TLV75801P (dzielnik jak VCCB: R50–R54, EN: R55, Q2 + R56, piny 21/22/24/25
  `PVCC_OFF`/`PSEL_*_N`), U14–U19 SN74LVC1T45 (A = FPGA +3V3, B = PVCC; DIR: `PT_DIR_SPI` dla SCK/MOSI/CS, `PT_DIR_MISO`,
  `PT_DIR_TX`, RX na stałe B→A), I2C: Q3/Q4 2N7002 open-drain (bramki 2,2k do GND – słaby pull-up FPGA przy konfiguracji
  nie może ich otworzyć) + U20 SN74LVC2T45 (DIR = GND) jako wejście; zwykłe translatory I2C (TXS0102, PCA9306, LSF)
  odrzucone – wymagają VCCA < VCCB, a PVCC może być 1,8 V. JP3 = pull-upy 2,2k do PVCC. 33R + TSD05C na każdej linii,
  100k do poziomu spoczynkowego. Piny FPGA (od 2026-12-09): 97 SCK, 88 MOSI, 86 CS, 92 MISO, 87 DIR_SPI, 91 DIR_MISO,
  85 TX, 84 DIR_TX, 81 RX, 96/93 SDA_IN/SCL_IN, 90/89 SDA_DRV/SCL_DRV. PCB: J6 (od 2026-12-10 złącze kątowe
  `PinHeader_2x06_P2.54mm_Horizontal`, piny wystają za górną krawędź) i JP3 na górnej krawędzi (front),
  SMD testera na spodzie między J6 a U1 (x 28–68 mm, nie dalej niż 68,5 – przelotki J3 przy x 69,25); użytkownik wybrał
  „upchnij na 80x80” zamiast powiększenia płytki. FPGA: `quartus/ip/proto_io` (Avalon 0x0003_0000, kolejki TX 512×10 /
  RX 512×9 w `pt_ram.vhd` – osobna encja, bo wnioskowanie w procesie dawało rejestry zamiast M9K), HOLD (zapis adres 5),
  licznik µs w PINS [31:8] (Nios V/c nie ma timera). Firmware 2.3: komendy 0x40–0x45 (PT_*). PC: `SeqGen.spi_*`,
  `i2c_*`, `uart_*`, okno `pc/proto_gui.py` („Serial tester (J6)…”), CLI `spi`/`i2c`/`i2c-scan`/`uart`/`pins`/`pt-level`,
  wirtualny układ `pc/proto_target.py` (pętle MOSI→MISO, TX→RX, EEPROM 0x50) w emulatorze i `fw_sim`.
  **M9K:** przed testerem projekt zajmował 42/42 bloki (`seq_channel` daje 2 kopie pamięci na kanał); z testerem
  RAM Nios zmniejszony do 12 KB – nadal 42/42. Kolejne etapy potrzebują wolnych M9K – sprawdzaj raport fittera.
  I2C master (2026-11-25): bit = 5 jednostek (DIV + 1) taktów, SCL niski 3 / wysoki 2 (SCL = 50 MHz / (5(DIV+1)):
  99 = 100 kHz, 24 = 400 kHz, 9 = 1 MHz); START/STOP: tSU;STA, tSU;STO, tBUF = 2 jednostki. Brak arbitrażu i filtra zakłóceń.
  Ograniczenia: SPI slave będzie możliwy do ~4 MHz (próbkowanie SCK zegarem 50 MHz + opóźnienie MISO).),
  Outputs (TXU0104/TXU0102, VCCB = VCCB_A/VCCB_B 1,8–5 V, 33R + TSD05C, złącza J3 2x16, J4/J5 2x2), Config (oscylator 50 MHz, LED 132/134,
  RESET_N 121, zworki nCONFIG/BOOT_SEL, JTAG 2x5). U1 = **10M08SAE144** (decyzja użytkownika 2026-11-23; zgodne z
  `DEVICE` w `.qsf`); zamiennik bez zmian płytki: 10M16SAE144 (2026-12-12, osobny obraz FPGA – patrz Weryfikacja). KiCad nie ma symbolu SA – jest w bibliotece projektu `seqgen16.kicad_sym` (kopia SC, piny
  3/4/5 = ANAIN1/REFGND/ADC_VREF; ADC nieużywany: ANAIN1, REFGND → GND, ADC_VREF NC).
  **Piny `.qsf` = etykiety globalne na U1 w `fpga.kicad_sch`** (TXD 111, RXD 110 – od 2026-11-24, wcześniej 70/69; CH0..15, SYNC 28, BASE_CLK 29) –
  zmieniaj oba miejsca razem. Przypisanie dla płytki ewaluacyjnej: `git show 22c6dcf:quartus/seqgen16.qsf`.
  Arkusze były generowane skryptami Pythona (poza repo) – same etykiety na końcach pinów, bez przewodów.
  **Styl schematów (wymóg użytkownika 2026-11-23): bliskie elementy łączyć przewodami, etykiet używać oszczędnie**
  (etykieta globalna tam, gdzie sieć schodzi na inny arkusz; lokalna tylko do odległego bloku na tym samym arkuszu).
  **Etykieta lokalna leży na przewodzie na całej długości tekstu** (wymóg 2026-11-25): etykieta na wolnym końcu przewodu,
  tekst biegnie wzdłuż przewodu w stronę pinu. Poprawia to `pcb/tools/label_wires.py` (po nim net_compare + ERC;
  skrypty `layout_*.py` tej reguły nie stosują – po ich uruchomieniu puścić label_wires).
  **Wszystkie opisy na schematach i PCB (notatki, tytuły arkuszy, teksty na płytce) po angielsku** (wymóg 2026-11-23).
  PCB: `pcb/tools/make_board.py` (80x80 mm, 4 warstwy, 4x M3, wyśrodkowana na A4; wyjścia J3/J4/J5 prawa krawędź,
  USB-C lewa; strefy rozmieszczenia na Dwgs.User). Działa tylko na płytce bez innych footprintów.
  `pcb/tools/place_parts.py` (2026-11-24, Python KiCada): footprinty z netlisty (kicadsexpr) na płytkę z sieciami,
  ścieżką symbolu (pod „Update PCB from Schematic”) i polami; rozmieszczenie w tabeli `PLACE` (mm od lewego górnego
  rogu płytki). Nowe UUID przez `Duplicate(False)` (kopia FOOTPRINT() powiela UUID biblioteki → DRC myli elementy).
  U1 obrócony o 90° (piny 37–72 do buforów). Od 2026-12-09 CH0..15 = piny 70, 69, 66, 65, 64, 62, 61, 60, 59, 58,
  57, 56, 55, 54, 52, 50 (malejąco = CH0 u góry, jak na J3; wcześniej 60…38) – w `.qsf`, etykietach U1 i README; obraz FPGA
  (.sof/.pof) przebudowany 2026-12-09 z nowym przypisaniem pinów (70 % LE, setup +6,03 ns, I2C SCL 3:2 od 2026-11-25; we flash płytki ewaluacyjnej jest jeszcze .pof ze starymi pinami). 2026-12-09: strefa GND na całej warstwie In1 (dodana skryptem, nazwa GND_In1; wcześniej usunięta przez użytkownika). 2026-11-25 scalenie z drugim komputerem: PCB = lokalne rozmieszczenie i ścieżki użytkownika + footprinty testera z pozycji zdalnych + nowe J1 + strefa GND In1; zdalne ścieżki (na starym rozmieszczeniu) odrzucone. Odsprzęganie U1 na spodzie.
  Reguły: klasa Default ścieżka 0,3 mm, odstęp 0,2 mm; **wszystkie przelotki 0,45/0,3 mm** (od 2026-12-09, wcześniej
  0,6/0,4); min. tekst 0,6 mm, min. otwór–otwór 0,2 mm, silk_edge_clearance wyłączone (ustawienia użytkownika w
  `.kicad_pro` – nie cofać). U8 (VSSOP 0,5 mm) lokalny odstęp
  0,15 mm na footprincie – `kicad-cli pcb drc` nie wczytuje `.kicad_dru`.
  Przelotki zszywające GND (2026-12-09): 35 szt. w siatce 10 mm (punkty 5, 15 … 75 mm, przesunięte do ±4 mm), oznaczone
  „free”; skrypt pilnował: miedź GND na F/B/In1, poza courtyardami, ≥ 0,35 mm od ścieżek innych sieci (także na In2,
  gdzie pod strefami biegną ścieżki zasilania) i tylko w szerokiej miedzi In2. Bez „free” KiCad przypisuje wolnej
  przelotce sieć strefy z In2.
  Opis górny (2026-12-10): logo IXCOM = footprint `LOGO1` (board only, poza BOM/CPL, rysowany liniami skryptem –
  nie z biblioteki), tekst „SeqGen16  Rev A01” / „2026-12-09” wpisany na stałe (zmieniać ręcznie przy nowej wersji),
  legenda pinów J6, opisy ch0/ch15, OUT, BASE_CLK, SYNC, I2C PU. Tabelki tytułowe arkuszy: rev A01, firma IXCOM.
  Fiduciale (2026-12-10): FID1–FID3 na górze (8,5; 7,5), (67,25; 7,5), (70,5; 72,5), FID4–FID6 na spodzie (7,5; 7,5),
  (69,75; 7,5), (7,5; 72,5) – `Fiducial_1mm_Mask2mm`, board only, poza BOM/CPL (nie ma ich w schemacie).
  Pole `LCSC` footprintów wpisane skryptem z BOM (jak „Update PCB from Schematic”) – parzystość DRC bez ostrzeżeń.
  W pcbnew: `m.SetField('LCSC', ...)`; `PCB_FIELD(m, n, name)` z istniejącym numerem nadpisuje Datasheet/Description.
  **Pliki produkcyjne:** `pcb/seqgen16/out.kicad_jobset` (6 zadań → `pcb/seqgen16/production/`, w `.gitignore`):
  `jlcpcb/seqgen16-gerbers.zip` (Gerber bez X2, rozszerzenia Protel, maska odjęta od opisu, Excellon mm PTH/NPTH
  osobno), `jlcpcb/seqgen16-bom.csv` (kolumna „LCSC Part #” z ukrytego pola `LCSC` symboli – od 2026-12-10,
  dobrane przez jlcsearch.tscircuit.com; goldpiny J2–J6/JP1–JP3 bez numeru; od 2026-12-12 kolumna „Alternative” z pola `Alternative`
  na U1 (wszystkie 10 jednostek): 10M16SAE144C8G – bez numeru LCSC (jlcsearch go nie zna; na stanie było tylko
  10M08SAE144I7G C1521872 i 10M16SCE144C8G, który nie pasuje); FB1 = zamiennik HCB3216KF-601T30; od 2026-12-11 wg użytkownika: C15/C18
  47u/16V w 1210 (C5440143), C16 4,7u w 0805 jak C1 (C1779), FB2/FB3 = Würth 742863160 (pola MPN/Manufacturer,
  brak w LCSC – pole LCSC puste: global sourcing albo części własne), wszystkie 33 Ω z wartością „33”; wszystkie LED D1, D2, D21–D23
  = czerwone Kingbright APT1608SURCK, C5875723 – wartość symbolu = numer części, opisy TX/RX/PWR tylko na płytce),
  `jlcpcb/seqgen16-cpl-all-pos.csv` (nagłówki KiCada) → **po jobsecie uruchomić `python ../tools/jlc_cpl.py`**
  → `jlcpcb/seqgen16-cpl.csv` (Designator, Mid X, Mid Y, Rotation, Layer – do wysłania do JLCPCB; obroty bez
  korekt, sprawdzić w podglądzie montażu JLCPCB; krok „Execute command” w jobsecie nie działał), `docs/seqgen16-schematic.pdf`,
  `docs/seqgen16-copper.pdf` (strona na warstwę miedzi). Uruchamiać **z katalogu `pcb/seqgen16` z bezwzględnymi
  ścieżkami** (`kicad-cli jobset run -f "$PWD\out.kicad_jobset" "$PWD\seqgen16.kicad_pro"`): ścieżki wyjść są
  względne do bieżącego katalogu; `${KIPRJMOD}` w ścieżce wyjścia i względne `-f` wywracają kicad-cli 10 (segfault /
  bad_alloc po pierwszym wyjściu); stdout do /dev/null daje kod 6. Archiwum ZIP nie tworzy katalogu – musi być po
  wyjściu folderu w tym samym katalogu. Podgląd: `kicad-cli pcb render --side top`.
  **Wzorzec układu = arkusz Config (poprawiony ręcznie przez użytkownika):** format A4, notatki u góry, bloki
  funkcjonalne w rzędach, elementy 2-pinowe pionowo, +3V3 symbolem u góry, GND symbolem na dole (osobny symbol przy
  każdym elemencie), krótkie przewody, opisy Ref/Value po prawej. FPGA i Config układał użytkownik – nie ruszać.
  USB, Power, Outputs są rysowane od nowa skryptami `pcb/tools/layouts/layout_*.py` (biblioteka `pcb/tools/sch_build.py`:
  przesuwa części, kasuje wszystkie przewody/etykiety/symbole +3V3/GND i rysuje je według skryptu; dzieli przewody
  w punktach połączeń i dodaje kropki). Uwaga: KiCad odwraca justify pól dla części obróconych o 90/270 – sch_build
  to uwzględnia. `sch_dump.py` wypisuje piny części z sieciami. Skrypty uruchamiać na kopii, potem net_compare.
  Narzędzia w `pcb/tools/`: `sch_labels_to_wires.py` (bliskie punkty tej samej sieci → przewody, router A* po siatce
  1,27 mm, zostawia jedną etykietę/symbol zasilania na grupę, obraca etykiety leżące na przewodach),
  `relayout_outputs.py` (arkusz Outputs: kanał w rzędzie bufor → R → węzeł z etykietą → TVS → szyna GND),
  `net_compare.py` (porównanie netlist po zbiorach pinów). Procedura: netlista przed (`kicad-cli sch export netlist
  --format kicadsexpr`), narzędzie, netlista po, `net_compare.py` musi dać 0 różnic, ERC bez nowych błędów.
  Pozostałe niedoskonałości z generatora: nachodzące teksty pól (np. GND przy JP1/JP2, +3V3 przy OE buforów),
  rozstrzelone rozmieszczenie na Power (sieć EN). ERC (2026-11-25): 0 błędów; 64 wolne piny U1 oznaczone No Connect. Ostrzeżenia `lib_symbol_issues`
  zależą od konfiguracji bibliotek na danym komputerze (kicad-cli bez skonfigurowanych bibliotek zgłasza ich ~260).
  Różne wersje biblioteki KiCad na komputerach: TPS22917DBV ma pin QOD w (10,16; 0) albo (10,16; −2,54) – przy
  „Update symbols from library” U10 i flaga No Connect przeskakują; netlista bez zmian.
  RESET_N (pin 121) obsłużony w FPGA od 2026-11-23 (`reset_ctrl.vhd`). SC (Compact) odrzucony – **potwierdzone
  kompilacją 10M16SCE144C8G 2026-12-12**: Error 16021/16031, brak inicjalizacji pamięci (RAM Nios z `onchip_ram.hex` +
  32 pamięci `seq_channel`). Obejście (firmware w UFM + kopiowanie do RAM) omówione, użytkownik wybrał zostanie przy SA. W `.gitignore`: backupy, `.lck` (zawiera nazwę komputera), `.kicad_prl`.
- FreeCAD **1.1.1**: `C:\Program Files\FreeCAD 1.1\bin` (`freecadcmd.exe` do skryptów, `freecad.exe` do podglądów).
  **Obudowa (2026-12-10, `enclosure/`):** dwie części do druku 3D, 85 × 85 × 21,6 mm, generowane skryptem
  `enclosure/make_enclosure.py` (parametry na początku; FCStd/STEP/STL to wyjścia skryptu – nie edytować ręcznie).
  Podział na wysokości górnej strony PCB, bo kątowe J3/J4/J5/J6 wystają ~6 mm za krawędź: base (dno 2 mm, słupki
  5 mm, PCB z = 7,0…8,6) + lid (11 mm nad PCB, wycięcia w ściankach otwarte od dołu, okno JP3, RESET Ø3 z tulejką,
  otwory LED TX/RX/PWR, grawer). **Bez okna JTAG** (usunięte na prośbę użytkownika – dostęp po zdjęciu
  pokrywy); otwory LED1/LED2 (D22/D23) przywrócone 2026-12-11 na prośbę użytkownika. Mocowanie: **wtopki M3 (heat-set) w słupkach pokrywy Ø8** (otwór Ø4,0 × 8 mm, wymóg użytkownika – druk 3D),
  śruby M3×12 od spodu. Na prośbę użytkownika: grawerowana linia łącząca napisy CH0 i CH15 nad J3 (0,8 mm, pod
  środkiem „CH0”, `LINE_W`/`LINE_GAP`) oraz zaokrąglenie R1,5 górnej krawędzi pokrywy i dolnej krawędzi podstawy
  (`R_EDGE`; krawędzie na styku części ostre, narożniki pionowe R3). Na wierzchu pokrywy **osobne wgłębienia na naklejki
  z opisem pinów przy każdym złączu** (wymóg użytkownika – nie jedno wspólne): OUT/J3 13 × 41, BASE_CLK/J4 13 × 5,6,
  SYNC/J5 13 × 5,5 (X 56…69, na wysokości pinów), PROTO/J6 19 × 12 (przy górnej krawędzi); głębokość 0,5, R1,5,
  lista `STICKERS`. Napis „SeqGen16” 5,5 mm na środku, obrócony o 90° (czytany od dołu, `LABEL_ROT`), bez napisu „USB”, „PROTO” pod wgłębieniem J6, szczeliny
  wentylacyjne skrócone do Y 1…9. Układ: X = x płytki, Y = 80 − y płytki.
  **Pozycje złączy/otworów/LED przepisane ręcznie z `.kicad_pcb`** – przy zmianie rozmieszczenia poprawić skrypt.
  Kontrola kolizji: `kicad-cli pcb export step --subst-models -f -o enclosure\pcb.step ...` (w `.gitignore`), skrypt
  wypisuje objętość części wspólnej (ma być 0). Model STEP z kicad-cli: płytka na stronie (108,5; 65,0)…(188,5; 145,0),
  Y = −y strony, z = 0 na spodzie PCB. Modele 3D (2026-12-10): U1 = model LQFP-144 z biblioteki KiCad (EQFP-144
  nie ma modelu; ten sam korpus i piny), X1 = Abracon ASV 7×5 (SG8002CA nie ma modelu), oba przypisane tylko na
  płytce – „Update footprints from library” je usunie; U9 = własny uproszczony model 3×3×1,95 mm
  `pcb/seqgen16/seqgen16.3dshapes/TI_RDS0009A_QFN-FCMOD-9_3x3mm.wrl` (+ `.step` dla eksportu STEP, z FreeCAD),
  wpisany też w footprint biblioteki projektu. FreeCAD zapisuje `*.FCBak` (w `.gitignore`).
  Podgląd: FCStd zapisany z `freecadcmd` nie ma danych GUI – do zrzutów ekranu wczytywać STEP-y w `freecad.exe`
  (skrypt z `QTimer`, `ActiveView.saveImage`). Nie wydrukowano / nie przymierzono.
  **Światłowody LED (2026-12-11):** osobna część `lightpipes` (pręty Ø2,2 z końcówką Ø1,9 w otworze Ø2 pokrywy, dół
  0,3 mm nad LED 0603) + w pokrywie osłony Ø3,4 / otwór Ø2,4 do 0,4 mm nad diodą (TX/RX wspólny blok, ścianka 0,5 mm).
  LED1/LED2 (D22 (7,1; 52,6), D23 (7,1; 57,1) – D23 przesunięta przez użytkownika 2026-12-11, wcześniej 1,9 mm od
  D22 i płaskie światłowody): takie same okrągłe pręty w `LED_HOLES`, osobne osłony, opisy LED1/LED2.
  Pliki `seqgen16_case_lightpipes.step/.stl`; kolizje z modelem płytki: 0.
  **Wkładki (2026-12-11):** napis „SeqGen16” (7,5 mm, środek X 33 / Y 35,5) i logo IXCOM (linie z footprintu LOGO1
  przepisane do `LOGO_LINES/ARCS/CIRCLES`, ×2,8, min. linia 1 mm, X 47,5) – kieszenie 1 mm w pokrywie, część `inlays`
  mniejsza o `INLAY_CLEAR` 0,1 mm/stronę. Technika: kontury liter jako łamane (`poly=True`, offset 2D stabilny),
  kreski logo budowane od razu jako bryły i łączone w 3D, wszystkie kieszenie jednym `cut` (inaczej FreeCAD liczył
  > 10 min / wysypywał się na `makeOffset2D`). Generowanie ~1,5 min.
  **STL = pozycja do druku** (2026-12-21, `print_pose`): Z = 0, lid i inlays obrócone wierzchem do stołu; STEP/FCStd w pozycji
  montażowej. Wcześniej STL pokrywy był w pozycji montażowej i Orca zgłaszała „floating regions” (osłony LED, tulejka RESET).
  Podstawa miała to samo ostrzeżenie: słupek Ø7 wokół pogłębienia Ø6,5 = ścianka 0,25 mm (niedrukowalna) → stopa
  `FOOT_D` 9,6 / `FOOT_H` 4,4. Ścianki < 0,4 mm Orca pomija – unikać. Sprawdzenie z CLI: `orca-slicer --slice 0 --debug 3
  --datadir <tmp> --load-settings "maszyna;proces" --load-filaments ...` na kopiach profili użytkownika (dopisać `type`,
  `version`, `from: system`, `compatible_printers`), ostrzeżenia w logu `slicing warnings`.
- Toolchain RISC-V (RiscFree): `C:\altera_lite\25.1std\riscfree\toolchain\riscv32-unknown-elf\bin` – `fw/build.ps1` go znajduje.
- Licencja Questa: plik `*License*.dat` w `C:\altera_lite` (`sim/run_sim.ps1` szuka go sam, sprawdza że plik
  zawiera linie INCREMENT/FEATURE). Zmienna użytkownika `SALT_LICENSE_SERVER` mogła wskazywać stary pusty plik.
  **Nie wpisuj numeru licencji ani ścieżek z nazwą użytkownika do plików w repo** (repo jest publiczne).
- Python 3.13 + pyserial; brak PIL. Git for Windows (jego `ssh`, `ssh-keyscan`, `pdftotext` w `C:\Program Files\Git\...`).
- Programator: USB-Blaster na JTAG J10 (`quartus_pgm -c "USB-Blaster [USB-0]" -m jtag -o "p;output_files\seqgen16.sof"`).
- Schemat płytki (źródło pinów J8): `Altera_10M08S_E144_eval_schematic_REV_1_0.pdf` w dokumentach użytkownika
  (`Documents\AlteraProj\max10_10m08sae144_fpga_22.1std\`), arkusz 6.
- GitHub: `https://github.com/drxcom13/seqgen16` (push przez HTTPS, logowanie przez Git Credential Manager w
  przeglądarce – w nieinteraktywnej powłoce `git push` może wymagać uruchomienia w terminalu użytkownika).
  Klucz SSH użytkownika nie jest dodany do GitHuba.

## Pułapki (sprawdzone w praktyce)

- **Quartus: limit 260 znaków ścieżki** – generowane pliki `nios_sys/synthesis/submodules/...` są długie.
  Projekt trzymaj w krótkiej ścieżce. Nie generuj w katalogach typu AppData/Temp z długimi nazwami.
- **Quartus w folderze OneDrive** (`...\OneDrive\Projekty pc\seqgen16`): `quartus_sh --flow compile` kończy się
  `Error (297009): Can't open project -- you do not have permission to write ... database directory`, choć
  qsys-generate działa. Obejście (2026-11-22): skopiuj `quartus/` (z wygenerowanym `nios_sys/`) do krótkiej ścieżki
  poza OneDrive, np. `C:\PROJ\sg16_build\quartus`, tam `quartus_sh --flow compile seqgen16`, potem usuń kopię.
- **PowerShell 5.1**: `$ErrorActionPreference = "Stop"` + narzędzia Quartusa piszące info na stderr = fałszywy błąd.
  Skrypty używają `Continue` i sprawdzają `$LASTEXITCODE`.
- PowerShell: przecinek w argumencie (`-Wl,--gc-sections`) dzieli go na tablicę – trzeba cytować.
  `@(...)` przy wyniku z jednym elementem, inaczej `[0]` zwraca pierwszy znak stringa.
- PowerShell: polskie cudzysłowy „ ” są traktowane jak cudzysłowy – edytując pliki z nimi używaj narzędzia Edit,
  nie `.Replace()` w skrypcie PowerShell.
- `qsys-script` ma stary Tcl: zamiast `$a eq "b"` używaj `[string equal $a b]`.
- MAX 10, 3.3-V LVCMOS: `CURRENT_STRENGTH_NEW 8MA` nie jest dozwolone (Fitter error).
- Questa w testbenchu: sprawdzanie „ten sam moment” przez `'last_event = 0 ns` daje fałszywe błędy (delty z
  przypisań portów). Testbench zapisuje czasy zboczy (`t_ch5`, `t_bclk`, `t_sync`) i porównuje czasy symulacji.
- Tkinter: wywołania UI z wątku roboczego idą przez kolejkę (`App._ui` / `_pump`) – nie wołaj Tk z wątków.
- `App.load_project()` ustawia `cur = -1`, żeby pola starego kanału nie nadpisały nowego projektu.

## Weryfikacja – jak uruchomić

```powershell
cd pc ; python -m unittest test_seqgen test_firmware -v   # 52 testy (28 + 24); test_firmware wymaga fw/build/fw.bin
.\sim\run_sim.ps1                                          # Questa, oczekiwane "TEST PASSED"
.\fw\build.ps1 [-UpdateSof]                                # firmware -> quartus\onchip_ram.hex (+ obraz FPGA)
.\quartus\build_fpga.ps1                                   # Platform Designer + pełna kompilacja (~3 min)
.\quartus\build_fpga.ps1 -Device 10M16SAE144C8G           # zamiennik U1 -> rewizja seqgen16_10m16sae144c8g
```

- **Inny układ niż 10M08SAE144C8G** (2026-12-12): `build_fpga.ps1 -Device` tworzy rewizję `seqgen16_<układ>.qsf`
  (kopia `seqgen16.qsf` z inną linią DEVICE, w `.gitignore`) i kompiluje `-c <rewizja>` → osobne `db` i
  `output_files\seqgen16_<układ>.sof/.pof`. `nios_sys` zawsze generowany dla 10M08 (HDL wspólny dla MAX 10).
  Quartus dopisuje rewizję do `seqgen16.qpf` – oba skrypty przywracają ten plik. `fw\build.ps1 -UpdateSof`
  aktualizuje wszystkie rewizje z istniejącym `.sof`. Wynik 10M16: 35 % LE, M9K 52/61, setup +6,725 ns.
  Pinów i `.qsf` nie zmieniaj osobno dla 10M16 – zmiany tylko w `seqgen16.qsf`.

- `pc/emulator.py` – model zachowania płytki w Pythonie (port „EMU” w GUI/CLI).
- `pc/fw_sim.py` – symulator RV32I wykonujący **prawdziwy** `fw/build/fw.bin` z modelami UART i rejestrów
  `seq_gen16`. `test_firmware.py` puszcza te same scenariusze co na emulatorze. Przy zmianie rejestrów/protokołu
  aktualizuj **wszystkie trzy**: VHDL, `fw/main.c` + `fw/hw.h`, `emulator.py` + `fw_sim.py` (+ `PROTOCOL.md`).
- Testy GUI były robione skryptami spoza repo (sterowanie `App` + zrzut ekranu przez System.Drawing). Zrzuty do
  README: `docs/gui_main.png`, `docs/gui_editor.png`.

## Notatka dla drugiej sesji (drugi komputer) – 2026-12-11

Użytkownik pracuje na dwóch komputerach z osobnymi sesjami Claude Code. Na początku pracy zrób `git pull`.
Ta sesja przejrzała zmiany z drugiego komputera do `9a88421` (PCB rev A01, nowe piny FPGA, I2C 3:2, obudowa, JLCPCB):
ERC 0 błędów, DRC z parzystością 0 niepołączonych / 0 różnic (+ 4 zaakceptowane `starved_thermal`), piny `.qsf`
zgodne z etykietami U1, 3 testbenche VHDL i 52 testy PC przechodzą, FPGA 70 % LE / M9K 42/42 / setup +6,03 ns.
Potem dodała (commity `dc77b60`, `a6060b3`, `765d623`):

- **Firmware:** domyślny `pt_div` 124 → **99** (I2C 100 kHz po starcie, zgodnie z `proto_io` i emulatorem po zmianie
  taktowania 3:2); `onchip_ram.hex` przebudowany, obraz FPGA zaktualizowany `fw/build.ps1 -UpdateSof` (lokalnie).
- **Obudowa – światłowody LED** TX/RX/PWR (część `lightpipes`, osłony w pokrywie) – szczegóły w sekcji obudowy wyżej
  i w `enclosure/README.md`.
- **Obudowa – wkładki w drugim kolorze:** napis „SeqGen16” (7,5 mm, wcześniej grawer 5,5 mm) i logo IXCOM (z LOGO1,
  ×2,8) jako kieszenie 1 mm + część `inlays` z luzem 0,1 mm/stronę. Podglądy w `enclosure/` odświeżone.
  Przy zmianach skryptu: kieszenie wycinać jednym `cut`, nie używać `makeOffset2D` na krzywych liter ani na
  pojedynczych odcinkach (wysypuje się / liczy > 10 min).
- Nic z tego nie wydrukowane ani nie sprawdzone na sprzęcie; we flash płytki ewaluacyjnej nadal stary `.pof`.

Uwagi do pracy równoległej:
- **U10 (TPS22917DBV), pin QOD:** biblioteki KiCad na obu komputerach się różnią (QOD w y = 0 albo −2,54) –
  „Update symbols from library” przestawia symbol i flagę No Connect. Netlista ta sama; nie commituj tej zmiany
  bez potrzeby albo ujednolić wersję KiCada.
- `kicad-cli` i KiCad zmieniają `seqgen16.kicad_pro` – cofaj, jeśli to jedyna zmiana (ustawienia reguł użytkownika
  w `.kicad_pro` zostawić).
- Pliki obudowy (STEP/STL/FCStd) są wyjściem skryptu – po zmianie `make_enclosure.py` wygenerować je ponownie
  (`freecadcmd enclosure\make_enclosure.py`, ~1,5 min, z `enclosure/pcb.step` sprawdza kolizje) i commitować razem.
- Autor commitów: na drugim komputerze `git config user.email` jest inny niż na tym – jeśli to niezamierzone,
  ustawić ten sam adres.

## Stan na koniec ostatniej sesji

**PCB (2026-12-11, commit 7bc243a): wersja do produkcji (rev A01), pliki JLCPCB wygenerowane 2026-12-11.**
Poprawki użytkownika (2026-12-10): przelotki GND w padach LDO U11–U13, C2 przy pinie 20 FT232, C44 na spodzie pod X1,
szersze ścieżki GND, odstęp strefy GND_OUT 0,4 mm, 5 obszarów keepout (bez wylewek) pod J2, J3, J4/J5, J6.
Dodane: 6 fiduciali, numery LCSC (schematy + pole na footprintach), CPL dla JLCPCB (`jlc_cpl.py`), modele 3D wszystkich
montowanych elementów. Zmiany części 2026-12-11 (wg użytkownika): C15/C18 47u/16V 1210 (C19–C22 przesunięte o 0,6 mm
w prawo, C15 z przelotką GND pod padem), C16 0805, FB2/FB3 Würth 742863160 (bez numeru LCSC), 33 Ω z wartością „33”,
wszystkie LED czerwone APT1608SURCK; LED2 (D23, z R31) przesunięta przez użytkownika na y 57,1 (4,5 mm od D22).
DRC z parzystością schematu: 0 błędów, 0 niepołączonych, 0 różnic; zostają 4 `starved_thermal` (C4 pad 2, Q2 pad 2,
U2 pad 7, J2 pad 2 – każdy pad ma inne połączenie z GND, akceptowane). ERC: tylko `lib_symbol_mismatch` U10.
Pliki produkcyjne (w `.gitignore`): gerbery 13 plików, BOM 47 pozycji / 229 elementów, CPL 229 (169 góra, 60 spód);
bez numeru LCSC: FB2/FB3 (Global Sourcing albo części własne), J2–J6, JP1–JP3 (do ręcznego lutowania). W
`production/jlcpcb/` leży też `seqgen16-bom.xlsx` użytkownika – nie ruszać. Rendery do README: `docs/pcb_top.png`,
`docs/pcb_bottom.png`, `docs/pcb_3d.png` (`kicad-cli pcb render`, 3D: `--rotate "-40,0,25" --zoom 0.9 --floor`) –
odświeżyć po zmianach płytki; po przesunięciu złączy/LED/RESET poprawić też pozycje w `enclosure/make_enclosure.py`.
Przed zamówieniem: sprawdzić u producenta przelotki 0,45/0,3 (pierścień 0,075 mm) i tekst 0,6 mm; obroty w podglądzie
montażu JLCPCB; dostępność w LCSC – U1 (C17527731) nie było na stanie, U9 TPSM828302 (C34844058) tylko pojedyncze sztuki.
Przelotka GND pod „Rev A01” (x 24,25, y 75,5) i data „2026-12-09” na opisie – użytkownik zdecydował zostawić.
DRC sprawdzać na kopii po `ZONE_FILLER(b).Fill(b.Zones())` – zapisany plik ma nieaktualne wypełnienia i daje
fałszywe błędy stref.

Kompilacja FPGA z testerem (2026-11-25): 69 % LE, **M9K 42/42 (100 %)**, setup +7,747 ns, hold +0,286 ns.
Żeby się zmieścić: RAM Nios 16 → **12 KB** (`create_system.tcl`, `link.ld`, `hw.h`, `mkhex`, `fw_sim.py`); firmware
6,3 KB + stos. Próby `ramstyle`/shared variable w `seq_channel` nie pomogły (shared variable = pamięć w logice,
44 tys. LE) – `seq_channel.vhd` bez zmian. Brak wolnych M9K: podsłuch z buforem / slave wymagają zwolnienia pamięci
(np. RAM Nios 8 KB albo krótsze kolejki).
Zrobione i zweryfikowane: firmware 2.3, 52 testy PC,
symulacja VHDL (3 testbenche, w tym `tb_proto_io`: SPI tryb 0/3 z opóźnieniem MISO 30 ns, I2C z EEPROM i rozciąganiem
SCL, UART 3 Mbd / 115200, HOLD, PVCC) TEST PASSED, czysty klon z GitHuba buduje się i przechodzi testy.
Tester protokołów: etap 1 (master) gotowy, niesprawdzony na sprzęcie; etapy 2 (slave) i 3 (podsłuch) do zrobienia.

**Obudowa (2026-12-10, commity 7d65189 … a75d3ae):** projekt w `enclosure/` (opis w sekcji Środowisko i `enclosure/README.md`),
sprawdzony z modelem 3D płytki (0 kolizji), niewydrukowany.

**Otwarte / do zrobienia:**
0. **2026-11-22: do flash płytki ewaluacyjnej wgrany `.pof` z pinoutem WŁASNEJ płytki** (commit 20b6f6f) –
   UART na Arduino D12/D13 (piny 69/70, który jest który – sprawdzić), CH0–15/SYNC/BASE_CLK na J8. Programowanie
   i weryfikacja OK. **`ping` przez COM12 (konwerter CH343) działa** – fw 2.1, 16 kanałów, start z flash OK.
   Upload `examples/demo_16ch.json` OK. **Użytkownik potwierdził: aplikacja działa z płytką.**
   pyserial doinstalowany (Python 3.13 ze Sklepu MS).
1. ~~Test na sprzęcie~~ – zrobiony 2026-11-22 (pkt 0). Poniżej pierwotny opis, dla historii.
   Płytka była raz zaprogramowana (.sof, przed poprawką BASE_CLK).
   Brakowało konwertera USB-UART (na PC tylko porty Bluetooth COM7/COM8). Kolejność: wgrać aktualny `.sof`,
   podłączyć USB-UART (TX→D0, RX→D1, GND), `seqgen_cli.py ports`, `ping`, upload `examples/demo_16ch.json`,
   start, sprawdzić oscyloskopem; potem ewentualnie `.pof` do flash (trwałe – zapytaj użytkownika).
2. ~~J8 pin 7 / 9~~ – nieaktualne: piny przeniesione pod własną płytkę (2026-11-22). Test na płytce ewaluacyjnej
   wymaga przywrócenia starego przypisania z commita 22c6dcf.
3. Pin zegara 27 i LED-y 132–141 – z user guide / projektu społeczności; potwierdzi pierwsze uruchomienie (D1 miga).
4. Możliwe rozszerzenia omawiane z użytkownikiem: krok poniżej 1 µs (licznik w taktach 50 MHz, 26-bit, ewentualnie
   PLL) – nie zrobione; opis repozytorium na GitHubie ma literówki („sequance”, „base on”) – ustawia go użytkownik.
