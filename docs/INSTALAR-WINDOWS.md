# Instalar o Lembra no Windows

Guia passo a passo para quem só quer usar o app. Para terminal, código-fonte e
detalhes técnicos, veja [WINDOWS.md](WINDOWS.md).

> ⚠️ **Prévia de um projeto pessoal e experimental.** Pode ter erros e mudar sem aviso.
> Antes de atualizar, faça backup dos aniversários (engrenagem → **Seus dados**).

## Do que você precisa

- Windows 11, 64 bits. Em computadores com processador ARM (por exemplo, Snapdragon),
  o Lembra roda pela emulação do próprio Windows.
- Cerca de 150 MB livres.
- Não precisa de senha de administrador: o Lembra instala só na sua conta.

## 1. Baixe o instalador

Versão atual: **0.1.3**.

**[Baixar Lembra-0.1.3-windows-x64-setup.exe](https://github.com/luskaedivinsky/lembra/releases/download/v0.1.3/Lembra-0.1.3-windows-x64-setup.exe)** (40 MB)

Página da versão, com notas e todos os arquivos:
[Lembra 0.1.3](https://github.com/luskaedivinsky/lembra/releases/tag/v0.1.3).

Se o Edge disser que o arquivo **não é baixado com frequência**, passe o mouse sobre
o download, clique em **⋯ → Manter**, depois em **Mostrar mais → Manter mesmo assim**.
O aviso aparece porque o instalador ainda não tem assinatura digital paga, e não
porque algo foi encontrado nele. Os nomes dos botões podem variar um pouco entre
versões do navegador.

## 2. Abra o instalador

Abra o arquivo baixado (pasta **Downloads**). Na primeira vez, o Windows pode mostrar
**"O Windows protegeu o computador"**. Clique em **Mais informações** e depois em
**Executar assim mesmo**.

## 3. Siga o instalador

1. Se perguntar o idioma, deixe **Português (Brasil)** e clique em **OK**.
2. Em **Tarefas adicionais**, escolha se quer um **atalho na área de trabalho** e deixe
   marcado **Avisar aniversários com o Lembra fechado** se quiser o aviso do Windows
   mesmo sem abrir o app (recomendado). Clique em **Avançar**.
3. Clique em **Instalar** e, no fim, em **Concluir** com **Executar Lembra** marcado.

O Lembra fica no **Menu Iniciar**. Os arquivos vão para
`%LOCALAPPDATA%\Programs\Lembra` e os seus aniversários para `%LOCALAPPDATA%\Lembra`.

## 4. Primeiros passos

<p align="center">
  <img src="img/desktop-lista.png" alt="Tela inicial do Lembra no computador" width="300">
  <img src="img/desktop-presentes.png" alt="Janela de ideias de presente" width="270">
</p>

- **Cadastrar:** digite o nome, a data no formato DD/MM e clique em
  **Adicionar aniversário**. Não precisa do ano de nascimento.
- **Ideias de presente:** clique no ícone de presente ao lado da pessoa. Escolha o
  tratamento, a relação e quanto quer gastar (até R$ 500), e clique em
  **Sortear outras ideias** quantas vezes quiser. A mensagem pronta tem o botão
  **Copiar** para colar no WhatsApp. Tudo é gerado no seu computador.
- **Testar o aviso:** clique na engrenagem → **Avisos no Windows** → **Testar**. Se nada
  aparecer, confira **Configurações → Sistema → Notificações**.
- **Levar para o Google Agenda (opcional):** engrenagem → **Agendas na nuvem** →
  **Entrar** no Google. O navegador abre para você autorizar, e o Lembra cria a agenda
  *Aniversários · Lembra*, que aparece também no celular (inclusive no Samsung
  Calendar). Nesta prévia o login do Google está em modo de teste: só entram as contas
  que o responsável pelo projeto incluiu na lista. O Google mostra "O Google não
  verificou este app"; para seguir, clique em **Avançado → Acessar Lembra**. A
  autorização vence em 7 dias, e aí é só clicar em **Entrar** de novo.
  Mais detalhes em [CALENDARS.md](CALENDARS.md).

## Atualizar

Baixe o instalador da versão nova e instale por cima. Os aniversários, as escolhas de
presente e a conexão com o Google continuam lá. O Lembra ainda não se atualiza sozinho.

## Versão portátil (sem instalar)

Baixe
[Lembra-0.1.3-windows-x64-portable.zip](https://github.com/luskaedivinsky/lembra/releases/download/v0.1.3/Lembra-0.1.3-windows-x64-portable.zip)
(63 MB), clique com o botão direito → **Extrair tudo** e abra `Lembra\Lembra.exe`. Se
ligar o aviso com o app fechado na versão portátil, desligue antes de mover ou apagar
a pasta.

## Desinstalar

**Configurações → Aplicativos → Aplicativos instalados → Lembra → ⋯ → Desinstalar.**
O desinstalador desliga o aviso em segundo plano. Os aniversários ficam guardados em
`%LOCALAPPDATA%\Lembra` até você apagar essa pasta, então reinstalar recupera tudo.

## Conferir o arquivo (opcional)

No PowerShell, dentro da pasta Downloads:

```powershell
Get-FileHash .\Lembra-0.1.3-windows-x64-setup.exe
```

O resultado deve ser igual ao do arquivo `SHA256SUMS` da página da versão:
`deafb03a29e126830550c6a4cc1eda3e4e31472486515221debd99b4a4d70fbb`.

## Algo deu errado?

| O que aconteceu | O que fazer |
|---|---|
| O Edge apagou o download | Repita o passo 1 e escolha **Manter mesmo assim** |
| "O Windows protegeu o computador" | **Mais informações → Executar assim mesmo** |
| O aviso de aniversário não aparece | Engrenagem → **Avisos no Windows** → **Testar** e confira as notificações do Windows |
| O Google recusa a conta | No modo de teste só entram contas da lista. Peça para incluírem a sua |
| Outro problema | Abra um relato em [Issues](https://github.com/luskaedivinsky/lembra/issues) contando o que apareceu na tela |
