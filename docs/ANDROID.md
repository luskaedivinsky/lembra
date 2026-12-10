# Lembra para Android 0.3.1-alpha1

Frontend nativo **Kotlin + Jetpack Compose / Material 3**, com **Python 3.15**
embutido por Chaquopy. A mudança de interface Android foi aprovada pelo autor.
GTK4/libadwaita continua no desktop. Não usamos WebView ou servidor remoto: o
pacote `src/lembra` fornece regras, SQLite, ICS e backup para ambas as interfaces.

## Compatibilidade e instalação

Android 8.0 (API 26) ou superior, **64 bits**: ARM64 e x86_64. Sem suporte a aparelhos
de 32 bits. Interface em português e tema claro/escuro conforme o sistema.

Passo a passo para instalar e atualizar: [INSTALAR-ANDROID.md](INSTALAR-ANDROID.md).

Baixe a versão publicada em [Releases do Android](https://github.com/luskaedivinsky/lembra/releases/tag/android-v0.3.1-alpha1).
O arquivo `lembra-0.3.1-alpha1.apk` é o instalador; o código-fonte ZIP não é instalável.

O fluxo [Android no GitHub Actions](https://github.com/luskaedivinsky/lembra/actions/workflows/android.yml)
compila, executa testes no emulador Android 15 e, **somente se passarem**, publica o
artefato `lembra-android-<versão>`. Extraia seu ZIP e abra o APK no celular.
Autorize a instalação para o aplicativo usado para abrir esse arquivo e confira
o SHA-256 em `SHA256SUMS`.

É um APK **debug de avaliação**, sem assinatura de distribuição para lojas. A
chave debug pode mudar a cada execução. Para instalar outra compilação, pode ser
necessário fazer backup e desinstalar a anterior. Desinstalar remove os dados.
Uma distribuição duradoura exige chave de release mantida pelo responsável.
Não há chave privada no repositório.

## Usar

1. Toque em **+ Aniversário** e informe nome, dia e mês.
2. Toque na pessoa para editar ou excluir. 29/02 vira 28/02 nos anos comuns.
3. Toque no **presente** ao lado de uma pessoa para ver ideias: escolha o tratamento
   (sugerido pelo nome, pode mudar), a relação e quanto quer gastar (quatro faixas, até R$ 500), e toque em
   **Sortear outras ideias** à vontade. A mensagem pronta pode ser copiada ou
   enviada pelo **Compartilhar** (WhatsApp, SMS, e-mail). Tudo é gerado no aparelho,
   sem internet, pelo mesmo núcleo Python do desktop.
4. Em **Opções**, permita notificações para receber lembretes locais.
5. Em **Escolher agenda**, conceda permissão de calendário e selecione a agenda.
   Listamos somente agendas com acesso de escrita.

Adicione a conta Google/Samsung/Exchange nas configurações do Android e abra o
cliente de agenda primeiro. A disponibilidade depende de o cliente publicar a
conta no Calendar Provider. Por exemplo, Outlook pode exigir habilitar sua opção
de sincronizar calendários. Se a agenda não aparecer, use **Exportar ICS**.
Importar ICS cria uma cópia, sem atualização automática.

**Direção: Lembra → agenda do aparelho → provedor da conta.** Não importamos
Google Contacts nem sincronizamos automaticamente os bancos do celular e desktop.
Transfira cadastros por backup JSON. Cada instalação gerencia seus próprios
eventos: conectar desktop e celular à mesma agenda pode gerar duas cópias.

Eventos são anuais, de dia inteiro, livres, com lembretes no início do dia e um
dia antes quando a agenda permite alertas, respeitando seu limite de até dois lembretes. Horário efetivo depende do fuso e do
cliente. A âncora técnica no ano 2000 não é ano de nascimento.

Não remova o identificador do Lembra na descrição dos eventos. Altere nome/data
no Lembra: alterações externas nesses campos são desfeitas na próxima sincronização.
Outros compromissos não são alterados. Cópias manuais com o mesmo identificador
interrompem a sincronização com um aviso. Desconectar mantém os eventos existentes;
trocar de agenda não remove os antigos.

## Lembretes em segundo plano

WorkManager verifica aproximadamente a cada hora, após as 9h no fuso do aparelho,
e ao abrir/alterar dados. Os avisos são deduplicados por pessoa/data. A agenda
também é atualizada. A tarefa persiste após reiniciar o aparelho.

Não é alarme exato. Doze, economia de bateria e restrições da fabricante podem
atrasar ou impedir a execução no dia. Após **Forçar parada**, reabra o app. Não
prometemos recuperar avisos de dias anteriores. Permissão e canal de notificação
precisam estar habilitados. Avisos da agenda e do Lembra são independentes e podem
aparecer ambos; configure-os conforme sua preferência.

## Dados e licença

SQLite fica no armazenamento privado do app. Backup automático do sistema está
desabilitado; use **Salvar backup**. JSON e ICS contêm nomes e datas e ficam no
local escolhido. **Importar backup** mescla por identificador e atualiza registros
existentes; exporte antes de importar. Não transfere contas, tokens ou permissões.

Sem anúncios, telemetria, coleta de senhas ou permissão de internet. Contas e
sincronização de rede são administradas pelo Android. Não há OAuth Google direto
nesta versão. Código do Lembra sob GPL-3.0-only; dependências mantêm suas licenças.
Veja `android/THIRD_PARTY.md`, o manifesto e a licença na raiz do repositório.

## Compilar

Instale JDK 17, Gradle 8.13, Android SDK com plataforma 36 e Python 3.15 por fontes
oficiais. Configure `ANDROID_HOME` ou o SDK no Android Studio. NDK não é necessário:
Chaquopy fornece Python pré-compilado. O projeto fica em `android`, sem módulo
`app` adicional. A versão Python do build deve corresponder à do arquivo Gradle.

```sh
git clone https://github.com/luskaedivinsky/lembra.git
cd lembra
gradle -p android assembleDebug lintDebug
# APK: android/build/outputs/apk/debug/
gradle -p android connectedDebugAndroidTest
```

O segundo comando exige emulador Android 15/API 35 com Calendar Provider. Os testes
criam dados fictícios: não execute instrumentação no seu perfil real.

## Validação

A CI verifica o núcleo Python, build/lint, Python embarcado, cadastro pela interface,
CRUD de calendário local, não duplicação, preservação de compromissos alheios e
notificações. Produz relatórios e captura da interface. O resultado da execução
é a fonte de confirmação: código implementado não equivale a teste aprovado.

Ainda requer teste em aparelho físico: Samsung/One UI, bateria, conta Google ou
Exchange real, acessibilidade e telas pequenas. Não está na Play Store ou F-Droid.

Referências: [Chaquopy](https://chaquo.com/chaquopy/doc/current/android.html),
[Calendar Provider](https://developer.android.com/identity/providers/calendar-provider),
[WorkManager](https://developer.android.com/develop/background-work/background-tasks/persistent),
[notificações](https://developer.android.com/develop/ui/views/notifications/notification-permission).

