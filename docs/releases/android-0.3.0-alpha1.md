> ⚠️ **Projeto pessoal e experimental.** O Lembra é feito por hobby, sem empresa ou equipe por trás, e esta é uma prévia para avaliação. Pode ter erros, pode mudar sem aviso e não tem suporte garantido. Use por sua conta e risco, sem garantia, nos termos da GPL-3.0.

## Novidade: dicas de presente

Toque no ícone de **presente** ao lado de cada pessoa para abrir as ideias:

- três presentes sorteados por **relação** (família, amizade, namoro ou casamento, trabalho) e por **quanto você quer gastar**;
- uma ideia para **tornar o dia especial**;
- uma **mensagem pronta**, com botões para copiar ou compartilhar no WhatsApp, SMS ou e-mail;
- **Sortear outras ideias** quantas vezes quiser.

O tratamento (ela/ele) é sugerido pelo nome e pode ser trocado ou deixado em "Não informar". As escolhas ficam salvas para cada pessoa. É o mesmo gerador da versão de computador, rodando no próprio celular: **nenhum nome é enviado para a internet**.

A interface continua a mesma de antes; só ganhou o botão de presente nos cartões.

## ⚠️ Antes de atualizar da 0.2.0-alpha1

Este APK é de avaliação e usa uma chave de teste que pode ser diferente da versão anterior. Primeiro faça backup; se o Android recusar instalar por cima ("conflito com pacote existente"), reinstale:

1. Na versão atual, abra **Opções → Salvar backup**.
2. Desinstale o Lembra.
3. Instale `lembra-0.3.0-alpha1.apk` e use **Opções → Importar backup**.

## Instalação

Android 8 ou superior, 64 bits (ARM64 ou x86_64). Baixe o arquivo `.apk` abaixo, abra no celular e autorize a instalação para o app usado para abri-lo. Confira o SHA-256 em `SHA256SUMS`. Detalhes, limites e backup em `ANDROID.md`.

## Validação

Núcleo Python, compilação, lint e testes de integração no emulador Android 15 aprovados antes da publicação, incluindo abrir as dicas de presente pela interface, trocar a relação e conferir que a escolha foi salva. A imagem `android-gifts.png` mostra o painel de presentes no emulador. Testes em aparelhos físicos ainda são necessários.
