$ErrorActionPreference='Stop'
Set-Location (Join-Path $PSScriptRoot '..')
New-Item -ItemType Directory -Force .runtime | Out-Null
function Get-Asset($uri,$name,$sha) {
 $file=Join-Path '.runtime' $name
 if ((Test-Path $file) -and (Get-FileHash $file).Hash -eq $sha) {return}
 $stage="$file.partial"
 & curl.exe -fLsS --retry 2 $uri -o $stage
 if ($LASTEXITCODE -or (Get-FileHash $stage).Hash -ne $sha) {throw "Download or checksum failed for $name"}
 Move-Item -LiteralPath $stage -Destination $file -Force
}
Get-Asset 'https://github.com/forlilab/AutoDock-Vina/releases/download/v1.2.7/vina_1.2.7_win.exe' 'vina.exe' 'E0C4B2715E0C1A74F6E92D0F3BE0328AC97542EAFBC111E6B1EFAD897A73CCE5'
Get-Asset 'https://github.com/rdk/p2rank/releases/download/2.5.1/p2rank_2.5.1.tar.gz' 'p2rank.tar.gz' 'D243F2D9036AC053FEFB9407B5FE1C85F4FE077C519FD975AC585E995FEAB274'
if (!(Test-Path '.runtime/p2rank_2.5.1/bin/p2rank.jar')) {tar -xzf .runtime/p2rank.tar.gz -C .runtime; if ($LASTEXITCODE) {throw 'P2Rank extraction failed'}}
Get-Asset 'https://github.com/adoptium/temurin17-binaries/releases/download/jdk-17.0.21.1%2B2/OpenJDK17U-jre_x64_windows_hotspot_17.0.21.1_2.zip' 'java.zip' '739D8F2FD286DC2736D55CC8C9260980BAEFD275AD48CDA242335BB0F08E0795'
if (!(Test-Path '.runtime/java/*/bin/java.exe')) {Expand-Archive .runtime/java.zip .runtime/java -Force}
Get-Asset 'https://zenodo.org/records/8183747/files/crossdocked_fullatom_cond.ckpt' 'crossdocked_fullatom_cond.ckpt' '07F86764BF569AAFBC40A9C15FC02DE8E2550437DD0F17F657EAB3ABE66C372C'
Get-Asset 'https://raw.githubusercontent.com/reymond-group/RAscore/cb77db503ee5cbf0e8bb8963df6e5b76b3a94f06/RAscore/models/XGB_chembl_ecfp_counts/model.pkl' 'RAscore.pkl' '7CA8461207E76DED1224F393E7BDB21973B5C6CAECE2A4E550E6396EFE2CF9F7'
$revision='5d0d38d16c8932a0339fd2ce3f67ade98bbdff27'
if (!(Test-Path '.runtime/DiffSBDD/.git')) {
 git clone https://github.com/arneschneuing/DiffSBDD.git .runtime/DiffSBDD
 if ($LASTEXITCODE) {throw 'DiffSBDD checkout failed'}
 git -C .runtime/DiffSBDD checkout --detach $revision
 if ($LASTEXITCODE) {throw 'DiffSBDD revision unavailable'}
}
if ((git -C .runtime/DiffSBDD rev-parse HEAD) -ne $revision) {throw "Existing DiffSBDD checkout differs from $revision"}
