import os
import re
import json
import hashlib

from kivy.app import App
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup

MAX_PLUGIN_SIZE = 64 * 1024
ALLOWED_ACTIONS = {"show_message", "sum_numbers"}


class PluginManager:
    def __init__(self, directory):
        self.directory = directory
        os.makedirs(directory, exist_ok=True)
        self.plugins = {}

    def validate(self, data):
        if not isinstance(data, dict):
            raise ValueError("Plugin must be a JSON object")
        required = ("id", "name", "version", "description", "action", "payload")
        for key in required:
            if key not in data:
                raise ValueError(f"Missing field: {key}")

        plugin_id = data["id"]
        if not isinstance(plugin_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", plugin_id):
            raise ValueError("Invalid plugin ID")
        if data["action"] not in ALLOWED_ACTIONS:
            raise ValueError("Unsupported action")
        if not isinstance(data["name"], str) or len(data["name"]) > 80:
            raise ValueError("Invalid plugin name")
        if not isinstance(data["version"], str) or len(data["version"]) > 20:
            raise ValueError("Invalid version")
        if not isinstance(data["description"], str) or len(data["description"]) > 300:
            raise ValueError("Invalid description")
        if not isinstance(data["payload"], dict):
            raise ValueError("Payload must be an object")
        if type(data.get("enabled", True)) is not bool:
            raise ValueError("enabled must be true or false")

        if data["action"] == "show_message":
            message = data["payload"].get("message")
            if not isinstance(message, str) or len(message) > 500:
                raise ValueError("Message must be text up to 500 characters")
        elif data["action"] == "sum_numbers":
            numbers = data["payload"].get("numbers")
            if (not isinstance(numbers, list) or not 1 <= len(numbers) <= 100
                    or any(type(n) not in (int, float) for n in numbers)):
                raise ValueError("numbers must contain 1-100 numeric values")
        return data

    def install(self, raw_json):
        if len(raw_json.encode("utf-8")) > MAX_PLUGIN_SIZE:
            raise ValueError("Plugin file is too large")
        data = self.validate(json.loads(raw_json))
        path = os.path.join(self.directory, data["id"] + ".json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        return data["id"]

    def load_all(self):
        self.plugins.clear()
        for filename in os.listdir(self.directory):
            if not filename.endswith(".json"):
                continue
            path = os.path.join(self.directory, filename)
            try:
                if os.path.getsize(path) > MAX_PLUGIN_SIZE:
                    continue
                with open(path, "r", encoding="utf-8") as f:
                    data = self.validate(json.load(f))
                if filename == data["id"] + ".json":
                    self.plugins[data["id"]] = data
            except (ValueError, TypeError, OSError, json.JSONDecodeError):
                continue
        return self.plugins

    def set_enabled(self, plugin_id, enabled):
        if plugin_id not in self.plugins:
            raise ValueError("Plugin not found")
        if type(enabled) is not bool:
            raise ValueError("Invalid enabled state")
        data = self.plugins[plugin_id]
        data["enabled"] = enabled
        path = os.path.join(self.directory, plugin_id + ".json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def execute(self, plugin_id):
        plugin = self.plugins.get(plugin_id)
        if not plugin:
            raise ValueError("Plugin not found")
        if not plugin.get("enabled", True):
            raise ValueError("Plugin is disabled")
        action, payload = plugin["action"], plugin["payload"]
        if action == "show_message":
            return payload["message"]
        if action == "sum_numbers":
            return sum(payload["numbers"])
        raise ValueError("Action not permitted")

    def get_hash(self, plugin_id):
        path = os.path.join(self.directory, plugin_id + ".json")
        digest = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                digest.update(chunk)
        return digest.hexdigest()


class PluginLoaderApp(App):
    def build(self):
        self.title = "Android Plugin Loader"
        self.manager = PluginManager(os.path.join(os.path.expanduser("~"), ".pluginloader", "plugins"))

        root = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        root.add_widget(Label(text="[b]ANDROID PLUGIN LOADER[/b]", markup=True,
                              font_size="21sp", size_hint_y=None, height=dp(42)))
        self.status = Label(text="Starting...", size_hint_y=None, height=dp(30))
        root.add_widget(self.status)

        scroll = ScrollView()
        self.plugin_list = BoxLayout(orientation="vertical", spacing=dp(8),
                                     size_hint_y=None)
        self.plugin_list.bind(minimum_height=self.plugin_list.setter("height"))
        scroll.add_widget(self.plugin_list)
        root.add_widget(scroll)

        root.add_widget(Label(text="Paste a plugin JSON below:",
                              size_hint_y=None, height=dp(25)))
        self.editor = TextInput(
            text=json.dumps({
                "id": "welcome", "name": "Welcome Plugin", "version": "1.0",
                "description": "A safe example plugin",
                "action": "show_message",
                "payload": {"message": "Hello! Your plugin works."},
                "enabled": True
            }, indent=2),
            multiline=True, size_hint_y=None, height=dp(190), font_size="13sp"
        )
        root.add_widget(self.editor)

        install = Button(text="INSTALL JSON PLUGIN", size_hint_y=None, height=dp(48))
        install.bind(on_release=self.import_plugin)
        root.add_widget(install)

        refresh = Button(text="REFRESH PLUGINS", size_hint_y=None, height=dp(44))
        refresh.bind(on_release=self.refresh)
        root.add_widget(refresh)

        self.refresh()
        return root

    def notify(self, title, message):
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        box.add_widget(Label(text=str(message)))
        close = Button(text="OK", size_hint_y=None, height=dp(44))
        popup = Popup(title=title, content=box, size_hint=(0.86, 0.38))
        close.bind(on_release=popup.dismiss)
        box.add_widget(close)
        popup.open()

    def import_plugin(self, *_):
        try:
            plugin_id = self.manager.install(self.editor.text)
            self.refresh()
            self.notify("Installed", f"Plugin installed: {plugin_id}")
        except Exception as exc:
            self.notify("Import error", str(exc))

    def refresh(self, *_):
        plugins = self.manager.load_all()
        self.plugin_list.clear_widgets()
        if not plugins:
            self.plugin_list.add_widget(Label(
                text="No plugins installed yet.", size_hint_y=None, height=dp(48)))
        for plugin_id, plugin in plugins.items():
            self.add_plugin_card(plugin_id, plugin)
        self.status.text = f"{len(plugins)} plugin(s) available"

    def add_plugin_card(self, plugin_id, plugin):
        card = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(4),
                         size_hint_y=None, height=dp(158))
        card.add_widget(Label(
            text=f"[b]{plugin['name']}[/b]  v{plugin['version']}",
            markup=True, size_hint_y=None, height=dp(30)))
        card.add_widget(Label(text=plugin["description"],
                              size_hint_y=None, height=dp(28)))
        enabled = plugin.get("enabled", True)
        card.add_widget(Label(text="Status: " + ("ENABLED" if enabled else "DISABLED"),
                              size_hint_y=None, height=dp(24)))
        buttons = BoxLayout(spacing=dp(6), size_hint_y=None, height=dp(42))
        toggle = Button(text="Disable" if enabled else "Enable")
        toggle.bind(on_release=lambda _btn, pid=plugin_id, state=enabled:
                    self.toggle_plugin(pid, not state))
        run = Button(text="RUN")
        run.bind(on_release=lambda _btn, pid=plugin_id: self.run_plugin(pid))
        buttons.add_widget(toggle)
        buttons.add_widget(run)
        card.add_widget(buttons)
        self.plugin_list.add_widget(card)

    def toggle_plugin(self, plugin_id, enabled):
        try:
            self.manager.set_enabled(plugin_id, enabled)
            self.refresh()
        except Exception as exc:
            self.notify("Error", str(exc))

    def run_plugin(self, plugin_id):
        try:
            result = self.manager.execute(plugin_id)
            self.notify("Plugin result", result)
        except Exception as exc:
            self.notify("Execution error", str(exc))


if __name__ == "__main__":
    PluginLoaderApp().run()
