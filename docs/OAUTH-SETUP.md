# Cadastro dos apps de login (responsável pelo projeto)

O botão **Entrar** do Lembra precisa de um app cadastrado no Google e outro na
Microsoft. O cadastro é feito uma vez, por quem responde pelo Lembra perante essas
empresas: o nome e o e-mail de contato dessa pessoa aparecem na tela de autorização,
ela mantém a lista de usuários de teste do Google e pede as verificações.

Os IDs gerados são públicos por natureza (apps de computador não guardam segredos)
e ficam em `src/lembra/data/oauth-clients.json`. Um fork pode trocá-los pelas
variáveis do repositório abaixo, que só valem se tiverem formato válido. A chave do
Google fica apenas no segredo do repositório. Os nomes dos menus nos consoles mudam com o tempo;
procure pelo item equivalente se algum não bater.

## Google Cloud

1. Em <https://console.cloud.google.com>, crie um projeto chamado **Lembra**.
2. **APIs e serviços → Biblioteca**: ative a **Google Calendar API**.
3. **Google Auth Platform → Branding (identidade visual)**: nome **Lembra**, e-mail de
   suporte, página inicial `https://github.com/luskaedivinsky/lembra` e política de
   privacidade `https://github.com/luskaedivinsky/lembra/blob/main/docs/PRIVACY.md`.
4. **Público**: tipo **Externo**, status **Em teste**. Em **Usuários de teste**, inclua
   os e-mails Google de quem vai usar a prévia (máximo de 100).
5. **Acesso a dados**: adicione somente o escopo
   `https://www.googleapis.com/auth/calendar.app.created`.
6. **Clientes → Criar cliente**: tipo **App para computador**, nome **Lembra desktop**.
   Guarde o **ID do cliente** e a **chave secreta do cliente**.

Em modo de teste a autorização vence em sete dias e o Google mostra o aviso de app
não verificado. Para remover isso, peça a verificação em **Central de verificação**:
o Google pede domínio verificado para a página inicial e a política, justificativa do
escopo e um vídeo mostrando o login e a agenda criada. Costuma levar alguns dias úteis.

## Microsoft Entra

1. Em <https://entra.microsoft.com>, abra **Registros de aplicativo → Novo registro**.
   Uma conta pessoal (Outlook, Hotmail) sem diretório próprio cai no locatário genérico
   "Microsoft Services" e recebe o erro "a conta de usuário selecionada não existe no
   locatário". Para ter um diretório é preciso uma assinatura do Azure (a avaliação
   gratuita pede cartão para confirmar identidade) ou uma conta Microsoft 365 de
   empresa ou escola que você administre.
2. Nome **Lembra**. Tipos de conta: **contas em qualquer diretório organizacional e
   contas Microsoft pessoais**.
3. URI de redirecionamento: plataforma **Cliente público/nativo (móvel e desktop)**,
   valor `http://localhost`.
4. Em **Autenticação**, deixe **Permitir fluxos de cliente público** como **Sim**.
   Não crie segredo de cliente.
5. Em **Permissões de API → Microsoft Graph → Permissões delegadas**, adicione
   `Calendars.ReadWrite` (o `User.Read` padrão pode ficar).
6. Em **Visão geral**, copie o **ID do aplicativo (cliente)**.

Contas pessoais autorizam direto. Contas de empresa podem exigir aprovação do
administrador até o editor ser verificado (Microsoft Partner Network).

## Ligar os IDs aos executáveis

No GitHub: **Settings → Secrets and variables → Actions**.

| Tipo | Nome | Valor |
|---|---|---|
| Variable (opcional) | `LEMBRA_GOOGLE_CLIENT_ID` | ID do cliente Google, se diferente do arquivo |
| Secret | `LEMBRA_GOOGLE_CLIENT_SECRET` | chave secreta do cliente Google |
| Variable (opcional) | `LEMBRA_MICROSOFT_CLIENT_ID` | ID do aplicativo Microsoft, se diferente do arquivo |

O workflow **Executáveis** completa `src/lembra/data/oauth-clients.json` com esses valores
antes de gerar o instalador e o Flatpak, e o resumo da execução mostra se cada login
ficou ligado. Para rodar pelo código-fonte, exporte as mesmas variáveis no terminal.
