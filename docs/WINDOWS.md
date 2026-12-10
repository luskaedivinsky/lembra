# Lembra no Windows 11

Alvo desta versão: **Windows 11 26H2** (x64 e arm64). O 26H2 é distribuído como
pacote de habilitação sobre a mesma base de manutenção do 24H2 e do 25H2, então o
que funciona nessas versões deve funcionar nele. Windows 10 não é alvo, embora o
núcleo não use nada exclusivo do 11.

Há dois jeitos de usar, e eles se complementam:

| Modo | O que precisa | O que entrega |
|---|---|---|
| Terminal + lembretes em segundo plano | Python 3.12+ de python.org ou `winget` | Cadastro pelo terminal, toast nativo do Windows sem janela aberta, Google, ICS e backup |
| Interface gráfica GTK4 | MSYS2 UCRT64 | A janela completa, com toast nativo enquanto está aberta |

## 1. Terminal e lembretes (sem GTK)

No PowerShell ou no Terminal do Windows:

```powershell
winget install --id Python.Python.3.15 -e
git clone https://github.com/luskaedivinsky/lembra.git
cd lembra
py -m venv .venv
.venv\Scripts\python -m pip install ".[google]"
.venv\Scripts\lembra add "Maria" 15/08
.venv\Scripts\lembra list
.venv\Scripts\lembra notify-test
.venv\Scripts\lembra autostart enable
```

`notify-test` mostra um toast de teste. Se ele não aparecer, confira em
**Configurações → Sistema → Notificações** se as notificações estão ligadas,
se o modo Não incomodar está desligado e se "Lembra" não foi silenciado.

`autostart enable` grava uma entrada em
`HKCU\Software\Microsoft\Windows\CurrentVersion\Run` para iniciar
`pythonw.exe -m lembra --db <perfil> daemon --notify` quando você entra na conta.
Não precisa de administrador e não abre janela. O processo verifica a virada do
dia a cada minuto, mostra um toast por aniversariante (no máximo um por dia, mesmo
com a interface aberta ao mesmo tempo) e sincroniza o Google no intervalo do daemon.
Ele aparece em **Gerenciador de Tarefas → Aplicativos de inicialização**, onde
também pode ser desativado. Registro sem console fica em `daemon.log`, ao lado do
banco, sem nomes nem tokens.

```powershell
.venv\Scripts\lembra autostart status
.venv\Scripts\lembra autostart disable
```

Se você mover a pasta da venv, rode `autostart enable` de novo para atualizar o
caminho. Computador suspenso ou desligado não recebe toast; os lembretes do Google
continuam valendo depois da sincronização.

## 2. Interface gráfica (MSYS2 UCRT64)

Instale o [MSYS2](https://www.msys2.org/) e abra o terminal **UCRT64**:

```sh
pacman -Syu
pacman -S mingw-w64-ucrt-x86_64-python mingw-w64-ucrt-x86_64-python-pip \
  mingw-w64-ucrt-x86_64-python-gobject mingw-w64-ucrt-x86_64-gtk4 \
  mingw-w64-ucrt-x86_64-libadwaita mingw-w64-ucrt-x86_64-python-cryptography git
git clone https://github.com/luskaedivinsky/lembra.git
cd lembra
python -m venv --system-site-packages .venv
.venv/bin/python -m pip install '.[google]'
.venv/bin/python -m lembra gui
```

O `python-cryptography` vem do MSYS2 porque o login do Google depende dele e o pip
não encontra versão pronta para o Python do MSYS2 (tentaria compilar e falharia).
Use o Python do MSYS2 para a interface: o de python.org não carrega o PyGObject do
MSYS2. Se a venv criar `Scripts` em vez de `bin`, ajuste os caminhos. Os dois modos
podem usar o mesmo perfil (`%LOCALAPPDATA%\Lembra`); a sincronização tem trava por
perfil, então só um processo sincroniza por vez.

No Windows a janela usa o toast nativo em vez do `GNotification` do GLib, que não
tem entrega real nesse sistema.

## Como funciona o toast

O Lembra registra o identificador `io.github.luskaedivinsky.Lembra` em
`HKCU\Software\Classes\AppUserModelId` com o nome de exibição "Lembra" e chama a API
WinRT `ToastNotificationManager` pelo Windows PowerShell 5.1, que vem em todas as
edições do Windows 11. O script é fixo, chega pela entrada padrão (não depende da
política de execução de scripts) e recebe nome e data por variáveis de ambiente,
escapados como XML. Nenhuma dependência extra é instalada.

Se uma política da empresa bloquear a gravação em `HKCU\Software\Classes`, o toast
sai com a identidade do Windows PowerShell. Se o PowerShell estiver bloqueado por
AppLocker/WDAC, o toast falha e o Lembra tenta de novo no ciclo seguinte; nesse
caso use os lembretes do Google.

## Tokens do Google

Os tokens ficam no **Gerenciador de Credenciais** do Windows, pelo `keyring`. Cada
credencial ali aceita no máximo 2560 bytes, então tokens longos são gravados em
partes (`lembra.google`, uma entrada por parte). Desconectar remove todas.

## Remover

```powershell
.venv\Scripts\lembra autostart disable
.venv\Scripts\lembra disconnect
```

Depois apague a pasta do código e, se quiser, `%LOCALAPPDATA%\Lembra` (faça backup
antes). `autostart disable` também remove o registro do identificador de toast.

## O que a CI valida

O workflow `.github/workflows/windows.yml` roda a cada push e pull request:

| Job | Ambiente | Cobertura |
|---|---|---|
| Núcleo | `windows-2025` (Server 2025, base 26100, x64), Python 3.12 a 3.15 | Testes, registro HKCU real, Gerenciador de Credenciais real, tipos WinRT do toast, fluxo completo pelo terminal com acentos e saída redirecionada, wheel |
| Núcleo | `windows-11-arm` (Windows 11 Enterprise arm64), Python 3.13 e 3.15 | O mesmo, em Windows 11 cliente |
| Interface | `windows-2025` + MSYS2 UCRT64 | Testes no Python do MSYS2 e abertura da janela GTK4 real |
| Release | tags `v*` | Rascunho de release com wheel e sdist validados |

O GitHub não oferece runner hospedado com Windows 11 x64 nem com 26H2. Os runners
hospedados também não têm área de trabalho para exibir o toast, então lá o toast é
montado e validado sem ser mostrado. Para fechar essa lacuna há o job manual
**Windows 11 26H2 físico**:

1. Numa máquina ou VM com Windows 11 26H2 e sessão de usuário aberta, instale um
   [runner auto-hospedado](https://docs.github.com/actions/hosting-your-own-runners)
   com o rótulo `win11-26h2`, rodando como aplicativo interativo (não como serviço),
   para que o toast apareça na área de trabalho.
2. Em **Actions → Windows → Run workflow**, marque a opção do 26H2.

O job confirma `DisplayVersion = 26H2`, roda todos os testes exibindo o toast real e
executa `lembra notify-test`. Ele só roda por acionamento manual de quem tem
permissão de escrita, para que pull requests de terceiros nunca executem código na
sua máquina.
