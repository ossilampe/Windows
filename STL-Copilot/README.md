<p align="center"><img src="bilder/logo.svg" width="96" alt="Logo von STL-Lotse"></p>

# STL-Lotse für Windows

> **Neuer Name:** STL-Lotse hieß bis Version 1.11.0 STL-Copilot. Installiere einfach das neue Setup, Einstellungen und Favoriten bleiben erhalten. Beim ersten Öffnen erklärt ein kurzer Hinweis den neuen Namen. Setup-Datei und Datenordner heißen weiter STL-Copilot.

**Deine 3D-Druck-Sammlung auf dem Laptop oder PC.** STL-Lotse zeigt deine Ordner als Projekte: mit drehbaren 3D-Vorschauen, Beschreibungen, Suche und direktem Öffnen in Bambu Studio, OrcaSlicer, Anycubic Slicer Next oder Creality Print. Ein normales Programm für Windows 10 und 11 (64 Bit), ohne Docker, ohne Server und ohne Anmeldung.

**[Setup herunterladen](https://github.com/ossilampe/Windows/releases)** · Entwickelt von [ossilampe](https://github.com/ossilampe)

![STL-Lotse als Windows-Programm](bilder/windows.png)

> [!TIP]
> **Du hast ein NAS oder einen Heimserver?** Dafür gibt es die [Docker-Version](https://github.com/ossilampe/Docker/tree/main/STL-Copilot). Sie ist im ganzen Heimnetz erreichbar, auch am Handy, und hat Benutzer mit eigenen Rechten. Dort stehen auch alle Funktionen mit Bildern und die [Änderungen](https://github.com/ossilampe/Docker/blob/main/STL-Copilot/CHANGELOG.md).

## Installation

1. Unter [Releases](https://github.com/ossilampe/Windows/releases) die Datei `STL-Copilot-Setup-….exe` der neuesten Version laden.
2. Die Datei doppelklicken und dem Setup folgen. Administratorrechte braucht es nicht.
3. STL-Lotse öffnet sich in einem eigenen Fenster. Klicke auf **Ordner auswählen** und wähle den Ordner mit deinen Druckdateien, auch auf einer USB-Platte oder im Netzwerk.

> [!NOTE]
> **Windows warnt beim ersten Start des Setups** mit „Der Computer wurde durch Windows geschützt“. Das liegt daran, dass das Setup keine kostenpflichtige Signatur hat. Lade es nur von der Seite oben. Mit **Weitere Informationen → Trotzdem ausführen** geht es weiter.

## Gut zu wissen

- Wenn du das Fenster schließt, läuft STL-Lotse neben der Uhr weiter. Ein Klick auf das Symbol öffnet es wieder, mit der rechten Maustaste beendest du es.
- Mit **Öffnen mit …** öffnest du Dateien in jedem anderen Programm, zum Beispiel FreeCAD. Einschalten unter **Einstellungen → Slicer → Andere Programme**, danach per Rechtsklick auf das große Modell. Das Programm bekommt eine Kopie.
- STL-Lotse ist nur auf diesem PC erreichbar, nicht für andere Geräte im Netz. Fremde Webseiten kommen nicht heran.
- Das Fenster zeigt Microsoft Edge oder Chrome mit einem eigenen Profil, getrennt von deinem normalen Browser.
- Windows-PC und NAS haben getrennte Favoriten und Einstellungen, auch wenn sie dieselben Ordner zeigen.
- Dateien, die nur bei OneDrive liegen, werden erst geladen, wenn du ihren Ordner oder sie selbst ansiehst.

## Aktualisieren und deinstallieren

**Aktualisieren:** Unter **Menü → Update** steht, ob es eine neue Version gibt. Der Knopf lädt das neue Setup im Browser. Es ersetzt die alte Version, alles andere bleibt erhalten.

**Deinstallieren:** Über die Windows-Einstellungen unter **Apps**. Auf Wunsch löscht das Setup dabei auch Einstellungen, Favoriten und Vorschaubilder. Deine Druckdateien werden nie angefasst. Datenbank und gesicherte Beschreibungen liegen in `%LOCALAPPDATA%\STL-Copilot`.

## Für Entwickler

Hier liegen nur die Teile für Windows: Startprogramm, Symbol neben der Uhr und Setup. Der gemeinsame Kern kommt aus [Docker/STL-Copilot](https://github.com/ossilampe/Docker/tree/main/STL-Copilot). Zum Bauen den Ordner `programm` dort als `windows` hineinkopieren und mit Python 3.12 und [Inno Setup 6](https://jrsoftware.org/isinfo.php) `python windows/bauen.py` starten. Das Ergebnis liegt in `windows/ausgabe`.

## Lizenz

STL-Lotse steht unter der [GNU AGPL-3.0](LICENSE). Du darfst den Code nutzen, anpassen und weitergeben. Wenn du eine geänderte Version weitergibst oder anderen über das Netz anbietest, muss ihr Quellcode ebenfalls unter der AGPL-3.0 offen sein.

Die Lizenztexte aller mitgelieferten Bausteine legt das Setup im Programmordner unter `lizenzen` ab.
