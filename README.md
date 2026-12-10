# Lembra

**Um nome. Uma data. Um carinho.**

App livre de aniversários para **Windows, Linux e Android**. Você cadastra só o
nome e o dia/mês, recebe o aviso no dia, ganha ideias de presente e, se quiser,
leva tudo para o Google Agenda. Os dados ficam no seu aparelho.

<p align="center">
  <img src="docs/img/desktop-lista.png" alt="Lembra no computador: lista de próximos aniversários" width="300">
  <img src="docs/img/desktop-presentes.png" alt="Lembra no computador: ideias de presente" width="270">
  <img src="docs/img/android-lista.png" alt="Lembra no Android: lista de aniversários" width="200">
</p>

## Baixar e instalar

> ⚠️ **Projeto pessoal e experimental, em prévia.** Pode ter erros e mudar sem aviso.
> Faça backup dos aniversários antes de atualizar.

| Sistema | Baixar | Guia passo a passo |
|---|---|---|
| **Windows 11** | [Lembra-0.1.3-windows-x64-setup.exe](https://github.com/luskaedivinsky/lembra/releases/download/v0.1.3/Lembra-0.1.3-windows-x64-setup.exe) (40 MB) | [Instalar no Windows](docs/INSTALAR-WINDOWS.md) |
| **Android 8+** | [lembra-0.3.1-alpha1.apk](https://github.com/luskaedivinsky/lembra/releases/download/android-v0.3.1-alpha1/lembra-0.3.1-alpha1.apk) (49 MB) | [Instalar no Android](docs/INSTALAR-ANDROID.md) |
| **Linux (PC)** | [Lembra-0.1.3-linux-x86_64.flatpak](https://github.com/luskaedivinsky/lembra/releases/download/v0.1.3/Lembra-0.1.3-linux-x86_64.flatpak) (13 MB) | [Instalar no Linux](docs/INSTALL.md#flatpak-recomendado) |
| **Linux (ARM)** | [Lembra-0.1.3-linux-aarch64.flatpak](https://github.com/luskaedivinsky/lembra/releases/download/v0.1.3/Lembra-0.1.3-linux-aarch64.flatpak) (13 MB) | [Instalar no Linux](docs/INSTALL.md#flatpak-recomendado) |

Versões atuais: **desktop 0.1.3** ([notas](https://github.com/luskaedivinsky/lembra/releases/tag/v0.1.3))
e **Android 0.3.1-alpha1** ([notas](https://github.com/luskaedivinsky/lembra/releases/tag/android-v0.3.1-alpha1)).
Todas as versões ficam em [Releases](https://github.com/luskaedivinsky/lembra/releases),
com o arquivo `SHA256SUMS` para conferir os downloads.

### Windows em 3 passos

1. Baixe o instalador acima. Se o Edge disser que o arquivo não é baixado com
   frequência, escolha **⋯ → Manter → Mostrar mais → Manter mesmo assim**.
2. Abra o arquivo. Se aparecer "O Windows protegeu o computador", clique em
   **Mais informações → Executar assim mesmo**. Não precisa de administrador.
3. Siga o instalador e abra o **Lembra** pelo Menu Iniciar.

Os avisos aparecem porque o executável ainda não tem assinatura digital paga.
Detalhes, atualização e desinstalação: [guia do Windows](docs/INSTALAR-WINDOWS.md).

### Android em 3 passos

1. No celular, toque no link do APK acima. Se o Chrome avisar sobre o tipo de
   arquivo, toque em **Baixar mesmo assim**.
2. Abra o arquivo baixado. Quando o Android pedir, vá em **Configurações** e ative
   **Permitir desta fonte**, depois volte e toque em **Instalar**.
3. Se o Play Protect avisar, toque em **Mais detalhes → Instalar mesmo assim**.

Ao atualizar, salve antes um backup em **Opções → Salvar backup**: nesta fase de
testes pode ser preciso desinstalar a versão anterior.
Detalhes: [guia do Android](docs/INSTALAR-ANDROID.md).

### Linux

Instale o Flatpak baixado com
`flatpak install --user Lembra-0.1.3-linux-x86_64.flatpak` (ou `aarch64`). O runtime
GNOME vem do Flathub. Detalhes e código-fonte: [docs/INSTALL.md](docs/INSTALL.md).

## O que o Lembra faz

- **Lista dos próximos aniversários**, com busca, edição e aviso no dia.
- **Ideias de presente:** escolha o tratamento (ela, ele ou não informar, sugerido
  pelo nome), a relação (família, amizade, namoro ou casamento, trabalho) e quanto
  gastar, em quatro faixas até R$ 500. O app sorteia presentes, uma ideia para tornar
  o dia especial e uma mensagem pronta para copiar ou compartilhar. Tudo offline.
- **Google Agenda (opcional):** no computador, entre com a conta Google pelo
  navegador, sem arquivo JSON. A agenda *Aniversários · Lembra* aparece no celular,
  inclusive no Samsung Calendar. No Android, escolha uma agenda do próprio aparelho.
- **Backup** em arquivo para levar os aniversários de um aparelho a outro, e
  exportação `.ics` para Outlook e Apple Calendar.
- **Sem ano de nascimento** e sem anúncios. Código livre sob GPL-3.0.

## Detalhes técnicos do que está implementado

- Cadastro, edição, exclusão, pesquisa e lista por próximo aniversário.
- SQLite local, backup JSON e restauração por identificador.
- Notificações locais via GNotification enquanto a interface está aberta.
- Windows: toast nativo, também com a janela fechada (`lembra autostart enable`),
  e tokens no Gerenciador de Credenciais. Veja [docs/WINDOWS.md](docs/WINDOWS.md).
- Login pelo navegador, sem arquivo JSON: Google ativo nos executáveis; Microsoft
  (Outlook) pronto no código, aguardando o registro do app. O Samsung Calendar exibe
  a agenda pela conta Google ou Microsoft do celular. Ver [docs/CALENDARS.md](docs/CALENDARS.md).
- Dicas de presente: ideias sorteadas por tratamento, relação e quatro faixas de preço
  (até R$ 500), sugestão para o dia e mensagem pronta. Tudo offline.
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
| macOS | Código-fonte com Homebrew | Fora do escopo por enquanto; sem teste na CI |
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

**No computador**, clique na engrenagem → **Agendas na nuvem** → **Entrar** no Google.
O navegador abre para você autorizar; ao voltar, o Lembra cria a agenda
`Aniversários · Lembra` e envia os aniversários. Não é preciso arquivo JSON. Quem
preferir o próprio cliente OAuth ainda pode usar o JSON em **Avançado**. Passo a passo
e limites da prévia em [docs/CALENDARS.md](docs/CALENDARS.md).

A permissão `calendar.app.created` só dá acesso às agendas criadas pelo app. A agenda
contém eventos anuais comuns, não o tipo especial de aniversários do Google Contacts.

**Direção:** Lembra → Google. O estado remoto é consultado antes de sincronizar,
mas alterações de aniversários devem ser feitas no Lembra. Campos gerenciados
editados diretamente no Google são restaurados na sincronização seguinte.
Outros compromissos não são importados, modificados ou excluídos.

- **Samsung Calendar:** ative a conta Google e a agenda criada pelo Lembra.
- **Outlook/Microsoft:** o login com Microsoft (Microsoft Graph) está pronto no código,
  mas o botão fica desativado até o app ser registrado na Microsoft. Enquanto isso,
  importe o `.ics` ou assine no Outlook o link ICS privado da agenda do Google.
- **Apple Calendar:** importe o `.ics` ou use a conta Google no aparelho.
- **Android:** o app usa as agendas do próprio celular (**Opções → Escolher agenda**).

Sem conectar nada, o app funciona offline. No computador, o aviso com o app fechado
existe no Windows (instalador) e, no Linux, enquanto a janela está aberta. Depois de
sincronizar, o Google Agenda também lembra no celular sem o Lembra aberto.

## Terminal e automação

```sh
lembra add 'Maria' 15/08
lembra list
lembra today
lembra edit ID 'Maria Silva' 16/08
lembra remove ID
lembra presente ID --relacao amigo --orcamento ate500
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

