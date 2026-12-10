# Instalar o Lembra no Android

Guia passo a passo para instalar pelo arquivo APK, já que o Lembra ainda não está
na Play Store. Para compilar, testar e detalhes técnicos, veja [ANDROID.md](ANDROID.md).

> ⚠️ **Prévia de um projeto pessoal e experimental.** Pode ter erros e mudar sem aviso.
> Desinstalar o app apaga os aniversários do celular, então faça backup antes
> (**Opções → Salvar backup**).

## Do que você precisa

- Android 8 ou mais novo, 64 bits. Quase todo celular vendido de 2019 para cá serve.
- Cerca de 150 MB livres.

## 1. Baixe o APK no celular

Versão atual: **0.3.1-alpha1**. Abra este link no navegador do celular:

**[Baixar lembra-0.3.1-alpha1.apk](https://github.com/luskaedivinsky/lembra/releases/download/android-v0.3.1-alpha1/lembra-0.3.1-alpha1.apk)** (49 MB)

Página da versão, com notas e capturas de tela:
[Lembra Android 0.3.1-alpha1](https://github.com/luskaedivinsky/lembra/releases/tag/android-v0.3.1-alpha1).

Se o Chrome avisar que **este tipo de arquivo pode prejudicar o dispositivo**, toque em
**Baixar mesmo assim**. O aviso aparece para todo APK baixado fora da Play Store.

## 2. Abra o arquivo

Toque em **Abrir** na notificação do download, ou abra o app **Arquivos** (ou
**Meus arquivos**, na Samsung) → **Downloads** → `lembra-0.3.1-alpha1.apk`.

## 3. Permita a instalação

Na primeira vez, o Android diz que **não tem permissão para instalar apps desconhecidos
desta fonte**:

1. Toque em **Configurações**.
2. Ative **Permitir desta fonte** para o app que você usou para abrir o APK (Chrome ou
   Arquivos).
3. Volte e toque em **Instalar**.

Na Samsung, o caminho também pode ser **Configurações → Aplicativos → ⋮ → Acesso
especial → Instalar apps desconhecidos**.

Se o **Play Protect** avisar que o app é desconhecido ou que foi bloqueado, toque em
**Mais detalhes → Instalar mesmo assim**. Ele pode oferecer enviar o app para
análise; tanto faz aceitar ou não. O aviso aparece porque o APK ainda é uma versão de
teste, sem cadastro na Play Store.

Pronto: o Lembra aparece na lista de apps. Depois de instalar, você pode desligar de
novo a permissão **Permitir desta fonte**.

## 4. Primeiros passos

<p align="center">
  <img src="img/android-lista.png" alt="Lista de aniversários no Android" width="220">
  <img src="img/android-presentes.png" alt="Painel de ideias de presente no Android" width="220">
</p>

- **Cadastrar:** toque em **+ Aniversário**, informe nome, dia e mês e toque em
  **Salvar**. Não precisa do ano de nascimento.
- **Ideias de presente:** toque no ícone de presente no cartão da pessoa. Escolha o
  tratamento, a relação e quanto quer gastar (até R$ 500), e toque em
  **Sortear outras ideias** quantas vezes quiser. A mensagem pronta tem **Copiar** e
  **Compartilhar** (WhatsApp, SMS, e-mail). Tudo é gerado no celular, sem internet.
- **Receber avisos:** em **Opções**, toque em **Permitir notificações**. Os avisos
  chegam a partir das 9h do dia do aniversário.
- **Levar para a agenda (opcional):** em **Opções → Escolher agenda**, permita o acesso
  ao calendário e escolha uma agenda do celular (Google ou Samsung). Os aniversários
  viram eventos anuais nela.

Se o celular economizar bateria de forma agressiva (comum em Xiaomi, Motorola e
Samsung), os avisos podem atrasar. Liberar o Lembra da otimização de bateria ajuda.

## Atualizar

1. Na versão que você já tem, abra **Opções → Salvar backup** e guarde o arquivo.
2. Baixe e abra o APK novo, como nos passos 1 a 3.
3. Se o Android disser **"App não instalado"** ou **conflito com pacote existente**,
   desinstale o Lembra, instale o APK novo e use **Opções → Importar backup**.

Isso acontece porque, nesta fase de testes, cada versão pode sair com uma chave de
assinatura diferente. O Lembra ainda não se atualiza sozinho.

## Desinstalar

Toque e segure o ícone do Lembra → **Desinstalar** (ou **Configurações → Apps →
Lembra → Desinstalar**). Isso apaga os aniversários guardados no celular. Os eventos
que já foram para a agenda continuam nela.

## Conferir o arquivo (opcional)

No computador, compare o SHA-256 do APK com o da página da versão:
`8ff2c5efa600e28833cc5957a1e193c869fe3f78c1442823ecffd657a33f8b8f`.

## Algo deu errado?

| O que aconteceu | O que fazer |
|---|---|
| "Não é permitido instalar apps desconhecidos" | Passo 3: ative **Permitir desta fonte** |
| Play Protect bloqueou | **Mais detalhes → Instalar mesmo assim** |
| "App não instalado" ao atualizar | Faça backup, desinstale e instale de novo (veja **Atualizar**) |
| O aviso de aniversário não chegou | **Opções → Permitir notificações** e libere o Lembra da economia de bateria |
| Outro problema | Abra um relato em [Issues](https://github.com/luskaedivinsky/lembra/issues) contando o modelo do celular e o que apareceu na tela |
