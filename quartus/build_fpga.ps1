# Pelna budowa FPGA: system Platform Designer -> HDL -> kompilacja Quartus
#   .\build_fpga.ps1                          (Nios V/c, 10M08SAE144C8G, domyslnie)
#   .\build_fpga.ps1 -Cpu niosv_m             (z debugerem JTAG, ~96 % LE)
#   .\build_fpga.ps1 -Device 10M16SAE144C8G   (zamiennik U1 - ta sama obudowa E144 i piny)
#   .\build_fpga.ps1 -Program                 (dodatkowo wgraj .sof przez USB-Blaster)
# Uklad inny niz domyslny = osobna rewizja Quartusa seqgen16_<uklad> (plik .qsf tworzony
# z seqgen16.qsf, rozni sie tylko linia DEVICE) -> output_files\seqgen16_<uklad>.sof/.pof.
# Obraz zbudowany dla 10M08 nie zaprogramuje 10M16 i odwrotnie.
# UWAGA: Quartus wymaga sciezek < 260 znakow - trzymaj projekt np. w C:\proj\seqgen16
param(
    [ValidateSet("niosv_c", "niosv_m")] [string]$Cpu = "niosv_c",
    [ValidateSet("10M08SAE144C8G", "10M08SAE144I7G", "10M16SAE144C8G", "10M16SAE144I7G")]
    [string]$Device = "10M08SAE144C8G",
    [switch]$Program,
    [string]$Quartus = "C:\altera_lite\25.1std"
)
$ErrorActionPreference = "Continue"   # narzedzia Quartus pisza info na stderr; bledy sprawdzamy przez $LASTEXITCODE
Set-Location $PSScriptRoot
$qb = "$Quartus\quartus"

if ((Get-Location).Path.Length -gt 120) {
    Write-Warning "Sciezka projektu jest dluga ($((Get-Location).Path.Length) zn.) - generowane pliki moga przekroczyc limit 260 znakow."
}

if (-not (Test-Path onchip_ram.hex)) {
    Write-Warning "Brak onchip_ram.hex - zbuduj firmware (..\fw\build.ps1). Tworze pusty plik."
    python ..\fw\mkhex.py NUL onchip_ram.hex 12288 2>$null
}

# Rewizja: domyslna (seqgen16.qsf) albo pochodna z innym ukladem
$base = (Select-String -Path seqgen16.qsf -Pattern '^set_global_assignment -name DEVICE (\S+)').Matches[0].Groups[1].Value
if ($Device -eq $base) {
    $rev = "seqgen16"
} else {
    $rev = "seqgen16_" + $Device.ToLower()
    $qsf = @("# WYGENEROWANE przez build_fpga.ps1 z seqgen16.qsf - nie edytowac (zmiany wprowadzaj w seqgen16.qsf)")
    $qsf += Get-Content seqgen16.qsf | ForEach-Object {
        if ($_ -match '^set_global_assignment -name DEVICE ') { "set_global_assignment -name DEVICE $Device" } else { $_ }
    }
    Set-Content -Path "$rev.qsf" -Value $qsf -Encoding ascii
}

# System Nios generowany zawsze dla ukladu domyslnego - HDL jest wspolny dla calej rodziny MAX 10
& "$qb\sopc_builder\bin\qsys-script.exe" --script=create_system.tcl --cmd="set CPU $Cpu"
if ($LASTEXITCODE) { throw "qsys-script nieudany" }
& "$qb\sopc_builder\bin\qsys-generate.exe" nios_sys.qsys --synthesis=VHDL --part=$base
if ($LASTEXITCODE) { throw "qsys-generate nieudany" }
# Quartus dopisuje rewizje do seqgen16.qpf (plik w repo) - przywracamy go; -c dziala i bez wpisu
$qpf = Get-Content seqgen16.qpf -Raw
& "$qb\bin64\quartus_sh.exe" --flow compile seqgen16 -c $rev
$rc = $LASTEXITCODE
[IO.File]::WriteAllText("$PWD\seqgen16.qpf", $qpf)
if ($rc) { throw "kompilacja Quartus nieudana" }
Get-Content "output_files\$rev.fit.summary"

if ($Program) {
    & "$qb\bin64\quartus_pgm.exe" -m jtag -o "p;output_files\$rev.sof"
}
