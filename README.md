# Lembra

**Um nome. Uma data. Um carinho.**

Aplicativo livre de aniversários, com backend Python, GTK4 + libadwaita no desktop
e interface nativa Android em Kotlin/Compose. Você cadastra **nome e dia/mês**,
sem ano de nascimento. Os dados ficam
no dispositivo; conectar o Google é opcional.

> **Prévias para avaliação:** desktop 0.1.2 e Android 0.2.0-alpha1.
> [Android: instalação, build e limites](docs/ANDROID.md). O APK de teste é
> produzido pela CI após aprovação dos testes, sem publicação em lojas.
> Não existe promessa de compatibilidade universal apenas por usar GTK4.

## O que já está implementado

- Cadastro, edição, exclusão, pesquisa e lista por próximo aniversário.
- SQLite local, backup JSON e restauração por identificador.
- Notificações locais via GNotification enquanto a interface está aberta.
- Windows: toast nativo, também com a janela fechada (`lembra autostart enable`),
  e tokens no Gerenciador de Credenciais. Veja [docs/WINDOWS.md](docs/WINDOWS.md).
- Login pelo navegador com Google e Microsoft (Outlook), sem arquivo JSON; o Samsung
  Calendar exibe a agenda pela conta Google ou Microsoft do celular. Ver [docs/CALENDARS.md](docs/CALENDARS.md).
- Dicas de presente: ideias sorteadas por relação e orçamento, sugestão para o dia e
  mensagem pronta, com tratamento sugerido pelo nome (editável). Tudo offline.
- OAuth Google com tokens no cofre do sistema, agenda dedicada e sincronização
  automática a cada 15 minutos com o aplicativo aberto, e após alterações.
- Consulta do estado remoto, paginação, criação/edição/exclusão dos eventos do
  Lembra e IDs estáveis para evitar duplicação nas tentativas repetidas.
- Eventos anuais de dia inteiro, com lembretes Google no início do dia e 24h antes.
  O horário efetivo depende do fuso da agenda e das configurações do cliente.
- Exportação `.ics` para Outlook, Apple Calendar e clientes compatíveis.
- CLI e processo em segundo plano com webhook HTTPS opcional e assinatura HMAC.
- Política consistente para 29/02: último dia de fevereiro, inclusive 28/02 em ano comum.

## Plataformas e limites reais

| Plataforma | Caminho nesta versão | Validação |
|---|---|---|
| Arch Linux e derivados | Python do sistema + GTK4/libadwaita; prioridade | CI em container Arch; sessão gráfica física ainda requer teste |
| Outras distribuições GNU/Linux | Dependências da distribuição | CI em Ubuntu; desktop alvo ainda precisa de teste |
| Windows 11 (alvo 26H2, x64 e arm64) | Python de python.org para terminal e toast em segundo plano; MSYS2 UCRT64 para a interface | CI em Windows Server 2025 e Windows 11 arm64, incluindo janela GTK; toast visível validado só em máquina 26H2 própria |
| macOS | Código-fonte com Homebrew | Núcleo em CI; GUI/notificações não certificadas |
| FreeBSD | Ports/pkg com GTK4, libadwaita e PyGObject | Não validado em máquina FreeBSD |
| Android 8+ (64 bits) | Kotlin/Compose + Python embarcado; Calendar Provider e WorkManager | CI em emulador Android 15; aparelhos físicos ainda precisam de teste |

No Android, adotamos interface nativa com autorização do autor, mantendo Python
compartilhado e GTK4 no desktop. O Android usa as contas de calendário do aparelho;
o desktop conecta diretamente à API Google. Os bancos de dispositivos diferentes
não são sincronizados entre si; backups JSON permitem transferir os cadastros.
Veja [docs/ANDROID.md](docs/ANDROID.md).

**Python:** o projeto aceita 3.12 ou superior para acompanhar as versões empacotadas
pelas distribuições. A versão estável mais recente consultada em 09/12/2026 é
3.15.3. Use o Python fornecido junto de PyGObject pela sua distribuição; misturar
interpretes pode impedir o carregamento de `gi`. A CI contempla 3.12–3.15.

## Instalar

| Sistema | Pacote | Como abrir |
|---|---|---|
| Windows 11 | `Lembra-<versão>-windows-x64-setup.exe` (instalador por usuário) ou `-portable.zip` | Menu Iniciar → Lembra |
| Linux | `Lembra-<versão>-linux-x86_64.flatpak` ou `-aarch64.flatpak` | Menu de aplicativos → Lembra |

