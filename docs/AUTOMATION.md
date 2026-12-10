# Execução contínua e hooks

A janela sincroniza a cada 15 minutos e depois das edições. Fechá-la encerra os
lembretes locais. Para sincronização sem janela, use `lembra daemon`. O daemon
sincroniza Google e envia hooks opcionais; ele não cria notificações gráficas.
Use **GUI ou daemon**, não ambos para o mesmo perfil ao mesmo tempo.

## systemd de usuário (Arch/Linux)

Copie `packaging/lembra.service` para `~/.config/systemd/user/`, ajuste ExecStart
para o caminho absoluto da sua venv, faça uma primeira conexão OAuth pela interface
na mesma conta local e habilite:

```sh
systemctl --user daemon-reload
systemctl --user enable --now lembra.service
journalctl --user -u lembra.service
```

O serviço exige cofre desbloqueado e sessão de usuário; não prometa acesso ao cofre
em uma sessão sem login. Computador desligado/suspenso não executa tarefas. O
Google continua responsável pelos eventos que já foram sincronizados.

Windows: `lembra autostart enable` inicia `daemon --notify` ao entrar na conta, sem
administrador e sem janela, com toast nativo para os aniversariantes do dia. Detalhes
em [WINDOWS.md](WINDOWS.md). Para só sincronizar em horários fixos, o Agendador de
Tarefas pode chamar `pythonw.exe -m lembra daemon --once`.
macOS: use LaunchAgent da sua conta. FreeBSD: use supervisor de sessão ou cron
chamando `lembra sync`. Esses dois mecanismos precisam de configuração e testes
locais; não há instalador de serviços para eles nesta versão.

## Webhook de aniversariantes do dia

```sh
export LEMBRA_WEBHOOK_URL='https://seu-dominio.example/hooks/aniversarios'
export LEMBRA_WEBHOOK_SECRET='defina-um-segredo-aleatorio-longo'
lembra daemon --hook
```

O exemplo de domínio não é um serviço ativo. O hook envia nome e data de ocorrência
somente ao endpoint que você configurar. Não há telemetria padrão.

JSON: `{"event":"birthday.reminder","id":"UUID:AAAA-MM-DD","name":"Nome","date":"AAAA-MM-DD"}`.
Cabeçalhos: `X-Lembra-Signature: sha256=HEX` (HMAC-SHA256 do corpo bruto UTF-8) e
`Idempotency-Key: UUID:AAAA-MM-DD`. Valide HMAC em tempo constante no receptor e
registre a chave para impedir execução repetida/replay. Responda 2xx após aceitar.

HTTPS obrigatório, timeout de 15 segundos e nenhum redirecionamento. Falhas liberam
a tentativa para o próximo ciclo. Uma queda do processo após reservar a entrega
pode perder um lembrete local; uma resposta perdida de hook pode gerar reenvio.
Não há garantia de exactly-once: o receptor deve deduplicar. Sem recuperação de
aniversários de dias anteriores em que o computador permaneceu desligado.

