# Android Plugin Loader (Python + Kivy)

This is a standalone Android app project. It manages **JSON-defined plugins** using a fixed allowlist of safe actions:
- `show_message`
- `sum_numbers`

It does not load arbitrary Python code, inject into other apps, or modify games/anti-cheat systems.

## Build an APK

The APK cannot be compiled on an Android phone using this project alone. Buildozer normally requires a Linux environment (a PC or cloud Linux machine).

On Ubuntu/Linux:
```bash
sudo apt update
sudo apt install -y python3-pip git zip unzip openjdk-17-jdk
python3 -m pip install --user buildozer cython
cd AndroidPluginLoader
buildozer android debug
```

The resulting APK is placed in `bin/`.

## Use
1. Install the generated APK on your Android device.
2. Open the app.
3. The example JSON is prefilled.
4. Tap **INSTALL JSON PLUGIN**, then **RUN**.

## Security note
Plugin JSON is validated and interpreted only through the two built-in actions. Do not add arbitrary `exec`, `eval`, dynamic imports, or native-code loading.
