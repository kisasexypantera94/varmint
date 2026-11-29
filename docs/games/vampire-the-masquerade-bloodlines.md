# Running Vampire: The Masquerade – Bloodlines in Varmint

Vampire: The Masquerade – Bloodlines is playable in Varmint using Proton 10 and the Unofficial Patch.

The Source engine's default audio buffering also causes noticeable audio latency. Reducing `snd_mixahead` significantly improves synchronization.

## Quick setup

Use the following configuration:

```text
Steam App IDs: 2600
Profile:        unofficial-patch
Recommendation: Recommended
Evidence:       Tested
Setup:          Manual
Runtime:        Proton
Proton version: Proton 10.0
Renderer:       Venus
Host backend:    MoltenVK
Patch:          Unofficial Patch (Basic)
Launch options: -game Unofficial_Patch
snd_mixahead:   0.05
```

### 1. Select Proton 10

In Steam:

1. Open **Properties** for Vampire: The Masquerade – Bloodlines.
2. Open **Compatibility**.
3. Under **Select compatibility tool**, select **Proton 10.0**.

Launch the game once. It is expected to exit with an out-of-memory error at this point, this is normal and is the reason we need a patch.

This creates the Proton prefix required by the patch installer.

### 2. Install Firefox ESR

Varmint does not include a browser by default.

Open a terminal and run:

```bash
sudo apt-get update
sudo apt-get install -y firefox-esr
```

### 3. Download the Unofficial Patch

Open the Unofficial Patch page:

```bash
firefox-esr 'https://www.moddb.com/mods/vtmb-unofficial-patch/downloads'
```

Download the Windows installer to your `Downloads` directory.

The default **Basic Patch** is sufficient for Varmint. The same installation steps also worked with `VTMBup120.14.exe` (verified on November 28, 2026).

### 4. Install the patch

Make sure the game is closed and Steam has finished downloading **Proton 10.0**, **FEX-Emu**, and **Steam Linux Runtime 3.0 (sniper)**. Launching the game once with Proton 10 normally installs these tools and creates its prefix.

Varmint's guest is ARM64, while Proton's Wine binaries are x86. The installer must use the same **FEX → Steam Linux Runtime → Proton** chain as the game. Running `proton run` directly fails with `Exec format error`.

Open a Bash terminal **inside the VM**, paste the entire script below and press Enter:

```bash
bash <<'BASH'
set -euo pipefail

STEAM="$HOME/.local/share/Steam"
GAME="$STEAM/steamapps/common/Vampire The Masquerade - Bloodlines"
COMPAT="$STEAM/steamapps/compatdata/2600"
PREFIX="$COMPAT/pfx"
PROTON="$STEAM/steamapps/common/Proton 10.0/proton"
FEX="$STEAM/steamapps/common/FEX-Emu/fex-compat-tool"
RUNTIME="$STEAM/steamapps/common/SteamLinuxRuntime_sniper/_v2-entry-point"

if [[ ! -d "$HOME/Downloads" ]]; then
    echo "Downloads directory not found. Download the patch installer first." >&2
    exit 1
fi

INSTALLER="$(
    find "$HOME/Downloads" \
        -maxdepth 1 \
        -type f \
        -iname 'VTMBup*.exe' \
        -print |
    sort -V |
    tail -n 1
)"

if [[ ! -f "$GAME/vampire.exe" ]]; then
    echo "Vampire: The Masquerade - Bloodlines is not installed." >&2
    exit 1
fi

if [[ ! -d "$PREFIX" ]]; then
    echo "Proton prefix not found." >&2
    echo "Launch the game once from Steam, close it, then run this script again." >&2
    exit 1
fi

if [[ -z "$INSTALLER" || ! -f "$INSTALLER" ]]; then
    echo "Unofficial Patch installer not found in ~/Downloads." >&2
    exit 1
fi

for TOOL in "$PROTON" "$FEX" "$RUNTIME"; do
    if [[ ! -x "$TOOL" ]]; then
        echo "Required Steam tool not found or not executable: $TOOL" >&2
        echo "Finish downloading Proton 10.0, FEX-Emu and Steam Linux Runtime 3.0 (sniper) in Steam." >&2
        exit 1
    fi
done

if [[ -z "${DISPLAY:-}" ]]; then
    echo "No graphical display found. Run this script in a terminal inside the VM desktop." >&2
    exit 1
fi

WIN_STEAM="$PREFIX/drive_c/Program Files (x86)/Steam"
WIN_GAME="$WIN_STEAM/steamapps/common/Vampire The Masquerade - Bloodlines"

mkdir -p "$(dirname "$WIN_GAME")"

if [[ ! -e "$WIN_GAME" && ! -L "$WIN_GAME" ]]; then
    ln -s "$GAME" "$WIN_GAME"
fi

echo "Installer: $INSTALLER"

export STEAM_COMPAT_CLIENT_INSTALL_PATH="$STEAM"
export STEAM_COMPAT_DATA_PATH="$COMPAT"
export STEAM_COMPAT_INSTALL_PATH="$GAME"
export SteamAppId=2600 SteamGameId=2600

"$FEX" run \
    "$RUNTIME" --verb=run -- \
    "$PROTON" run "$INSTALLER"
BASH
```