Os pacotes saem do workflow **Executáveis**: cada execução deixa os arquivos como
artefatos, e as tags `v*` geram um rascunho em
[Releases](https://github.com/luskaedivinsky/lembra/releases). Os executáveis ainda
não têm assinatura de código. Detalhes em [docs/WINDOWS.md](docs/WINDOWS.md) e
[docs/INSTALL.md](docs/INSTALL.md).

## Rodar pelo código-fonte no Arch Linux

```sh
sudo pacman -Syu
sudo pacman -S python python-pip python-gobject gtk4 libadwaita gnome-keyring
git clone https://github.com/luskaedivinsky/lembra.git
cd lembra
python -m venv --system-site-packages .venv
.venv/bin/python -m pip install '.[google,microsoft]'
.venv/bin/lembra-gtk
```

O cofre precisa estar desbloqueado na sessão. Outros ambientes podem oferecer um
serviço Secret Service compatível. A interface exige GTK >= 4.10 e libadwaita >= 1.4.
O backend/CLI não depende de GTK e usa apenas a biblioteca padrão até ativar Google.

Instalação por sistema: [docs/INSTALL.md](docs/INSTALL.md).

## Google, Samsung e Microsoft

**No desktop**, siga [docs/CALENDARS.md](docs/CALENDARS.md) para criar seu cliente OAuth,
habilitar a Calendar API e selecionar o JSON em **Conexões e dados → Conectar**.
Não coloque credenciais no repositório. Cada desenvolvedor usa seu próprio cliente
OAuth; esta versão não distribui uma identidade OAuth pública verificada.

A permissão `calendar.app.created` permite trabalhar com agendas criadas pelo
aplicativo. A agenda `Aniversários · Lembra` contém eventos comuns recorrentes,
não o tipo especial de aniversários do Google Contacts.

**Direção:** Lembra → Google. O estado remoto é consultado antes de sincronizar,
mas alterações de aniversários devem ser feitas no Lembra. Campos gerenciados
editados diretamente no Google são restaurados na sincronização seguinte.
Outros compromissos não são importados, modificados ou excluídos.

- **Samsung Calendar:** habilite a conta Google e a agenda criada pelo Lembra.
- **Outlook/Microsoft:** importe o ICS, ou assine o link privado ICS fornecido pelo
  Google para a agenda dedicada. A importação é uma cópia; a assinatura tem atraso
  controlado pelo Outlook. Não há integração direta Microsoft Graph nesta versão.
- **Apple Calendar:** importe ICS ou use a conta Google no cliente.

Sem conectar o Google, o aplicativo funciona offline. No desktop, com a interface
fechada, notificações locais não são entregues. Depois da sincronização, o Google pode lembrar no celular
sem que o Lembra permaneça aberto.

## Terminal e automação

```sh
lembra add 'Maria' 15/08
lembra list
lembra today
lembra edit ID 'Maria Silva' 16/08
lembra remove ID
lembra presente ID --relacao amigo --orcamento ate150
lembra export aniversarios.ics
lembra backup backup.json
lembra restore backup.json
lembra connect-google
lembra connect-microsoft
lembra sync
lembra daemon --interval 900
lembra daemon --notify          # Windows: toast sem a janela aberta
lembra autostart enable         # Windows: iniciar ao entrar na conta
lembra notify-test              # Windows: testar o toast
```

`ID` é o identificador mostrado por `list`. `LEMBRA_DATA_DIR` ou `--db` escolhem
outro perfil. Não execute GUI e daemon sincronizando o mesmo perfil ao mesmo tempo;
use uma única instância de sincronização por perfil. O serviço não acorda um
computador suspenso. Veja [docs/AUTOMATION.md](docs/AUTOMATION.md).

## Desenvolver e verificar

```sh
python -m pip install '.[google,microsoft,dev]'
python -m unittest discover -s tests -v
python -m compileall -q src
ruff check src tests
python -m build
```

A CI testa regras de datas, persistência, ICS, deduplicação dos lembretes e o
adaptador Google com transporte simulado. Um teste de abertura GTK roda em Xvfb.
O teste inclui container Arch Linux com os pacotes atuais da distribuição.
Esses testes **não** validam OAuth com uma conta real, entrega de notificações em
todos os sistemas. O usuário precisa conceder OAuth no desktop. O fluxo Android
separado compila o APK e executa testes instrumentados; consulte a execução para
confirmar o resultado. Contas reais e aparelhos físicos precisam de validação.

## Liberdade e contribuição

Copyright (C) 2026 Lucas Eduardo e colaboradores.

Código distribuído sob **GNU GPL versão 3, exclusivamente (GPL-3.0-only)**.
Você pode usar, estudar, modificar e redistribuir sob os termos dessa licença.
Sem garantia. Consulte [LICENSE](LICENSE), [MANIFESTO.md](MANIFESTO.md),
[CONTRIBUTING.md](CONTRIBUTING.md) e [SECURITY.md](SECURITY.md).

Documentação técnica e referências verificadas: [docs/SOURCES.md](docs/SOURCES.md).

