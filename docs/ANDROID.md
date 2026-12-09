# Android: estado e plano de implementação

**Sem APK do Lembra nesta versão.** A integração móvel disponível é o calendário
Google/Samsung sincronizado a partir do desktop. Não chamamos isso de app Android.

GTK4 tem backend Android. Para entregar a mesma aplicação Python como APK ainda é
preciso construir e validar CPython + PyGObject + GI typelibs + GTK4 + libadwaita
para ABIs Android; adaptar o ciclo de vida, armazenamento privado, navegador OAuth,
Keystore e a entrega de notificações às restrições de execução em segundo plano.

Não foi colocado um `buildozer.spec` fictício: receitas comuns de Kivy não
empacotam automaticamente uma aplicação PyGObject/GTK4.

Etapas previstas, sem alegar que já foram executadas:

1. Prova mínima GTK4/PyGObject em emulador arm64 e aparelho físico.
2. Empacotamento reproduzível com Android SDK/NDK e licença de cada dependência.
3. Adaptador de credenciais Keystore e fluxo OAuth apropriado para aplicativo móvel.
4. Notificações e agendamento via APIs Android; testar Doze e permissões.
5. Seleção de documentos, acessibilidade, teclado virtual e layout estreito.
6. CI Android, APK de teste assinado e posterior publicação opt-in no F-Droid.

Se esse conjunto não se mostrar sustentável, uma interface Android separada pode
reutilizar as regras Python ou o protocolo de calendários. Essa decisão deve ser
discutida publicamente antes de mudar a escolha tecnológica do projeto.

