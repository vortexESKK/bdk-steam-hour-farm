# BDK Steam Hour Farm (Linux)

App nativo para Linux que faz **farm de horas na Steam**: você digita os AppIDs
(um por linha) e ele "abre" todos os jogos ao mesmo tempo, sem precisar baixar
nem rodar nada.

Funciona assim: para cada AppID ele abre um processo que define `SteamAppId` e
chama `SteamAPI_Init()` da `libsteam_api.so`, e a Steam passa a mostrar o jogo
como "em jogo". É uma reimplementação independente em Python/tkinter, sem Wine.

> Projeto independente, sem ligação com a Valve. Use por sua conta e risco e
> leia os termos da Steam. Só funciona com jogos que estão na sua conta.

## Instalar

Baixe o pacote da página de **Releases**.

| Formato | Como |
|---|---|
| `.deb` (Debian/Ubuntu/Mint) | `sudo apt install ./bdk-steam-hour-farm_*_all.deb` |
| `.AppImage` (qualquer distro) | `chmod +x *.AppImage && ./BDK_Steam_Hour_Farm-*.AppImage` (precisa de `fuse2`/`libfuse2`) |
| `.tar.gz` (qualquer distro) | `tar xzf bdk-steam-hour-farm-*.tar.gz && cd bdk-steam-hour-farm-* && ./install.sh` |
| Arch | use o `packaging/PKGBUILD` (`makepkg -si`) ou o `.tar.gz` |

Depois de instalado, ele aparece no menu de aplicativos como **BDK Steam Hour Farm**.

### Dependências

- Steam aberta e logada
- `python3` + tkinter (`sudo pacman -S tk` / `sudo apt install python3-tk` / `sudo dnf install python3-tkinter`)
- `libsteam_api.so` de 64 bits: o app procura sozinho nas suas bibliotecas
  Steam (muitos jogos trazem uma). Se não achar, coloque uma cópia em
  `~/.local/share/bdk-steam-hour-farm/` ou use `STEAM_API_LIB=/caminho/libsteam_api.so`.

## Uso

- Interface gráfica: abra pelo menu ou rode `bdk-steam-hour-farm`
- Terminal: `bdk-steam-hour-farm 730 440 570` (Ctrl+C para parar)
- Log: `~/.local/state/bdk-steam-hour-farm/steam_idle_manager.log`
- Os AppIDs que você usou ficam salvos em `~/.config/bdk-steam-hour-farm/appids.txt` e voltam quando você abre o app de novo

## Gerar os pacotes

```bash
bash packaging/build-tar.sh
bash packaging/build-deb.sh
bash packaging/build-appimage.sh   # precisa de rede (baixa o appimagetool)
```

Os arquivos saem em `dist/`. Para publicar uma release, mude o arquivo `VERSION`,
faça commit e crie a tag: `git tag v1.0.1 && git push --tags`. O GitHub Actions
gera tudo e anexa na release automaticamente.

## Licença

MIT
