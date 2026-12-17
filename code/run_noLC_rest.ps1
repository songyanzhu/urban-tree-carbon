# Standalone runner (survives Claude app restart): resume noLC predict, then summary and compare.
Set-Location D:\publications\urban_sust\code\v4
$log = "D:\publications\urban_sust\data\v4\analysis\noLC\run_rest.log"
"start $(Get-Date)" | Out-File $log -Encoding utf8
foreach ($step in @("predict", "summary", "compare")) {
    "== $step $(Get-Date)" | Out-File $log -Append -Encoding utf8
    & C:\ProgramData\anaconda3\python.exe 14_noLC_sensitivity.py $step *>> $log
    "== $step exit $LASTEXITCODE $(Get-Date)" | Out-File $log -Append -Encoding utf8
}
"ALL DONE $(Get-Date)" | Out-File $log -Append -Encoding utf8
