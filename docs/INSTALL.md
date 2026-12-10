# Instalação por plataforma

Distribuição inicial por código-fonte. Não há executáveis assinados ou pacotes em
lojas. Instale dependências apenas pelos gerenciadores oficiais de cada sistema.

## GNU/Linux

Arch: siga o README. Para Debian/Ubuntu recentes:

```sh
sudo apt install python3 python3-venv python3-pip python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 gnome-keyring
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install '.[google]'
.venv/bin/lembra-gtk
```

GNOME não é obrigatório. GTK funciona também em sessões KDE, Xfce e outras com
Wayland/X11 e bibliotecas compatíveis. Notificações exigem um serviço da sessão.

Para registrar a entrada no menu e ajudar o desktop a identificar notificações:

```sh
mkdir -p ~/.local/share/applications ~/.local/bin
ln -sf "$PWD/.venv/bin/lembra-gtk" ~/.local/bin/lembra-gtk
cp packaging/io.github.luskaedivinsky.Lembra.desktop ~/.local/share/applications/
```

Garanta que `~/.local/bin` esteja no PATH da sessão gráfica. Alternativamente,
edite `Exec=` no arquivo desktop com o caminho absoluto da instalação.

## Windows

Guia completo, com toast nativo, início automático e CI: [WINDOWS.md](WINDOWS.md).

Resumo: o terminal e os lembretes em segundo plano funcionam com o Python de
python.org (`py -m pip install ".[google]"`, depois `lembra autostart enable`). A
interface gráfica precisa do MSYS2 **UCRT64**, sem misturar com o Python da
Microsoft Store:

```sh
pacman -Syu
pacman -S mingw-w64-ucrt-x86_64-python mingw-w64-ucrt-x86_64-python-pip mingw-w64-ucrt-x86_64-python-gobject mingw-w64-ucrt-x86_64-gtk4 mingw-w64-ucrt-x86_64-libadwaita mingw-w64-ucrt-x86_64-python-cryptography git
git clone https://github.com/luskaedivinsky/lembra.git
cd lembra
python -m venv --system-site-packages .venv
.venv/bin/python -m pip install '.[google]'
.venv/bin/python -m lembra gui
```

Dependendo da versão MSYS2, a pasta da venv pode ser `Scripts` em vez de `bin`.
Se DLLs não forem localizadas, execute pelo terminal UCRT64 e configure
`PYGI_DLL_PATH=C:\msys64\ucrt64\bin`. No Windows a janela usa o toast nativo,
não o GNotification.

## macOS

```sh
brew install python pygobject3 gtk4 libadwaita
git clone https://github.com/luskaedivinsky/lembra.git
cd lembra
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install '.[google]'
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
a venv com `--system-site-packages` e instale `.[google]`. Requer sessão gráfica,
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