The installer should detect the game automatically at:

```text
C:\Program Files (x86)\Steam\steamapps\common\Vampire The Masquerade - Bloodlines
```

Keep the default **Basic Patch** selected and finish the installation normally.

### 5. Set launch options

Open the game's **Properties** in Steam and set:

```text
-game Unofficial_Patch
```

### 6. Reduce audio latency

Open a terminal and run:

```bash
set -euo pipefail

CFG="$HOME/.local/share/Steam/steamapps/common/Vampire The Masquerade - Bloodlines/Unofficial_Patch/cfg/autoexec.cfg"

mkdir -p "$(dirname "$CFG")"

if grep -qE '^[[:space:]]*snd_mixahead' "$CFG" 2>/dev/null; then
    sed -i -E \
        's/^[[:space:]]*snd_mixahead.*/snd_mixahead "0.05"/' \
        "$CFG"
else
    printf '\nsnd_mixahead "0.05"\n' >> "$CFG"
fi

grep -n 'snd_mixahead' "$CFG"
```

This sets:

```text
snd_mixahead "0.05"
```

The default Source engine audio buffer can introduce several hundred milliseconds of delay. A value of `0.05` reduces the buffer to approximately 50 ms and significantly improves dialogue synchronization.

Lower values may cause audio underruns or crackling.

### 7. Start the game

Launch Vampire: The Masquerade – Bloodlines normally from Steam.

## Known issues

### Installer does not open (`Exec format error`)

Do not run Proton's Wine binaries directly in the ARM64 guest. Use the full script in step 4, which launches through FEX and Steam Linux Runtime using the game's existing prefix. There is no need to delete or recreate `compatdata/2600` for this error.

### Audio delay

Without the `snd_mixahead` adjustment, dialogue audio can noticeably lag behind character animations.

Use:

```text
snd_mixahead "0.05"
```

### Reinstalling the game or patch

Steam's **Verify integrity of game files** normally leaves the separate `Unofficial_Patch` directory intact.

However, reinstalling the game, recreating the Proton prefix, or reinstalling the patch may require repeating the relevant setup steps.

The audio setting is stored in:

```text
Unofficial_Patch/cfg/autoexec.cfg
```

and may need to be reapplied after updating or reinstalling the patch.

## Tested configuration

```text
Vampire: The Masquerade – Bloodlines
Steam App ID 2600
Proton 10.0
DirectX 9
Venus
Unofficial Patch (Basic)
Launch options: -game Unofficial_Patch
snd_mixahead 0.05
```
