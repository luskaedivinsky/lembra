# Dependências do Android

O código do Lembra continua GPL-3.0-only. Dependências não são relicenciadas.
Versões estão fixadas no Gradle; consulte a árvore com `gradle -p android dependencies`.

| Componente | Licença e fontes |
|---|---|
| CPython 3.15 | [PSF e componentes incorporados](https://github.com/python/cpython/blob/3.15/LICENSE) |
| Chaquopy 17.2 | [MIT e componentes terceiros](https://github.com/chaquo/chaquopy) |
| Kotlin | [Apache-2.0](https://github.com/JetBrains/kotlin) |
| AndroidX, Compose, Material 3, WorkManager | [Apache-2.0](https://android.googlesource.com/platform/frameworks/support/) |
| kotlinx.coroutines | [Apache-2.0](https://github.com/Kotlin/kotlinx.coroutines) |

AGP, Gradle, JDK e ferramentas de teste são dependências de build. Não há SDK de
publicidade ou Google Play Services no app. O pacote utiliza também componentes
transitivos; seus avisos e licenças originais se aplicam.
