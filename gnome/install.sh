#!/bin/sh
# Ставит помощника в GNOME: без него Лися не видит список окон, а каждый снимок экрана идёт через системный запрос.
# Только для текущего пользователя, прав администратора не нужно.
set -eu
id=lisya-open@kotik
here=$(cd "$(dirname "$0")" && pwd)
to="${XDG_DATA_HOME:-$HOME/.local/share}/gnome-shell/extensions/$id"
conf="${XDG_CONFIG_HOME:-$HOME/.config}/lisya-open"
mkdir -p "$to" "$conf"
cp "$here/$id/extension.js" "$here/$id/metadata.json" "$to/"
# чужие программы без этого ключа помощника не дозовутся
umask 077
[ -s "$conf/desktop.key" ] || python3 -c 'import secrets; print(secrets.token_hex(24))' > "$conf/desktop.key"
if gnome-extensions enable "$id" 2>/dev/null; then
    echo "Готово, помощник включён"
else
    echo "Файлы на месте. Выйди из системы, войди снова и выполни: gnome-extensions enable $id"
fi
