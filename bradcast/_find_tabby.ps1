"=== scheduled tasks (tabby/serve/relay/ollama) ==="
Get-ScheduledTask | Where-Object { $_.TaskName -match "tabby|serve|relay|ollama|llm" } | Select-Object TaskName,State | Format-Table -Auto
"=== start .bat/.cmd under sshuser (depth 2) ==="
Get-ChildItem -Path C:\Users\sshuser -Recurse -Depth 2 -Include *.bat,*.cmd -ErrorAction SilentlyContinue | Where-Object { $_.Name -match "tabby|serve|start|relay|run" } | Select-Object -ExpandProperty FullName
"=== tabbyAPI-ish folders ==="
Get-ChildItem -Path C:\Users\sshuser -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -match "tabby|exllama|text-gen" } | Select-Object -ExpandProperty FullName
