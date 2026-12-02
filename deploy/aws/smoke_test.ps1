# Run on YOUR laptop (PowerShell):   .\smoke_test.ps1 -Ip 13.xxx.xxx.xxx
param([Parameter(Mandatory=$true)][string]$Ip)
Write-Host "Health:"; Invoke-RestMethod "http://$Ip/health"
$body = @{ person_age=28; person_income=45000; person_emp_length=3; person_home_ownership="RENT"; loan_intent="PERSONAL";
           loan_grade="C"; loan_amnt=12000; loan_int_rate=13.5; cb_person_default_on_file="N"; cb_person_cred_hist_length=4 } | ConvertTo-Json
Write-Host "Score:"; Invoke-RestMethod -Uri "http://$Ip/score" -Method Post -ContentType "application/json" -Body $body | ConvertTo-Json -Depth 5
