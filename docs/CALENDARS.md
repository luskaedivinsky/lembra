# Conectar agendas

No computador (Windows e Linux), abra a engrenagem → **Agendas na nuvem** e clique
em **Entrar** na conta desejada. O navegador abre, você entra na sua conta e autoriza;
ao voltar, o Lembra cria a agenda `Aniversários · Lembra` e envia os aniversários.
Não é preciso baixar nem escolher arquivo JSON.

| Conta | O que acontece | Onde os lembretes aparecem |
|---|---|---|
| Google | Agenda própria no Google Agenda, permissão só para agendas criadas pelo app | Google Agenda, celular Android, Samsung Calendar |
| Microsoft (Outlook.com, Hotmail, Microsoft 365) | Agenda própria no Outlook pela Microsoft Graph. **Ainda sem cadastro nos executáveis da 0.1.2:** o botão aparece desativado até o app ser registrado no Microsoft Entra | Outlook, Windows, celular, Samsung Calendar |

Dá para conectar as duas ao mesmo tempo. Pelo terminal: `lembra connect-google`,
`lembra connect-microsoft`, `lembra sync` e `lembra disconnect google|microsoft`.

**Samsung Calendar:** a Samsung não oferece acesso web à agenda dela. Ela exibe as
agendas das contas Google e Microsoft que estão no celular, então conecte uma delas
no Lembra e ative `Aniversários · Lembra` no Samsung Calendar.

## Prévia: limites atuais do login

- **Google em modo de teste.** Enquanto o Google não verificar o app, só entram as
  contas que o responsável incluir na lista de teste (até 100), o Google mostra um
  aviso de app não verificado, e a autorização vence em sete dias: depois disso o
  Lembra pede para entrar de novo. A verificação será pedida quando a prévia estabilizar.
- **Microsoft.** Contas pessoais (Outlook.com, Hotmail, Live) autorizam direto. Contas
  de empresa ou escola podem exigir aprovação do administrador, porque o editor do
  app ainda não é verificado pela Microsoft.
- **Lembretes no Outlook.** O Outlook aceita um lembrete por evento; o Lembra usa 9h
  do dia anterior. No Google são dois: um dia antes e no início do dia.

## Google com o seu próprio app OAuth (avançado)

Para não depender do app do Lembra, crie o seu no Google Cloud e use o JSON:

1. Crie um projeto no Google Cloud Console e habilite **Google Calendar API**.
2. Configure Google Auth Platform/tela de consentimento e adicione sua conta aos
   usuários de teste enquanto o projeto estiver em teste.
3. Crie credenciais OAuth do tipo **Aplicativo para computador/Desktop app**.
4. Baixe o JSON para uma pasta privada fora do projeto.
5. No Lembra: engrenagem → **Avançado** → **Escolher JSON** (ou
   `lembra connect-google caminho/do/arquivo.json`).

Escopo: `https://www.googleapis.com/auth/calendar.app.created`. A aplicação não
solicita acesso geral a todas as suas agendas. Na Microsoft, a permissão é
`Calendars.ReadWrite`, usada só na agenda criada pelo Lembra. Tokens ficam no cofre
do sistema via `keyring`; sem cofre funcional, a conexão falha em vez de gravar
token em texto claro. Não instale um backend de keyring que grave senhas em texto puro.

Ao trocar de conta, use outro `LEMBRA_DATA_DIR`, pois o ID da agenda pertence ao
perfil local. Reconectar a mesma conta preserva a associação. Se você apagar a
agenda inteira no Google ou no Outlook, crie outro perfil e restaure o backup; o
aplicativo não recria silenciosamente agendas apagadas.

## Sincronização e conflitos

A origem dos dados é o SQLite. A API busca os eventos atuais com paginação, mas
não importa aniversários de Google Contacts ou eventos de agendas arbitrárias.
O evento recorrente usa UUID estável e marcador privado; exclusões locais são
mantidas como tombstones para processamento na sincronização seguinte.

Alterações manuais no nome/data/recorrência dos eventos gerenciados são substituídas.
Não use simultaneamente dois perfis independentes para administrar a mesma agenda.
Na rara falha entre criar a agenda e persistir seu ID, pode surgir uma agenda vazia
extra: apague manualmente a vazia após conferir seus eventos.

## Samsung Calendar e Android

Adicione a mesma conta Google ou Microsoft no Android. No Samsung Calendar, abra o menu de
agendas, habilite `Aniversários · Lembra` e sincronize. Libere as notificações nas
configurações do aparelho. O Lembra não usa uma API privada da Samsung.

## Apple e outros clientes

Exporte `aniversarios.ics` e importe no calendário desejado. **Isso é uma cópia**:
editar o Lembra não altera uma importação já feita. Importar repetidamente pode
criar duplicatas dependendo do cliente; importe para uma agenda separada.
CalDAV e sincronização bidirecional são trabalho futuro.
