// Помощник Лиси внутри GNOME: снимок без вспышки и звука, список окон, закрыть, показать.
// Чужие программы не пускаем: каждый вызов несёт ключ из файла с правами 600.
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Shell from 'gi://Shell';
import Meta from 'gi://Meta';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
Gio._promisify(Shell.Screenshot.prototype, 'screenshot', 'screenshot_finish');
const XML = `<node><interface name="io.github.kotik.Lisya">
<method name="Shot"><arg type="s" direction="in" name="key"/><arg type="s" direction="out" name="path"/></method>
<method name="Windows"><arg type="s" direction="in" name="key"/><arg type="s" direction="out" name="json"/></method>
<method name="State"><arg type="s" direction="in" name="key"/><arg type="s" direction="out" name="json"/></method>
<method name="Act"><arg type="s" direction="in" name="key"/><arg type="t" direction="in" name="id"/><arg type="s" direction="in" name="what"/><arg type="b" direction="out" name="ok"/></method>
</interface></node>`;
export default class Lisya extends Extension {
    enable() {
        this._d = Gio.DBusExportedObject.wrapJSObject(XML, this); this._d.export(Gio.DBus.session, '/io/github/kotik/Lisya');
// Лисю должно быть видно и поверх сетки программ, и поверх меню системы
        const ui = Main.layoutManager.uiGroup, up = () => { const t = global.top_window_group; if (t.get_parent() === ui && ui.get_last_child() !== t) ui.set_child_above_sibling(t, null); };
        this._up = up; this._ui = ui; this._c = ui.connect('child-added', () => { this._idle ??= GLib.idle_add(GLib.PRIORITY_DEFAULT, () => { this._idle = null; up(); return GLib.SOURCE_REMOVE; }); }); up();
        this._n = Gio.bus_own_name(Gio.BusType.SESSION, 'io.github.kotik.Lisya', Gio.BusNameOwnerFlags.NONE, null, null, null);
    }
    disable() { if (this._c) this._ui.disconnect(this._c); if (this._idle) GLib.source_remove(this._idle); this._c = this._idle = null; if (this._n) Gio.bus_unown_name(this._n); this._d?.unexport(); this._d = null; this._n = 0; }
    _key() { try { return new TextDecoder().decode(GLib.file_get_contents(`${GLib.get_user_config_dir()}/lisya-open/desktop.key`)[1]).trim(); } catch { return ''; } }
    _bad(k, inv) { const t = this._key(); if (t.length > 20 && k === t) return false; inv.return_dbus_error('io.github.kotik.Lisya.Denied', 'key'); return true; }
    _wins() { return global.get_window_actors().map(a => a.meta_window).filter(w => w && w.get_window_type() === Meta.WindowType.NORMAL && !w.is_skip_taskbar()); }
    async ShotAsync([k], inv) {
        if (this._bad(k, inv)) return;
        try {
            const p = `${GLib.get_user_runtime_dir()}/lisya-${GLib.uuid_string_random()}.png`, f = Gio.File.new_for_path(p), s = f.create(Gio.FileCreateFlags.PRIVATE, null);
            await new Shell.Screenshot().screenshot(false, s); s.close(null); inv.return_value(new GLib.Variant('(s)', [p]));
        } catch (e) { inv.return_dbus_error('io.github.kotik.Lisya.Failed', String(e)); }
    }
    WindowsAsync([k], inv) {
        if (this._bad(k, inv)) return; const t = Shell.WindowTracker.get_default(), fw = global.display.focus_window;
        inv.return_value(new GLib.Variant('(s)', [JSON.stringify(this._wins().map(w => { const a = t.get_window_app(w); return {id: w.get_id(), app: a?.get_name() ?? w.get_wm_class() ?? '', appid: a?.get_id() ?? '', title: w.get_title() ?? '', focus: w === fw, min: w.minimized}; }))]));
    }
    // где указатель и какое окно впереди: чтобы Лися не вставала на пути; содержимое окон сюда не попадает
    StateAsync([k], inv) {
        if (this._bad(k, inv)) return; const ws = global.workspace_manager.get_active_workspace(), fw = global.display.focus_window, own = q => q.get_title() === 'Лися', w = fw && !own(fw) ? fw : this._wins().filter(q => !own(q) && !q.minimized && q.located_on_workspace(ws)).pop(), [px, py] = global.get_pointer(), m = global.display.get_monitor_geometry(global.display.get_primary_monitor()), r = q => [q.x, q.y, q.width, q.height];
        inv.return_value(new GLib.Variant('(s)', [JSON.stringify({top: this._ui.get_last_child() === global.top_window_group, p: [px, py], m: r(m), w: w && !w.minimized && w.get_window_type() === Meta.WindowType.NORMAL ? {id: w.get_id(), title: w.get_title() ?? '', cls: w.get_wm_class() ?? '', full: w.is_fullscreen(), max: w.is_maximized?.() ?? !!w.get_maximized?.(), f: r(w.get_frame_rect()), b: r(w.get_buffer_rect())} : null, menu: Main.panel.menuManager?.activeMenu != null})]));
    }
    ActAsync([k, id, what], inv) {
        if (this._bad(k, inv)) return; const w = this._wins().find(x => x.get_id() === Number(id)), t = global.get_current_time();
        if (w) { if (what === 'close') w.delete(t); else if (what === 'show') w.activate(t); else if (what === 'min') w.minimize(); else if (what === 'max') w.maximize(); }
        inv.return_value(new GLib.Variant('(b)', [!!w]));
    }
}
