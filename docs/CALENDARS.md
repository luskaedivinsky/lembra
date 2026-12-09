# Conectar agendas

## Google OAuth

1. Crie um projeto no Google Cloud Console e habilite **Google Calendar API**.
2. Configure Google Auth Platform/tela de consentimento e adicione sua conta aos
   usuários de teste enquanto o projeto estiver em teste.
3. Crie credenciais OAuth do tipo **Aplicativo para computador/Desktop app**.
4. Baixe o JSON para uma pasta privada fora do projeto.
5. Instale `.[google]`, abra o Lembra, vá a Conexões e dados e selecione o JSON.
6. Autorize no navegador. O retorno OAuth usa uma porta efêmera em loopback local.
7. A agenda `Aniversários · Lembra` aparecerá na conta autorizada.

Escopo: `https://www.googleapis.com/auth/calendar.app.created`. A aplicação não
solicita acesso geral a todas as suas agendas. Tokens são armazenados via `keyring`;
sem cofre funcional, a conexão falha em vez de gravar token em texto claro.
Não instale um backend alternativo de keyring que grave senhas em texto puro.

Um app OAuth em modo de teste pode precisar de novo consentimento por expiração
de tokens. As exigências de verificação e publicação são definidas pelo Google.
O projeto não inclui client_id/segredo compartilhados nem uma conta Google comum.

Ao trocar de conta, use outro `LEMBRA_DATA_DIR`, pois o ID da agenda pertence ao
perfil local. Reconectar a mesma conta preserva a associação. Se você apagar a
agenda inteira no Google, crie outro perfil e restaure o backup; o aplicativo não
recria silenciosamente agendas apagadas.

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

Adicione a mesma conta Google no Android. No Samsung Calendar, abra o menu de
agendas, habilite `Aniversários · Lembra` e sincronize. Libere as notificações nas
configurações do aparelho. O Lembra não usa uma API privada da Samsung.

## Microsoft / Apple / outros clientes

Exporte `aniversarios.ics` e importe no calendário desejado. **Isso é uma cópia**:
editar o Lembra não altera uma importação já feita. Importar repetidamente pode
criar duplicatas dependendo do cliente; importe para uma agenda separada.

Para atualização automática no Outlook, use a assinatura do link secreto iCal da
agenda dedicada no Google, quando a conta permitir. O link dá acesso aos nomes e
datas: não o publique nem o coloque em um repositório público. O Outlook decide o
intervalo de atualização. VALARM pode ser ignorado por alguns clientes.

Microsoft Graph, CalDAV e sincronização bidirecional são trabalho futuro.

