# Política de privacidade do Lembra

Atualizada em 10/12/2026. O Lembra é um projeto pessoal e experimental, de código
aberto (GPL-3.0), mantido por Lucas Eduardo (<https://github.com/luskaedivinsky>).

## O que fica no seu aparelho

Nomes e datas de aniversário, preferências das dicas de presente e configurações
ficam num banco SQLite no seu computador ou celular. O Lembra não tem servidor, não
coleta estatísticas de uso e não envia dados para o projeto ou para terceiros.

As dicas de presente e a sugestão de tratamento pelo nome são geradas no próprio
aparelho; nenhum nome é enviado para a internet por esse recurso.

## Quando você conecta uma agenda

Se você escolher **Entrar com Google** ou **Entrar com Microsoft**, o Lembra pede
permissão para criar e manter **uma agenda própria** (`Aniversários · Lembra`) na sua
conta e grava nela um evento anual por pessoa, com nome e dia/mês.

- **Google:** escopo `calendar.app.created`, que só dá acesso às agendas criadas pelo
  Lembra. O app não lê suas outras agendas, e-mails ou contatos.
- **Microsoft:** permissão `Calendars.ReadWrite`, usada apenas na agenda criada pelo
  Lembra. O app não altera nem lê outros eventos.

Os dados vão direto do seu aparelho para o Google ou a Microsoft, sem passar por
servidor do projeto. O token de acesso fica no cofre de senhas do seu sistema. O uso
dos dados recebidos das APIs do Google segue a Política de Dados do Usuário dos
Serviços de API do Google, incluindo os requisitos de uso limitado.

## Remover

Use **Desconectar** nas configurações para apagar o token do aparelho, e revogue o
acesso na sua conta (Google: Segurança → Apps de terceiros; Microsoft: Privacidade →
Apps e serviços). Apagar a agenda `Aniversários · Lembra` na sua conta remove os
eventos. Desinstalar o app não apaga o banco local; veja docs/INSTALL.md.

## Contato

Abra uma issue em <https://github.com/luskaedivinsky/lembra/issues>, sem incluir
nomes reais, tokens ou backups.
