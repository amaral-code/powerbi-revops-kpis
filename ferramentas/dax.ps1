param([string]$ArquivoDax)
# Roda uma consulta DAX no modelo aberto no Power BI Desktop e imprime as linhas em JSON.
$ErrorActionPreference = 'Stop'
# saída em UTF-8: com o padrão do console, "Mês" e "Calibração" chegam embaralhados ao Python
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$bin = Join-Path (Get-AppxPackage -Name Microsoft.MicrosoftPowerBIDesktop).InstallLocation 'bin'
# o Power BI Desktop traz o cliente ADOMD; LoadFrom em vez de Add-Type: Add-Type tenta carregar todos os tipos e falha
$null = [Reflection.Assembly]::LoadFrom((Join-Path $bin 'Microsoft.PowerBI.AdomdClient.dll'))
$porta = (Get-NetTCPConnection -State Listen | Where-Object { (Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName -eq 'msmdsrv' } | Select-Object -First 1).LocalPort
$con = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$porta")
$con.Open()
$cmd = $con.CreateCommand()
$cmd.CommandText = [IO.File]::ReadAllText($ArquivoDax, [Text.Encoding]::UTF8)
$r = $cmd.ExecuteReader()
$linhas = @()
while ($r.Read()) {
    $o = [ordered]@{}
    for ($i = 0; $i -lt $r.FieldCount; $i++) {
        $v = $r.GetValue($i)
        # data vai como texto ISO: o ConvertTo-Json do PowerShell 5 escreve /Date(...)/ em UTC e desloca o fuso
        if ($v -is [datetime]) { $v = $v.ToString('yyyy-MM-dd') }
        if ($v -is [DBNull]) { $v = $null }
        $o[$r.GetName($i)] = $v
    }
    $linhas += [pscustomobject]$o
}
$r.Close(); $con.Close()
$linhas | ConvertTo-Json -Depth 3 -Compress
