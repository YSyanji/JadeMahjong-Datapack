$ErrorActionPreference = 'Stop'
& python build.py
if ($LASTEXITCODE) {exit 1}
& java '-DbundlerMainClass=net.minecraft.gametest.Main' -Xmx1G -jar server.jar --packs testpacks --tests jade:check --universe jade-test > test.log
if ($LASTEXITCODE) {exit 1}
$log=Get-Content logs/latest.log -Raw
foreach ($flag in 'MODELS','DEALT','FACES','SCALE','PREVIEW','DIALOG','FINISHED','REVEALED','CONSERVED','MELDS','CLEAN','PREVIEW_WAIT','FURITEN','PASS','NO_YAKU','MENZEN','PINFU','PAIRS','FIFTH','RESET','LOCK','STRICT','VALID_RON','BLOCK_RON','ONLY_DRAW','LACK','NO_CHI','MODE1','MODE2','MODE3') {
    if ($log -notmatch "JADE_$flag") {throw "Missing test marker JADE_$flag"}
}
if ($log -match '/ERROR|execution stopped due to limit') {throw 'Server errors in logs/latest.log'}
Select-String -Path logs/latest.log -Pattern 'JADE_'
