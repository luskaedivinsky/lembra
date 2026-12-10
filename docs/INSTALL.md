# Instalação por plataforma

Quer só instalar e usar? Siga os guias passo a passo:
[Windows](INSTALAR-WINDOWS.md) · [Android](INSTALAR-ANDROID.md) · Linux (Flatpak, logo abaixo).

Os pacotes prontos estão em [Releases](https://github.com/luskaedivinsky/lembra/releases).
Ainda não há assinatura de código nem publicação em lojas. Para rodar pelo código-fonte,
instale as dependências apenas pelos gerenciadores oficiais de cada sistema.

## GNU/Linux

### Flatpak (recomendado)

Funciona em qualquer distribuição com Flatpak, com GTK4 e libadwaita do runtime
GNOME. Baixe `Lembra-<versão>-linux-x86_64.flatpak` (ou `aarch64`) na página de
[Releases](https://github.com/luskaedivinsky/lembra/releases) ou no artefato
`lembra-flatpak-*` de **Actions → Executáveis**, e instale:

```sh
flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
flatpak install --user Lembra-0.1.3-linux-x86_64.flatpak
flatpak run io.github.luskaedivinsky.Lembra
```

O runtime GNOME vem do Flathub na primeira instalação. Depois disso o Lembra
aparece no menu de aplicativos. Permissões: rede (Google Agenda), cofre da sessão
(tokens) e janela; arquivos só pelo seletor do sistema. Atualize instalando o novo
`.flatpak`; remova com `flatpak uninstall io.github.luskaedivinsky.Lembra` (os
dados ficam em `~/.var/app/io.github.luskaedivinsky.Lembra`).

Para gerar o pacote a partir do código:

```sh
flatpak-builder --user --install-deps-from=flathub --force-clean --install \
  build-flatpak packaging/flatpak/io.github.luskaedivinsky.Lembra.yml
flatpak run --command=lembra io.github.luskaedivinsky.Lembra gui --self-test
```

Mudou dependências Python ou a versão do runtime? Rode
`python packaging/flatpak/generate-python-deps.py` para atualizar as wheels fixadas.

### Pelo código-fonte

Arch: siga o README. Para Debian/Ubuntu recentes:

```sh
sudo apt install python3 python3-venv python3-pip python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 gnome-keyring
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install '.[google,microsoft]'
.venv/bin/lembra-gtk
```

GNOME não é obrigatório. GTK funciona também em sessões KDE, Xfce e outras com
Wayland/X11 e bibliotecas compatíveis. Notificações exigem um serviço da sessão.

Para registrar a entrada no menu e ajudar o desktop a identificar notificações:

```sh
mkdir -p ~/.local/share/applications ~/.local/bin
ln -sf "$PWD/.venv/bin/lembra-gtk" ~/.local/bin/lembra-gtk
cp packaging/io.github.luskaedivinsky.Lembra.desktop ~/.local/share/applications/
install -Dm644 src/lembra/data/io.github.luskaedivinsky.Lembra.svg \
  ~/.local/share/icons/hicolor/scalable/apps/io.github.luskaedivinsky.Lembra.svg
```

Garanta que `~/.local/bin` esteja no PATH da sessão gráfica. Alternativamente,
edite `Exec=` no arquivo desktop com o caminho absoluto da instalação.

## Windows

Passo a passo para usuários: [INSTALAR-WINDOWS.md](INSTALAR-WINDOWS.md). Guia técnico,
com toast nativo, início automático e CI: [WINDOWS.md](WINDOWS.md).

**Instalador (recomendado):** baixe `Lembra-<versão>-windows-x64-setup.exe` em
[Releases](https://github.com/luskaedivinsky/lembra/releases) e abra. Instala só para
a sua conta, sem administrador, e abre a janela pelo Menu Iniciar. Também há uma
versão portátil em `.zip`.

**Pelo código-fonte:**

Resumo: o terminal e os lembretes em segundo plano funcionam com o Python de
python.org (`py -m pip install ".[google,microsoft]"`, depois `lembra autostart enable`). A
interface gráfica precisa do MSYS2 **UCRT64**, sem misturar com o Python da
Microsoft Store:

```sh
pacman -Syu
pacman -S mingw-w64-ucrt-x86_64-python mingw-w64-ucrt-x86_64-python-pip mingw-w64-ucrt-x86_64-python-gobject mingw-w64-ucrt-x86_64-gtk4 mingw-w64-ucrt-x86_64-libadwaita mingw-w64-ucrt-x86_64-python-cryptography git
git clone https://github.com/luskaedivinsky/lembra.git
cd lembra
python -m venv --system-site-packages .venv
.venv/bin/python -m pip install '.[google,microsoft]'
.venv/bin/python -m lembra gui
```

Dependendo da versão MSYS2, a pasta da venv pode ser `Scripts` em vez de `bin`.
Se DLLs não forem localizadas, execute pelo terminal UCRT64 e configure
`PYGI_DLL_PATH=C:\msys64\ucrt64\bin`. No Windows a janela usa o toast nativo,
não o GNotification.

## Android

Passo a passo para instalar o APK: [INSTALAR-ANDROID.md](INSTALAR-ANDROID.md). Compilar,
testes e limites: [ANDROID.md](ANDROID.md).

## macOS

```sh
brew install python pygobject3 gtk4 libadwaita
git clone https://github.com/luskaedivinsky/lembra.git
cd lembra
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install '.[google,microsoft]'
.venv/bin/lembra-gtk
```

Use o mesmo Python do Homebrew ao qual o pacote `pygobject3` está vinculado.
Sem bundle `.app` assinado nesta versão. Interface e notificações precisam de
validação manual em Intel/Apple Silicon; não são certificadas pela CI do núcleo.

## FreeBSD

As versões e nomes de pacotes variam por ramo do repositório. Consulte primeiro:

```sh
pkg search gtk4
pkg search libadwaita
pkg search pygobject
pkg search python3
```

Instale GTK4, libadwaita, um Python >=3.12 e o PyGObject correspondente; depois crie
a venv com `--system-site-packages` e instale `.[google,microsoft]`. Requer sessão gráfica,
D-Bus para notificações e cofre compatível para tokens. Não foi testado em FreeBSD.

## Dados e desinstalação

| Sistema | Pasta padrão |
|---|---|
| Linux/FreeBSD | `$XDG_DATA_HOME/lembra` ou `~/.local/share/lembra` |
| Windows | `%LOCALAPPDATA%\Lembra` |
| macOS | `~/Library/Application Support/Lembra` |

Faça backup pela interface antes de remover dados. `pip uninstall lembra` remove
o código, não os aniversários. Desconectar remove tokens locais, mas não apaga a
agenda Google nem revoga automaticamente o consentimento remoto. Revogue em
Conta Google → Segurança → Conexões com apps e serviços de terceiros.

